#!/usr/bin/env bash
# Tests the updater on an installed system in a VM.
#
#   scripts/test-update.sh          cut the power in the middle of an update,
#                                   then go back to the restore point
#   scripts/test-update.sh --gui    open the updater app with pending updates
#                                   and take pictures (out/update/*.png)
#   scripts/test-update.sh --sync   fetch Gentoo's current package information
#                                   and report the real pending updates. Needs
#                                   a network and installs nothing; what it
#                                   reports depends on the day.
#   scripts/test-update.sh --sync-apply   the same, then install what was found
#   --dev   lay the working tree's updater over the installed one
#   --fresh install again instead of reusing out/update/base.img
#
# What "cut the power" means here: the VM process is killed while a package
# is being installed. The disk image keeps whatever had reached it.
#
# The first run installs the ISO to a disk image (scripts/test-install.sh) and
# keeps a pristine copy; later runs start from that copy. Environment: ISO.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf
. scripts/vm.sh

gui=0 dev=0 fresh=0 sync=0 sync_mode=sync
for arg in "$@"; do
    case "$arg" in
        --gui) gui=1 ;;
        --sync) sync=1 ;;
        --sync-apply) sync=1; sync_mode=sync-apply ;;
        --dev) dev=1 ;;
        --fresh) fresh=1 ;;
        *) echo "unknown option: $arg" >&2; exit 2 ;;
    esac
done

work=out/update
mkdir -p "$work"
[ "$fresh" = 0 ] || rm -f "$work/base.img"
# A system installed from an older ISO would run the old code and pass.
iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
if [ -f "$work/base.img" ] && [ "$iso" -nt "$work/base.img" ]; then
    echo ">>> the ISO is newer than the installed system; installing again"
    rm -f "$work/base.img"
fi
if [ ! -f "$work/base.img" ]; then
    echo ">>> installing a system to update"
    scripts/test-install.sh isolated | sed 's/^/    /'
    mv out/install-isolated/target.img "$work/base.img"
fi
trap vm_stop EXIT

boot() { # <mode>
    vm_args "$work" uefi
    VM_ARGS+=(-name "${DISTRO_ID}-update"
              -drive "if=none,id=disk0,format=raw,file=$work/disk.img"
              -device virtio-blk-pci,drive=disk0)
    vm_credential distro.updatetest "$1"
    [ "$dev" = 0 ] || vm_overlay "$work"
    vm_start "$work"
}

if [ "$sync" = 1 ]; then
    cp --reflink=auto --sparse=always "$work/base.img" "$work/disk.img"
    rm -f "$work/OVMF_VARS.fd"
    echo ">>> looking for real updates (this downloads Gentoo's package information)"
    boot "$sync_mode"
    vm_wait "$work" 2700 DISTRO-UPDATETEST
    vm_report "$work" DISTRO-UPDATETEST | sed 's/^/    /'
    vm_stop
    echo "    result: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ]
    exit
fi

if [ "$gui" = 1 ]; then
    [ -f "$work/disk.img" ] || cp --reflink=auto --sparse=always "$work/base.img" "$work/disk.img"
    rm -f "$work/OVMF_VARS.fd"
    boot gui
    vm_wait_for "$work" 600 "GUI-READY" || { echo "the session did not come up" >&2; exit 1; }
    # Open the app the way a user does: from the search.
    scripts/vm-click.py "$work/qmp.sock" 640 30
    sleep 2
    scripts/vm-type.py "$work/qmp.sock" Updates --enter
    sleep 8
    vm_screenshot "$work" app-pending
    echo "running (pid $VM_PID); control socket $work/qmp.sock"
    trap - EXIT
    exit 0
fi

cp --reflink=auto --sparse=always "$work/base.img" "$work/disk.img"
rm -f "$work/OVMF_VARS.fd"
[ "$dev" = 0 ] || echo "    development overlay applied: this run does not test the ISO as built"

echo ">>> starting an update and cutting the power in the middle of it"
boot powercut
if ! vm_wait_for "$work" 900 "READY-FOR-POWERCUT"; then
    vm_report "$work" DISTRO-UPDATETEST | sed 's/^/    /'
    echo "    the update never reached the point where the power is cut" >&2
    exit 1
fi
sleep 3
kill -9 "$VM_PID"
# The disk image stays locked until the killed process is gone; started
# earlier than that, the next VM cannot open it.
for _ in $(seq 1 50); do kill -0 "$VM_PID" 2>/dev/null || break; sleep 0.2; done
VM_PID=""
vm_report "$work" DISTRO-UPDATETEST | sed 's/^/    /'
cp "$work/serial.log" "$work/serial-before-cut.log"
echo "    power cut"

echo ">>> switching on again"
boot powercut
vm_wait "$work" 1800 DISTRO-UPDATETEST
vm_screenshot "$work" end
vm_report "$work" DISTRO-UPDATETEST | sed 's/^/    /'
vm_stop
cp "$work/serial.log" "$work/serial-after-cut.log"
echo "    result: $VM_RESULT after ${VM_ELAPSED}s"
[ "$VM_RESULT" = pass ]
echo ">>> passed (evidence in $work)"
