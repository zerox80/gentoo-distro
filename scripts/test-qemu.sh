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
#   scripts/test-qemu.sh --timeout 900   seconds to wait for the self-test
#
# Environment: ISO (path to the image), MEMORY (MiB), CPUS.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf

iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
memory=${MEMORY:-4096}
cpus=${CPUS:-4}
firmware=uefi gui=0 usb=0 timeout=600
while [ $# -gt 0 ]; do
    case "$1" in
        --gui) gui=1 ;;
        --bios) firmware=bios ;;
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

args=(
    -name "${DISTRO_ID}-test"
    -machine q35 -smp "$cpus" -m "$memory"
    -device virtio-vga
    -device qemu-xhci -device usb-tablet
    -netdev user,id=net0 -device virtio-net-pci,netdev=net0
    -drive "if=none,id=disk0,format=qcow2,file=$work/disk.qcow2"
    -device virtio-blk-pci,drive=disk0,bootindex=2
    -serial "file:$work/serial.log"
    -qmp "unix:$work/qmp.sock,server=on,wait=off"
    # Asks the live system to report its state on the serial port.
    -smbios "type=11,value=io.systemd.credential:distro.selftest=1"
)
if [ -w /dev/kvm ]; then
    args+=(-accel kvm -cpu host)
else
    echo "warning: /dev/kvm is not usable, falling back to slow emulation" >&2
    args+=(-accel tcg -cpu max)
fi
if [ "$usb" = 1 ]; then
    args+=(-drive "if=none,id=live,format=raw,readonly=on,file=$iso"
           -device usb-storage,drive=live,bootindex=1)
else
    args+=(-drive "if=none,id=live,media=cdrom,readonly=on,file=$iso"
           -device ide-cd,drive=live,bootindex=1)
fi
if [ "$firmware" = uefi ]; then
    code="" vars=""
    for dir in /usr/share/edk2/ovmf /usr/share/OVMF /usr/share/edk2-ovmf/x64 /usr/share/qemu; do
        for pair in OVMF_CODE.fd:OVMF_VARS.fd OVMF_CODE_4M.fd:OVMF_VARS_4M.fd; do
            if [ -f "$dir/${pair%%:*}" ] && [ -f "$dir/${pair##*:}" ]; then
                code=$dir/${pair%%:*} vars=$dir/${pair##*:}
                break 2
            fi
        done
    done
    [ -n "$code" ] || { echo "UEFI firmware (OVMF) not found" >&2; exit 2; }
    cp "$vars" "$work/OVMF_VARS.fd"
    args+=(-drive "if=pflash,format=raw,unit=0,readonly=on,file=$code"
           -drive "if=pflash,format=raw,unit=1,file=$work/OVMF_VARS.fd")
fi

if [ "$gui" = 1 ]; then
    exec qemu-system-x86_64 "${args[@]}" -display gtk
fi

qemu-system-x86_64 "${args[@]}" -display none -daemonize -pidfile "$work/qemu.pid"
pid=$(cat "$work/qemu.pid")
trap 'kill "$pid" 2>/dev/null || true' EXIT

screenshot() { # <name>; PNG where QEMU supports it, PPM otherwise
    scripts/qmp.py "$work/qmp.sock" screendump \
        "{\"filename\": \"$PWD/$work/$1.png\", \"format\": \"png\"}" >/dev/null 2>&1 ||
    scripts/qmp.py "$work/qmp.sock" screendump \
        "{\"filename\": \"$PWD/$work/$1.ppm\"}" >/dev/null 2>&1 || true
}

echo "booting $iso ($firmware, $([ "$usb" = 1 ] && echo USB || echo DVD)), waiting up to ${timeout}s"
# One notch of the mouse wheel, sent when the self-test asks for it.
wheel='{"events": [{"type": "btn", "data": {"down": true, "button": "wheel-down"}},
                   {"type": "btn", "data": {"down": false, "button": "wheel-down"}}]}'

result=timeout
SECONDS=0
while [ "$SECONDS" -lt "$timeout" ]; do
    sleep 2
    kill -0 "$pid" 2>/dev/null || { result="qemu exited"; break; }
    [ $((SECONDS % 30)) -ge 2 ] || screenshot "progress"
    if grep -q 'DISTRO-SELFTEST: PASS' "$work/serial.log" 2>/dev/null; then result=pass; break; fi
    if grep -q 'DISTRO-SELFTEST: FAIL' "$work/serial.log" 2>/dev/null; then result=fail; break; fi
    if grep -q 'DISTRO-SELFTEST: REQUEST scroll' "$work/serial.log" 2>/dev/null; then
        scripts/qmp.py "$work/qmp.sock" input-send-event "$wheel" >/dev/null 2>&1 || true
    fi
done
elapsed=$SECONDS
# Give the shell a moment to draw before the final picture.
[ "$result" != pass ] || sleep 15
screenshot "final"

grep -a 'DISTRO-SELFTEST' "$work/serial.log" 2>/dev/null | tr -d '\r' | grep -v 'REQUEST' || true
echo "result: $result after ${elapsed}s (screenshots and serial log in $work)"
[ "$result" = pass ]
