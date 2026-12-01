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
#   scripts/test-qemu.sh --foreign-menu  a second disk carries the ISO's id file
#                                        and a boot menu of its own, the way
#                                        someone with the switched-off computer
#                                        could leave them on its ESP: the ISO's
#                                        GRUB must take the menu of the medium
#                                        it was started from all the same
#   scripts/test-qemu.sh --tampered-initramfs
#                                        a copy of the ISO with one byte of its
#                                        initramfs changed: the ISO's GRUB, which
#                                        carries the checksums of its kernel and
#                                        initramfs, must refuse to start it
#   scripts/test-qemu.sh --timeout 900   seconds to wait for the self-test
#
# Environment: ISO (path to the image), MEMORY (MiB), CPUS.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf
. scripts/vm.sh

iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
firmware=uefi gui=0 usb=0 timeout=600 foreign=0 tampered=0
while [ $# -gt 0 ]; do
    case "$1" in
        --gui) gui=1 ;;
        --bios) firmware=bios ;;
        --secure-boot) firmware=secure-boot ;;
        --usb) usb=1 ;;
        --foreign-menu) foreign=1 ;;
        --tampered-initramfs) tampered=1 ;;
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

if [ "$tampered" = 1 ]; then
    # A reflink copy costs nothing on btrfs. One byte in the middle of
    # /boot/initramfs.img is changed, where isoinfo says the file lies.
    lba=$(isoinfo -R -l -i "$iso" | sed -n '/^Directory listing of \/boot\/$/,/^$/p' |
        sed -n 's/.*\[ *\([0-9]*\) [0-9]*\]  initramfs\.img *$/\1/p')
    [ -n "$lba" ] || { echo "/boot/initramfs.img not found in $iso" >&2; exit 1; }
    cp --reflink=auto "$iso" "$work/tampered.iso"
    python3 -I -c '
import sys
path, offset = sys.argv[1], int(sys.argv[2])
with open(path, "r+b") as iso:
    iso.seek(offset)
    byte = iso.read(1)
    iso.seek(offset)
    iso.write(bytes([byte[0] ^ 0xFF]))' "$work/tampered.iso" $((lba * 2048 + 4 * 1024 * 1024))
    iso=$work/tampered.iso
    echo "one byte of /boot/initramfs.img changed in a copy of the ISO"
fi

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

if [ "$foreign" = 1 ]; then
    # A FAT disk with the id file the ISO's GRUB looks for (its name is in
    # every copy of the ISO) and a menu that only reports on the serial port.
    # It comes before the DVD and the USB stick in GRUB's list of disks.
    id_file=$(isoinfo -R -f -i "$iso" | grep -E '^/boot/grub/[^/]+\.id$' | head -n1)
    [ -n "$id_file" ] || { echo "the ISO has no id file in /boot/grub" >&2; exit 1; }
    printf '%s\n' "serial --unit=0 --speed=115200" "terminal_output serial console" \
        "echo \"DISTRO-SELFTEST: FAIL the ISO's GRUB took the boot menu of another disk\"" \
        "sleep 5" "halt" > "$work/foreign-grub.cfg"
    # An EFI system partition on a GPT disk, as on any computer.
    mkfs.vfat -C -n FOREIGN "$work/foreign-esp.img" 65536 >/dev/null
    mmd -i "$work/foreign-esp.img" ::/boot ::/boot/grub
    mcopy -i "$work/foreign-esp.img" "$work/foreign-grub.cfg" ::/boot/grub/grub.cfg
    : > "$work/foreign.id"
    mcopy -i "$work/foreign-esp.img" "$work/foreign.id" "::$id_file"
    truncate -s 80M "$work/foreign.img"
    echo 'label: gpt
start=2048, size=131072, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B' | sfdisk --quiet "$work/foreign.img"
    dd if="$work/foreign-esp.img" of="$work/foreign.img" bs=1M seek=1 conv=notrunc status=none
    VM_ARGS+=(-drive "if=none,id=foreign,format=raw,file=$work/foreign.img"
              -device nvme,drive=foreign,serial=FOREIGN,bootindex=3)
    echo "a second disk carries $id_file and a boot menu of its own"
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
if [ "$tampered" = 1 ]; then
    # GRUB says so on the console, which the firmware copies to the serial port.
    if vm_wait_for "$work" 180 "are not the ones this GRUB was built with"; then
        VM_RESULT=pass
        if vm_wait_for "$work" 30 "DISTRO-SELFTEST: START"; then VM_RESULT=fail; fi
    else
        VM_RESULT=fail
    fi
    VM_ELAPSED=$SECONDS
    vm_screenshot "$work" final
    echo "result: $VM_RESULT after ${VM_ELAPSED}s: the changed initramfs was $([ "$VM_RESULT" = pass ] && echo refused || echo "NOT refused") (screenshots and serial log in $work)"
    [ "$VM_RESULT" = pass ]
    exit
fi
vm_wait "$work" "$timeout" DISTRO-SELFTEST
# Give the shell a moment to draw before the final picture.
[ "$VM_RESULT" != pass ] || sleep 15
vm_screenshot "$work" final

vm_report "$work" DISTRO-SELFTEST
echo "result: $VM_RESULT after ${VM_ELAPSED}s (screenshots and serial log in $work)"
[ "$VM_RESULT" = pass ]
