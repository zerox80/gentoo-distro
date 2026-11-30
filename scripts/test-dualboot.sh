#!/usr/bin/env bash
# Installs Oboro OS next to a real Windows 11 with BitLocker, Secure Boot on
# the whole time, and proves that Windows still starts without asking for its
# recovery key.
#
#   scripts/test-dualboot.sh [--dev] [--system locale,layout,variant,zone]
#
# Needs the Windows VM that scripts/make-windows-vm.sh makes (out/windows-vm)
# and the ISO. Every run works on copies: the disk as a qcow2 layer on top of
# Windows' own, the firmware variables and the TPM's state.
#
#   1. Windows starts: BitLocker unlocks with the TPM and reports on COM1
#   2. the ISO starts: its key is enrolled in MokManager (Secure Boot stays
#      on), and the installer installs into the free space next to Windows
#      with the confirmations a user gives
#   3. Oboro OS starts: its own key is enrolled with the installer's code;
#      the self-test checks the desktop, that Secure Boot is on, that the
#      firmware's keys are what they were, and asks the firmware to start
#      "Windows Boot Manager" once next, as its boot menu does
#   4. Windows starts again: if BitLocker wanted its recovery key, Windows
#      would stop at that screen and never report
#   5. Oboro OS starts again, by itself, from the top of the boot order
#
# --dev lays the working tree's installer and system files over the ISO's,
# as in scripts/test-install.sh. Environment: ISO, MEMORY, CPUS.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf
. scripts/vm.sh

dev=0 system="de_DE.UTF-8,de,nodeadkeys,Europe/Berlin"
while [ $# -gt 0 ]; do
    case "$1" in
        --dev) dev=1 ;;
        --system) system=$2; shift ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
    shift
done
iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
base=out/windows-vm
[ -f "$iso" ] || { echo "ISO not found: $iso (run build/build.sh first)" >&2; exit 2; }
[ -f "$base/windows.qcow2" ] && [ -d "$base/tpm" ] && grep -a -q 'WINDOWS-SETUP: DONE' "$base/serial.log" ||
    { echo "no Windows VM in $base (run scripts/make-windows-vm.sh first)" >&2; exit 2; }
VM_MEMORY=$(( ${MEMORY:-6144} < 4096 ? 4096 : ${MEMORY:-6144} ))

work=out/dualboot
rm -rf "$work"
mkdir -p "$work"
trap vm_stop EXIT
qemu-img create -q -f qcow2 -F qcow2 -b "$PWD/$base/windows.qcow2" "$work/windows.qcow2"
cp "$base/OVMF_VARS.fd" "$work/OVMF_VARS.fd"
cp -a "$base/tpm" "$work/tpm"

machine() { # <name>: the PC: Secure Boot, TPM, the one NVMe disk with Windows
    vm_args "$work" secure-boot
    vm_tpm "$work"
    VM_ARGS+=(-name "${DISTRO_ID}-dualboot-$1"
              -drive "if=none,id=win,format=qcow2,file=$work/windows.qcow2"
              -device nvme,drive=win,serial=WINDOWS,bootindex=2)
}
windows_starts() { # <label>
    machine "windows-$1"
    vm_start "$work"
    SECONDS=0
    while vm_running && [ "$SECONDS" -lt 900 ]; do
        grep -a -q 'WINDOWS-BOOT: OK' "$work/serial.log" 2>/dev/null && break
        sleep 5
        [ $((SECONDS % 60)) -ge 5 ] || vm_screenshot "$work" "windows-$1"
    done
    vm_screenshot "$work" "windows-$1"
    for _ in $(seq 1 60); do vm_running || break; sleep 2; done
    vm_stop
    cp "$work/serial.log" "$work/serial-windows-$1.log"
    grep -a 'WINDOWS-BOOT:' "$work/serial-windows-$1.log" | tr -d '\r' | sed 's/^/    /'
    if ! grep -a -q 'WINDOWS-BOOT: OK' "$work/serial-windows-$1.log"; then
        echo "    Windows did not finish starting: BitLocker recovery? (screenshot $work/windows-$1.png)"
        return 1
    fi
    grep -a -q 'WINDOWS-BOOT: secure-boot=True bitlocker=On' "$work/serial-windows-$1.log" ||
        { echo "    Windows started, but not with Secure Boot and BitLocker on"; return 1; }
    grep -a -q 'WINDOWS-BOOT: recovery-events=0' "$work/serial-windows-$1.log" ||
        { echo "    BitLocker logged a recovery"; return 1; }
}

echo ">>> [dual boot] Windows starts as it did before"
windows_starts before

echo ">>> [dual boot] installing next to Windows from $iso as $system"
machine install
VM_ARGS+=(-drive "if=none,id=live,media=cdrom,readonly=on,file=$iso"
          -device ide-cd,drive=live,bootindex=1)
vm_credential distro.installtest alongside
vm_credential distro.installsystem "$system"
[ "$dev" = 0 ] || vm_overlay "$work"
vm_start "$work"
echo "    enrolling the ISO's key in MokManager"
scripts/vm-mokmanager.py "$work" enroll-from-disk OBORO_BOOT ENROLL_THIS_KEY_IN_MOKMANAGER.cer ||
    { vm_screenshot "$work" mokmanager; echo "    MokManager failed (see $work)"; exit 1; }
vm_wait "$work" 2700 DISTRO-INSTALLTEST
vm_report "$work" DISTRO-INSTALLTEST | sed 's/^/    /'
vm_screenshot "$work" install
for _ in $(seq 1 45); do vm_running || break; sleep 2; done
vm_stop
cp "$work/serial.log" "$work/serial-install.log"
[ "$VM_RESULT" = pass ] || { echo "    install: $VM_RESULT"; exit 1; }
firmware_keys=$(grep -a 'DISTRO-INSTALLTEST: FIRMWARE-KEYS' "$work/serial-install.log" | tail -n1 |
    sed 's/.*FIRMWARE-KEYS //' | tr -d '\r')
code=$(grep -a 'DISTRO-INSTALLTEST: SECUREBOOT' "$work/serial-install.log" | tail -n1 |
    sed 's/.*SECUREBOOT //' | tr -d '\r' |
    python3 -c 'import json, sys; print((json.loads(sys.stdin.read() or "{}") or {}).get("code", ""))')
[ -n "$code" ] || { echo "    the installer queued no key for enrolment"; exit 1; }

echo ">>> [dual boot] Oboro OS starts; its key is enrolled with the installer's code"
machine installed
vm_credential distro.selftest tester
vm_credential distro.expect "$system"
vm_credential distro.secureboot "${firmware_keys:-on}"
vm_credential distro.bootnext "Windows Boot Manager"
[ "$dev" = 0 ] || vm_overlay "$work"
vm_start "$work"
scripts/vm-mokmanager.py "$work" enroll-mok "$code" ||
    { vm_screenshot "$work" mokmanager; echo "    MokManager failed (see $work)"; exit 1; }
vm_wait "$work" 600 DISTRO-SELFTEST
vm_screenshot "$work" installed
vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
vm_stop
cp "$work/serial.log" "$work/serial-installed.log"
[ "$VM_RESULT" = pass ] || { echo "    installed system: $VM_RESULT"; exit 1; }

echo ">>> [dual boot] Windows starts from the firmware's boot menu, Secure Boot on"
windows_starts after

echo ">>> [dual boot] Oboro OS starts again by itself"
machine again
vm_credential distro.selftest tester
vm_credential distro.expect "$system"
vm_credential distro.secureboot "${firmware_keys:-on}"
[ "$dev" = 0 ] || vm_overlay "$work"
vm_start "$work"
vm_wait "$work" 600 DISTRO-SELFTEST
vm_report "$work" DISTRO-SELFTEST | grep -E 'secure boot|firmware keys|machine key|signed kernel|PASS|FAIL' | sed 's/^/    /'
vm_stop
cp "$work/serial.log" "$work/serial-again.log"
[ "$VM_RESULT" = pass ] || { echo "    second start: $VM_RESULT"; exit 1; }

echo ">>> [dual boot] passed: Windows with BitLocker and Oboro OS start side by side with Secure Boot on (evidence in $work)"
