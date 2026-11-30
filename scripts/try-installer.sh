#!/usr/bin/env bash
# Opens the live ISO in a VM that looks like a laptop with Windows and
# BitLocker on its internal disk and an empty external USB disk, so the
# installer can be tried by hand without any risk.
#
#   scripts/try-installer.sh              open a window
#   scripts/try-installer.sh --headless   no window; drive it with
#                                         scripts/vm-click.py and vm-type.py
#   scripts/try-installer.sh --autostart  start the installer on login
#   scripts/try-installer.sh --dev        use the working tree's installer files
#   scripts/try-installer.sh --fake-gpu 10de:2504
#                                         let the installer find an NVIDIA
#                                         card (here an RTX 3060) that the VM
#                                         does not have
#   scripts/try-installer.sh --check      after the VM is closed: compare the
#                                         Windows disk with how it started
#
# Both disks are image files under out/try. Environment: ISO.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf
. scripts/vm.sh

in_tools() {
    podman run --rm --network=none --security-opt label=disable --volume "$PWD:/repo" \
        --workdir /repo "localhost/${DISTRO_ID}-isotools:${IMAGE_TAG:-latest}" "$@"
}

headless=0 autostart=0 dev=0 check=0 fake_gpu=""
while [ $# -gt 0 ]; do
    case "$1" in
        --check) check=1 ;;
        --headless) headless=1 ;;
        --autostart) autostart=1 ;;
        --dev) dev=1 ;;
        --fake-gpu) fake_gpu=$2; shift ;;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
    shift
done
iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
[ -f "$iso" ] || { echo "ISO not found: $iso (run build/build.sh first)" >&2; exit 2; }

work=out/try
if [ "$check" = 1 ]; then
    # "identical" is what an installation to the USB disk must leave behind.
    # After installing next to Windows, pass MODE=alongside.
    in_tools python3 scripts/verify-windows-disk.py snapshot "$work/windows.img" "$work/windows-after.json"
    in_tools python3 scripts/verify-windows-disk.py compare \
        "$work/windows-before.json" "$work/windows-after.json" "${MODE:-identical}"
    exit
fi
rm -rf "$work"
mkdir -p "$work"
in_tools python3 scripts/make-windows-disk.py "$work/windows.img" >/dev/null 2>&1
in_tools python3 scripts/verify-windows-disk.py snapshot "$work/windows.img" "$work/windows-before.json"
truncate -s 32G "$work/usb.img"

vm_args "$work" uefi
VM_ARGS+=(-name "${DISTRO_ID}-try"
          -drive "if=none,id=live,media=cdrom,readonly=on,file=$iso"
          -device ide-cd,drive=live,bootindex=1
          -drive "if=none,id=win,format=raw,file=$work/windows.img"
          -device nvme,drive=win,serial=WINDOWS
          -drive "if=none,id=usb,format=raw,file=$work/usb.img"
          -device usb-storage,bus=xhci.0,drive=usb,serial=OBOROTARGET)
[ "$autostart" = 0 ] || vm_credential distro.autostart oboro-install
[ -z "$fake_gpu" ] || vm_credential distro.fakepci "$fake_gpu"
[ "$dev" = 0 ] || vm_overlay "$work"

if [ "$headless" = 0 ]; then
    exec qemu-system-x86_64 "${VM_ARGS[@]}" -display gtk
fi
vm_start "$work"
echo "running (pid $VM_PID); control socket $work/qmp.sock; stop it with: kill $VM_PID"
