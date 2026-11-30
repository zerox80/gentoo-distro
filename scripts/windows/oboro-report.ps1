# Runs at every start of the dual boot test's Windows, as SYSTEM, and reports
# on COM1 how it started. A Windows that stops at BitLocker's recovery screen
# never gets here: the harness then sees no report at all.
function Say([string]$message) {
    try {
        $port = New-Object System.IO.Ports.SerialPort 'COM1', 115200, 'None', 8, 'One'
        $port.Open()
        $port.WriteLine("WINDOWS-BOOT: $message")
        $port.Close()
    } catch {}
}

Start-Sleep -Seconds 5
$volume = Get-BitLockerVolume -MountPoint 'C:'
$protectors = ($volume.KeyProtector | ForEach-Object { $_.KeyProtectorType }) -join ','
Say "secure-boot=$(Confirm-SecureBootUEFI) bitlocker=$($volume.ProtectionStatus) status=$($volume.VolumeStatus) protectors=$protectors"
# Recovery is logged by BitLocker; a start that needed the recovery password
# shows up here even if somebody typed it in.
$since = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime.AddMinutes(-10)
$recoveries = @(Get-WinEvent -FilterHashtable @{ LogName = 'Microsoft-Windows-BitLocker/BitLocker Management'; StartTime = $since } -ErrorAction SilentlyContinue |
    Where-Object { $_.Message -match 'recovery|Wiederherstellung' })
Say "recovery-events=$($recoveries.Count)"
foreach ($entry in (bcdedit /enum firmware)) { if ($entry -match 'description|Beschreibung|path|Pfad') { Say "firmware $($entry.Trim())" } }
Say 'OK'
Stop-Computer -Force
