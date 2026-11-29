#!/usr/bin/env bash
# Tests the installer for .deb and .rpm files on an installed system in a VM.
#
#   scripts/test-pkg.sh         install, update and remove GNU hello as Debian
#                               and as Fedora ship it, plus packages made for
#                               the test; try the ones that must be refused
#   scripts/test-pkg.sh --env   compatibility environments, as the test user:
#                               Debian's xterm (which the system itself must
#                               refuse) in Ubuntu, the daily update, the move
#                               to a newer Ubuntu, Fedora's hello in Fedora
#   scripts/test-pkg.sh --gui   put real packages in the test user's Downloads
#                               and leave the VM running, for screenshots
#   --dev   lay the working tree's code over the installed one
#   --fresh install again instead of reusing out/update/base.img
#
# Needs a network: the real packages are fetched from Debian's and Fedora's
# archives (and checked against fixed checksums); --env also downloads the
# Ubuntu and Fedora images and what the packages need. Environment: ISO.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf
. scripts/vm.sh

gui=0 dev=0 fresh=0 mode=run
for arg in "$@"; do
    case "$arg" in
        --gui) gui=1 mode=gui ;;
        --env) mode=env ;;
        --dev) dev=1 ;;
        --fresh) fresh=1 ;;
        *) echo "unknown option: $arg" >&2; exit 2 ;;
    esac
done

base=out/update/base.img
work=out/pkgtest
[ "$mode" != env ] || work=out/pkgtest-env
mkdir -p "$work" out/update
[ "$fresh" = 0 ] || rm -f "$base"
# A system installed from an older ISO would run the old code and pass.
iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
if [ -f "$base" ] && [ "$iso" -nt "$base" ]; then
    echo ">>> the ISO is newer than the installed system; installing again"
    rm -f "$base"
fi
if [ ! -f "$base" ]; then
    echo ">>> installing a system to test on"
    scripts/test-install.sh isolated | sed 's/^/    /'
    mv out/install-isolated/target.img "$base"
fi
cp --reflink=auto --sparse=always "$base" "$work/disk.img"
rm -f "$work/OVMF_VARS.fd"
trap vm_stop EXIT

vm_args "$work" uefi
VM_ARGS+=(-name "${DISTRO_ID}-pkgtest"
          -drive "if=none,id=disk0,format=raw,file=$work/disk.img"
          -device virtio-blk-pci,drive=disk0)
vm_credential distro.pkgtest "$mode"
if [ "$dev" = 1 ]; then
    vm_overlay "$work"
    echo "    development overlay applied: this run does not test the ISO as built"
fi
vm_start "$work"

if [ "$gui" = 1 ]; then
    vm_wait_for "$work" 600 "GUI-READY" || { vm_report "$work" DISTRO-PKGTEST; exit 1; }
    echo "running (pid $VM_PID); control socket $work/qmp.sock"
    trap - EXIT
    exit 0
fi

if [ "$mode" = env ]; then
    echo ">>> installing, updating, moving and removing packages in compatibility environments"
    vm_wait "$work" 3600 DISTRO-PKGTEST
else
    echo ">>> installing, updating and removing packages"
    vm_wait "$work" 1500 DISTRO-PKGTEST
fi
vm_report "$work" DISTRO-PKGTEST | sed 's/^/    /'
vm_stop
echo "    result: $VM_RESULT after ${VM_ELAPSED}s"
[ "$VM_RESULT" = pass ]
echo ">>> passed (evidence in $work)"
