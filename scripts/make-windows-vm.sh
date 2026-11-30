#!/usr/bin/env bash
# Installs a real Windows 11 into a VM, for the dual boot test
# (scripts/test-dualboot.sh). Nothing needs to be clicked.
#
#   scripts/make-windows-vm.sh <Windows 11 ISO>
#
# The ISO is not part of this repository: Microsoft offers Windows 11
# Enterprise as an evaluation download. Its language is taken from the file
# name (..._de-de.iso), or from LANG_TAG=de-DE.
#
# The VM is set up the way a PC is sold: UEFI with Secure Boot on and
# Microsoft's keys enrolled, a TPM 2.0, Windows on an NVMe disk with its own
# 100 MiB EFI system partition. At the first logon Windows turns BitLocker on,
# sealed to the TPM, and shrinks C: by 30 GiB to make room next to it (see
# scripts/windows/oboro-setup.ps1). Then it switches off.
#
# What is left in out/windows-vm is the starting point for every dual boot
# test, which works on copies of it: the disk (windows.qcow2), the firmware
# variables (OVMF_VARS.fd) and the TPM's state (tpm/). They belong together:
# BitLocker's key is sealed in this TPM, to this firmware's Secure Boot keys.
# The recovery password is in serial.log.
#
# Takes 30 to 60 minutes. Environment: MEMORY (MiB, default 6144, at least
# 4096), CPUS.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf
. scripts/vm.sh

iso=${1:?usage: scripts/make-windows-vm.sh <Windows 11 ISO>}
[ -f "$iso" ] || { echo "not found: $iso" >&2; exit 2; }
command -v swtpm >/dev/null || { echo "swtpm is needed for the VM's TPM" >&2; exit 2; }
if [ -z "${LANG_TAG:-}" ]; then
    LANG_TAG=$(basename "$iso" | sed -n 's/.*_\([a-z][a-z]\)-\([a-z][a-z]\)\.iso$/\1-\U\2/Ip')
    LANG_TAG=${LANG_TAG:-en-US}
fi
VM_MEMORY=$(( ${MEMORY:-6144} < 4096 ? 4096 : ${MEMORY:-6144} ))

work=out/windows-vm
tools_image="localhost/${DISTRO_ID}-isotools:${IMAGE_TAG:-latest}"
rm -rf "$work"
mkdir -p "$work/unattend"
trap vm_stop EXIT

# 80 GiB, of which C: gets 76 GiB before it is shrunk; the rest of the disk
# after it is Windows' recovery partition.
disk_gib=80
windows_mib=$(( 76 * 1024 ))
sed -e "s/@LANG@/$LANG_TAG/g" -e "s/@WINDOWS_MIB@/$windows_mib/g" \
    scripts/windows/autounattend.xml > "$work/unattend/autounattend.xml"
cp scripts/windows/oboro-setup.ps1 scripts/windows/oboro-report.ps1 "$work/unattend/"
# Windows Setup looks for autounattend.xml on every removable medium.
podman run --rm --network=none --security-opt label=disable \
    --volume "$PWD/$work:/work" "$tools_image" \
    xorriso -as mkisofs -quiet -J -r -V OBORO_UNATTEND -o /work/unattend.iso /work/unattend
qemu-img create -q -f qcow2 "$work/windows.qcow2" "${disk_gib}G"

echo ">>> installing Windows ($LANG_TAG) from $iso"
vm_args "$work" secure-boot
vm_tpm "$work"
VM_ARGS+=(-name "${DISTRO_ID}-windows-setup"
          -drive "if=none,id=win,format=qcow2,file=$work/windows.qcow2"
          -device nvme,drive=win,serial=WINDOWS,bootindex=1
          -drive "if=none,id=setup,media=cdrom,readonly=on,file=$iso"
          -device ide-cd,drive=setup,bus=ide.0,bootindex=2
          -drive "if=none,id=unattend,media=cdrom,readonly=on,file=$work/unattend.iso"
          -device ide-cd,drive=unattend,bus=ide.1)
vm_start "$work"

# Windows' DVD only starts after "Press any key to boot from CD or DVD",
# which shows for a few seconds. Not longer: the same key would then land
# on Setup's "Cancel" button.
for _ in $(seq 1 16); do
    scripts/qmp.py "$work/qmp.sock" send-key '{"keys": [{"type": "qcode", "data": "ret"}]}' >/dev/null 2>&1 || true
    sleep 0.5
done

SECONDS=0
reported=""
while vm_running; do
    [ "$SECONDS" -lt 10800 ] || { echo "Windows did not finish within three hours" >&2; vm_screenshot "$work" timeout; exit 1; }
    sleep 10
    [ $((SECONDS % 60)) -ge 10 ] || vm_screenshot "$work" progress
    line=$(grep -a 'WINDOWS-SETUP:' "$work/serial.log" 2>/dev/null | tail -n1 | tr -d '\r' || true)
    if [ -n "$line" ] && [ "$line" != "$reported" ]; then
        echo "    $line"
        reported=$line
    fi
done
grep -a -q 'WINDOWS-SETUP: DONE' "$work/serial.log" ||
    { echo "Windows switched off before its setup was done (see $work)" >&2; exit 1; }
echo ">>> Windows is installed, BitLocker is on and C: has room next to it ($SECONDS s)"
grep -a 'WINDOWS-SETUP:' "$work/serial.log" | tr -d '\r' | sed 's/^/    /'
