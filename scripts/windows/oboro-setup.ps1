# Runs once, at the first logon of the dual boot test's Windows
# (autounattend.xml). Reports on COM1, which the harness reads as serial.log.
#
#   1. a task that reports at every start of Windows (oboro-report.ps1)
#   2. BitLocker on C:, sealed to the TPM, with a recovery password; the TPM
#      protector binds the key to Secure Boot (PCR 7 and 11), which is what
#      makes Windows ask for the recovery key when the boot path changes
#   3. C: shrunk by 30 GiB, the way the README tells users to make room
#   4. switch off
$ErrorActionPreference = 'Continue'

function Say([string]$message) {
    try {
        $port = New-Object System.IO.Ports.SerialPort 'COM1', 115200, 'None', 8, 'One'
        $port.Open()
        $port.WriteLine("WINDOWS-SETUP: $message")
        $port.Close()
    } catch {}
}

Say 'START'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
New-Item -ItemType Directory -Force 'C:\oboro' | Out-Null
Copy-Item "$here\oboro-report.ps1" 'C:\oboro\report.ps1' -Force
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument '-NoProfile -ExecutionPolicy Bypass -File C:\oboro\report.ps1'
$trigger = New-ScheduledTaskTrigger -AtStartup
Register-ScheduledTask -TaskName 'OboroReport' -Action $action -Trigger $trigger `
    -User 'SYSTEM' -RunLevel Highest -Force | Out-Null

# Fast startup leaves NTFS half shut down; a second system must not meet it.
powercfg /hibernate off
powercfg /change standby-timeout-ac 0
powercfg /change monitor-timeout-ac 0

$secureBoot = Confirm-SecureBootUEFI
Say "secure-boot $secureBoot"
$tpm = Get-Tpm
Say "tpm present=$($tpm.TpmPresent) ready=$($tpm.TpmReady)"
# Without them the test would prove nothing.
if (-not $secureBoot -or -not $tpm.TpmReady) {
    Say 'FAIL Secure Boot or the TPM is missing'
    Stop-Computer -Force
    exit 1
}

# BitLocker as on a PC whose owner backed the recovery key up: sealed to the
# TPM, a recovery password, protection on. autounattend.xml keeps Windows'
# own "device encryption" off; should it have started anyway, the TPM
# protector is added to what it made. Every step says what went wrong.
function Step([string]$name, [scriptblock]$block) {
    try {
        & $block | Out-Null
        Say "$name ok"
    } catch {
        Say "$name failed: $($_.Exception.Message)"
    }
}
$volume = Get-BitLockerVolume -MountPoint 'C:'
Say "bitlocker found $($volume.VolumeStatus) protection=$($volume.ProtectionStatus)"
if ($volume.VolumeStatus -eq 'FullyDecrypted') {
    Step 'enable with the TPM' {
        Enable-BitLocker -MountPoint 'C:' -EncryptionMethod XtsAes128 -UsedSpaceOnly -SkipHardwareTest `
            -TpmProtector -ErrorAction Stop
    }
}
$volume = Get-BitLockerVolume -MountPoint 'C:'
if (-not ($volume.KeyProtector | Where-Object KeyProtectorType -eq 'Tpm')) {
    Step 'TPM protector' { Add-BitLockerKeyProtector -MountPoint 'C:' -TpmProtector -ErrorAction Stop }
}
$volume = Get-BitLockerVolume -MountPoint 'C:'
if (-not ($volume.KeyProtector | Where-Object KeyProtectorType -eq 'Tpm')) {
    foreach ($line in (manage-bde -protectors -add C: -tpm 2>&1)) { if ("$line".Trim()) { Say "manage-bde $line" } }
}
if (-not ($volume.KeyProtector | Where-Object KeyProtectorType -eq 'RecoveryPassword')) {
    Step 'recovery password' { Add-BitLockerKeyProtector -MountPoint 'C:' -RecoveryPasswordProtector -ErrorAction Stop }
}
do {
    Start-Sleep -Seconds 15
    $volume = Get-BitLockerVolume -MountPoint 'C:'
    Say "bitlocker $($volume.VolumeStatus) $($volume.EncryptionPercentage)%"
} while ($volume.VolumeStatus -ne 'FullyEncrypted')
Step 'protection on' { Resume-BitLocker -MountPoint 'C:' -ErrorAction Stop }
$volume = Get-BitLockerVolume -MountPoint 'C:'
$types = ($volume.KeyProtector | ForEach-Object { $_.KeyProtectorType }) -join ','
Say "bitlocker protection=$($volume.ProtectionStatus) protectors=$types"
if ($volume.ProtectionStatus -ne 'On' -or $types -notmatch 'Tpm') {
    Say 'FAIL BitLocker is not protecting C: with the TPM'
    Stop-Computer -Force
    exit 1
}
$recovery = ($volume.KeyProtector | Where-Object KeyProtectorType -eq 'RecoveryPassword').RecoveryPassword
Say "recovery-password $recovery"
foreach ($line in (manage-bde -protectors -get C:)) { if ($line.Trim()) { Say "protector $($line.Trim())" } }

$c = Get-Partition -DriveLetter C
Resize-Partition -DriveLetter C -Size ($c.Size - 30GB)
$c = Get-Partition -DriveLetter C
Say "C: is now $([math]::Round($c.Size / 1GB, 1)) GiB"
foreach ($p in (Get-Partition -DiskNumber $c.DiskNumber)) {
    Say "partition $($p.PartitionNumber) $($p.GptType) offset=$($p.Offset) size=$($p.Size)"
}

Say 'DONE'
Stop-Computer -Force
