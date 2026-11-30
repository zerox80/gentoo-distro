#!/usr/bin/env bash
# Boots the ISO in a throwaway QEMU VM and checks that the desktop comes up.
#
# The VM never sees a real disk: its only disk is an image file under out/test
# (out/vm with --gui, so a window left open does not disturb a test run).
#
#   scripts/test-qemu.sh                 headless self-test, exit 0 on success
#   scripts/test-qemu.sh --gui           open a window and use the VM by hand
#   scripts/test-qemu.sh --bios          legacy BIOS instead of UEFI
#   scripts/test-qemu.sh --usb           present the ISO as a USB stick
#   scripts/test-qemu.sh --secure-boot   UEFI with Secure Boot on and Microsoft's
#                                        keys, as PCs are sold: the ISO's key is
#                                        enrolled in MokManager first, the way a
#                                        person does it, and the self-test checks
#                                        that Secure Boot is on
#   scripts/test-qemu.sh --timeout 900   seconds to wait for the self-test
#
# Environment: ISO (path to the image), MEMORY (MiB), CPUS.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf
. scripts/vm.sh

iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
firmware=uefi gui=0 usb=0 timeout=600
while [ $# -gt 0 ]; do
    case "$1" in
        --gui) gui=1 ;;
        --bios) firmware=bios ;;
        --secure-boot) firmware=secure-boot ;;
        --usb) usb=1 ;;
        --timeout) timeout=$2; shift ;;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
    shift
done
[ -f "$iso" ] || { echo "ISO not found: $iso (run build/build.sh first)" >&2; exit 2; }

work=out/test
[ "$gui" = 0 ] || work=out/vm
rm -rf "$work"
mkdir -p "$work"
qemu-img create -q -f qcow2 "$work/disk.qcow2" 32G

vm_args "$work" "$firmware"
VM_ARGS+=(-name "${DISTRO_ID}-test"
          -drive "if=none,id=disk0,format=qcow2,file=$work/disk.qcow2"
          -device virtio-blk-pci,drive=disk0,bootindex=2)
if [ "$usb" = 1 ]; then
    VM_ARGS+=(-drive "if=none,id=live,format=raw,readonly=on,file=$iso"
              -device usb-storage,drive=live,bootindex=1)
else
    VM_ARGS+=(-drive "if=none,id=live,media=cdrom,readonly=on,file=$iso"
              -device ide-cd,drive=live,bootindex=1)
fi

if [ "$gui" = 1 ]; then
    exec qemu-system-x86_64 "${VM_ARGS[@]}" -display gtk
fi

# Asks the live system to report its state on the serial port.
vm_credential distro.selftest 1
[ "$firmware" != secure-boot ] || vm_credential distro.secureboot on
vm_start "$work"
trap vm_stop EXIT

if [ "$firmware" = secure-boot ]; then
    # The firmware knows Microsoft's keys and not this ISO's: shim refuses
    # GRUB, and the key is enrolled from the boot image.
    echo "enrolling the ISO's key in MokManager"
    scripts/vm-mokmanager.py "$work" enroll-from-disk OBORO_BOOT ENROLL_THIS_KEY_IN_MOKMANAGER.cer ||
        { vm_screenshot "$work" mokmanager; echo "result: MokManager failed (see $work)"; exit 1; }
fi

echo "booting $iso ($firmware, $([ "$usb" = 1 ] && echo USB || echo DVD)), waiting up to ${timeout}s"
vm_wait "$work" "$timeout" DISTRO-SELFTEST
# Give the shell a moment to draw before the final picture.
[ "$VM_RESULT" != pass ] || sleep 15
vm_screenshot "$work" final

vm_report "$work" DISTRO-SELFTEST
echo "result: $VM_RESULT after ${VM_ELAPSED}s (screenshots and serial log in $work)"
[ "$VM_RESULT" = pass ]
