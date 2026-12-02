#!/usr/bin/env bash
# Installs the ISO in a VM without any interaction and proves the result.
#
#   scripts/test-install.sh isolated     to a USB disk, next to a simulated
#                                        Windows with BitLocker
#   scripts/test-install.sh whole-disk   to a second internal disk, next to
#                                        the same Windows
#   scripts/test-install.sh alongside    into the free space of the Windows disk
#   scripts/test-install.sh shrink-ntfs  next to a Windows without BitLocker
#                                        that fills its disk: room is made by
#                                        shrinking it
#   scripts/test-install.sh shrink-ext4  the same next to a Linux on ext4
#   scripts/test-install.sh external-free
#           to a USB disk that keeps what is on it: an exFAT partition in
#           front, the system goes into part of the free space behind it
#           (--size, 24 GiB unless given) and the rest stays free
#   scripts/test-install.sh external-replace
#           to a USB disk prepared the way people do it on another computer:
#           a partition left without a file system for Linux, and an exFAT
#           one beside it. The blank one is replaced (an EFI system partition
#           is made in its place too); the exFAT one must stay as it was
#
#   --size <GiB>
#           the size the user picks for the system on the size slider (whole
#           disk, external disk or free space): the rest must stay
#           unallocated, which is checked on the disk afterwards
#   --extras multimedia+nvidia-current
#           also install optional software from the medium. The installed
#           system's self-test then checks each component. There is no NVIDIA
#           card in the VM: for the driver this proves that it installs, that
#           its kernel module fits the kernel and that the system still boots,
#           not that it drives a card.
#   --system de_DE.UTF-8,de,nodeadkeys,Europe/Berlin
#           the language, keyboard layout, variant and time zone to install
#           with. Each scenario has a default of its own, so that a run of all
#           three covers a plain layout, one with a variant and one that is
#           not Latin (which gets US English beside it):
#             isolated    de_DE.UTF-8,de,nodeadkeys,Europe/Berlin
#             whole-disk  fr_FR.UTF-8,fr,,Europe/Paris
#             alongside   ru_RU.UTF-8,ru,,Europe/Moscow
#           Japanese (ja_JP.UTF-8,jp,,Asia/Tokyo), Chinese or Korean also get
#           their input method, which the self-test checks too.
#           The installed system's self-test checks every one of them.
#   --encrypt <password>
#           encrypt the system with this password. The installed system gets
#           it at the start the way systemd takes a password it is given
#           (credential cryptsetup.passphrase); the self-test checks that the
#           root is the opened LUKS volume and that the initramfs was told the
#           keyboard layout to ask with.
#   --secure-boot
#           UEFI with Secure Boot on and Microsoft's keys enrolled, as PCs are
#           sold. The ISO's key is enrolled in MokManager first, the way a
#           person does it; after the installation the installed system's key
#           is enrolled with the code the installer showed (from the disk, for
#           an isolated installation on a computer that has never seen it).
#           The installed system's self-test then checks that Secure Boot is
#           still on, that the firmware's keys are what they were, and that
#           its kernel is signed with its own key.
#   --tpm   with --secure-boot and --encrypt: the VM gets a TPM 2.0 and the
#           system is installed to be opened with it. The first start is given
#           the password and must bind the volume to the TPM; a second start is
#           given no password at all and must reach the desktop, opened by the
#           TPM. Its self-test also checks that the system started from a
#           signed kernel image and that the TPM refuses once it runs. A third
#           start follows an edit of the unencrypted /boot (init=/bin/sh in
#           every boot entry, scripts/tamper-boot-menu.py): it must be the
#           ordinary one, with nothing of the edit in the kernel's command line.
#           Unless isolated, a fourth start goes through a GRUB signed with the
#           other key in shim's list (the ISO's, which the builder has), put in
#           place of the system's own on the ESP, that starts the system's
#           kernel image: the TPM refuses, the password is given, and tpm-seal
#           must not bind the disk to that state. With --size, a swap
#           partition is then put in the free space; the last start, with the
#           system's own GRUB back, must be opened by the TPM again and must
#           not use that swap. A last start runs a copy of the kernel image
#           from the ESP, with a credential for the package test beside it
#           (/loader/credentials): the test units must not take it.
#   --dev   lay the working tree's installer and system files over the ones on
#           the ISO, for the installation and again for the installed system's
#           self-test, to try a change without rebuilding. A result with --dev says
#           nothing about the ISO itself.
#
# Each run does four things:
#   1. boots the ISO and lets it install with the confirmations a user would
#      give for that scenario
#   2. compares the Windows disk with a snapshot taken before
#   3. boots the installed system and runs the desktop self-test in it
#   4. compares the Windows disk again
#
# Every disk is an image file under out/install-<scenario>. Environment: ISO.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf
. scripts/vm.sh

scenario="" dev=0 extras="" system="" firmware=uefi passphrase="" tpm="" size="" target_boot=""
while [ $# -gt 0 ]; do
    case "$1" in
        isolated|whole-disk|alongside|shrink-ntfs|shrink-ext4|external-free|external-replace) scenario=$1 ;;
        --size) size=$2; shift ;;
        --extras) extras=$2; shift ;;
        --system) system=$2; shift ;;
        --dev) dev=1 ;;
        --secure-boot) firmware=secure-boot ;;
        --encrypt) passphrase=$2; shift ;;
        --tpm) tpm=1 ;;
        *) echo "unknown argument: $1" >&2; exit 2 ;;
    esac
    shift
done
[ -n "$scenario" ] || { sed -n '2,/^set -euo/{/^set -euo/!p}' "$0" >&2; exit 2; }
if [ -n "$tpm" ] && { [ -z "$passphrase" ] || [ "$firmware" != secure-boot ]; }; then
    echo "--tpm needs --encrypt and --secure-boot" >&2; exit 2
fi
case "$size" in ""|[1-9]|[1-9][0-9]|[1-9][0-9][0-9]) ;; *) echo "--size takes whole GiB, not '$size'" >&2; exit 2 ;; esac
[ "$scenario" != external-free ] || size=${size:-24}
if [ -z "$system" ]; then
    case "$scenario" in
        isolated)   system="de_DE.UTF-8,de,nodeadkeys,Europe/Berlin" ;;
        whole-disk) system="fr_FR.UTF-8,fr,,Europe/Paris" ;;
        alongside)  system="ru_RU.UTF-8,ru,,Europe/Moscow" ;;
        shrink-*)   system="de_DE.UTF-8,de,,Europe/Berlin" ;;
        external-*) system="de_DE.UTF-8,de,,Europe/Berlin" ;;
    esac
fi
# A USB disk, installed isolated: it must start on a computer that has never
# seen it, without the Windows disk beside it.
external=0
case "$scenario" in isolated|external-*) external=1 ;; esac

iso=${ISO:-out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso}
[ -f "$iso" ] || { echo "ISO not found: $iso (run build/build.sh first)" >&2; exit 2; }
tools_image="localhost/${DISTRO_ID}-isotools:${IMAGE_TAG:-latest}"
work=out/install-$scenario

# sfdisk, mkfs.vfat and mtools come from the ISO tools image, not the host.
in_tools() {
    podman run --rm --network=none --security-opt label=disable \
        --volume "$PWD:/repo" --workdir /repo "$tools_image" "$@"
}
compare_mode=identical
[ "$scenario" != alongside ] || compare_mode=alongside
# Encrypted, the system takes two partitions: /boot and the encrypted one.
[ "$compare_mode" != alongside ] || [ -z "$passphrase" ] || compare_mode=alongside-encrypted
check_windows() { # <label>: snapshot now and compare with the first snapshot
    case "$scenario" in
        shrink-*)
            # The disk was changed on purpose: its system must be whole.
            in_tools python3 scripts/verify-shrink-disk.py "$work/windows.img" ;;
        *)
            in_tools python3 scripts/verify-windows-disk.py snapshot "$work/windows.img" "$work/windows-$1.json"
            in_tools python3 scripts/verify-windows-disk.py compare \
                "$work/windows-before.json" "$work/windows-$1.json" "$compare_mode" ;;
    esac
}
add_windows() {
    VM_ARGS+=(-drive "if=none,id=win,format=raw,file=$work/windows.img"
              -device nvme,drive=win,serial=WINDOWS)
}
add_target() {
    VM_ARGS+=(-drive "if=none,id=tgt,format=raw,file=$work/target.img")
    if [ "$external" = 1 ]; then
        # Once installed, the USB disk is picked in the firmware's boot menu.
        VM_ARGS+=(-device "usb-storage,bus=xhci.0,drive=tgt,serial=OBOROTARGET${target_boot:+,bootindex=1}")
    else
        VM_ARGS+=(-device virtio-blk-pci,drive=tgt,serial=OBOROTARGET)
    fi
}
# The USB disk of external-free and external-replace, 64 GiB: an exFAT
# partition "Data" with bytes in its free space too (so that a change anywhere
# in it shows), and for external-replace a partition "Blank" in front of it
# without any file system. mkfs.exfat comes from the host (exfatprogs): the
# tools image has none.
make_external_disk() { # <image> <free|replace>
    local image=$1 data=$work/data.img start sectors
    command -v mkfs.exfat >/dev/null || { echo "mkfs.exfat (exfatprogs) is needed on the host" >&2; exit 2; }
    truncate -s 64G "$image"
    {
        echo "label: gpt"
        [ "$2" != replace ] || echo 'size=30GiB, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, name="Blank"'
        if [ "$2" = replace ]; then
            echo 'type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, name="Data"'
        else
            echo 'size=24GiB, type=EBD0A0A2-B9E5-4433-87C0-68B6B72699C7, name="Data"'
        fi
    } > "$work/external.sfdisk"
    in_tools sh -c 'sfdisk --quiet "$1" < "$2"' sh "$image" "$work/external.sfdisk"
    read -r start sectors < <(in_tools sfdisk --json "$image" | python3 -I -c '
import json, sys
part = [p for p in json.load(sys.stdin)["partitiontable"]["partitions"] if p.get("name") == "Data"][0]
print(part["start"], part["size"])')
    truncate -s $((sectors * 512)) "$data"
    mkfs.exfat -q -L DATA "$data" >/dev/null
    head -c 4194304 /dev/urandom | dd of="$data" bs=1M iflag=fullblock seek=$((sectors * 512 / 2 / 1048576)) conv=notrunc status=none
    dd if="$data" of="$image" bs=1M seek=$((start * 512 / 1048576)) conv=notrunc,sparse status=none
    rm -f "$data"
}
# What must be left free on the target afterwards: what the user did not
# give the system. external-replace uses the blank partition as it is.
check_target() { # <label>
    local free=0
    case "$scenario" in
        alongside|shrink-*) return 0 ;;
        isolated|whole-disk)
            [ -n "$size" ] || return 0
            free=$(( (32 - size) * 1024**3 - 4 * 1024**2 )) ;;
        external-free) free=$(( (64 - 24 - size) * 1024**3 - 4 * 1024**2 )) ;;
    esac
    in_tools python3 scripts/verify-windows-disk.py snapshot "$work/target.img" "$work/target-$1.json"
    python3 -I scripts/verify-external-disk.py "$work/target-before.json" "$work/target-$1.json" "$free"
}

# The byte offset of the ESP on a disk image that holds EFI/oboro (for mtools'
# image@@offset).
esp_with_oboro() { # <image>
    local start
    for start in $(in_tools sfdisk --json "$1" | python3 -I -c '
import json, sys
for p in json.load(sys.stdin)["partitiontable"]["partitions"]:
    if p["type"].upper() == "C12A7328-F81F-11D2-BA4B-00A0C93EC93B":
        print(p["start"])'); do
        mdir -i "$1@@$((start * 512))" ::/EFI/oboro/grubx64.efi >/dev/null 2>&1 && { echo $((start * 512)); return 0; }
    done
    return 1
}
# A GRUB signed with the other key in shim's list: the builder's, which signs
# the ISO and was enrolled to start it. It starts one kernel image, found by
# its path, with nothing on any disk to read: what someone with such a key
# would put in place of the system's GRUB. Made with the GRUB of the ISO tools
# image and the modules and SBAT data the system's GRUB has (no command that
# starts a bare kernel, which the self-test would rightly report).
other_key_grub() { # <kernel image's path on its partition> <output>
    local sb=${SECUREBOOT_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/${DISTRO_ID}-secureboot}
    printf '%s\n' "search --no-floppy --file --set=root $1" "chainloader $1" "boot" > "$work/other-key-grub.cfg"
    podman run --rm --network=none --security-opt label=disable \
        --volume "$PWD:/repo" --volume "$sb:/sb:ro" --workdir /repo "$tools_image" sh -c '
            share=build/rootfs-overlay/usr/share/oboro-secureboot
            sed "s/@GRUB_VERSION@/$(grub-mkimage --version | awk "{print \$NF}")/g" "$share/sbat.csv.in" > "$1.sbat"
            grub-mkimage -O x86_64-efi -o "$1.unsigned" -p /boot/grub -c "$2" --sbat "$1.sbat" \
                $(grep -v -E "^[[:space:]]*(#|$)" "$share/grub-modules" | tr -s "[:space:]" "\n" |
                  grep -v -x -E "linux|linux16|linuxefi|multiboot|multiboot2|xnu|bsd|plan9|appleloader")
            sbsign --key /sb/db.key --cert /sb/db.crt --output "$1" "$1.unsigned" >/dev/null
            rm -f "$1.unsigned" "$1.sbat"' sh "$2" "$work/other-key-grub.cfg"
    [ -s "$2" ] || { echo "    no GRUB signed with the other key could be made" >&2; return 1; }
}

rm -rf "$work"
mkdir -p "$work"
trap vm_stop EXIT

case "$scenario" in
    shrink-*)
        echo ">>> [$scenario] creating a disk that its ${scenario#shrink-} system fills"
        in_tools python3 scripts/make-shrink-disk.py "$work/windows.img" "${scenario#shrink-}"
        installtest=shrink ;;
    *)
        echo ">>> [$scenario] creating the simulated Windows disk"
        in_tools python3 scripts/make-windows-disk.py "$work/windows.img" >/dev/null 2>&1
        in_tools python3 scripts/verify-windows-disk.py snapshot "$work/windows.img" "$work/windows-before.json"
        installtest=$scenario ;;
esac
case "$scenario" in
    alongside|shrink-*) ;;
    external-*)
        echo ">>> [$scenario] creating the USB disk with what must stay on it"
        make_external_disk "$work/target.img" "${scenario#external-}" ;;
    *) truncate -s 32G "$work/target.img" ;;
esac
case "$scenario" in
    alongside|shrink-*) ;;
    external-*) in_tools python3 scripts/verify-windows-disk.py snapshot "$work/target.img" "$work/target-before.json" ;;
    # An empty disk has no partition table to snapshot.
    *) echo "{\"size\": $(stat -c %s "$work/target.img"), \"partitions\": []}" > "$work/target-before.json" ;;
esac

# --- 1. install -------------------------------------------------------------
echo ">>> [$scenario] installing from $iso${extras:+ with $extras} as $system$([ "$firmware" != secure-boot ] || echo ", Secure Boot on")"
vm_args "$work" "$firmware"
VM_ARGS+=(-name "${DISTRO_ID}-install-$scenario"
          -drive "if=none,id=live,media=cdrom,readonly=on,file=$iso"
          -device ide-cd,drive=live,bootindex=1)
add_windows
case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
vm_credential distro.installtest "$installtest${extras:++$extras}"
vm_credential distro.installsystem "$system"
[ -z "$size" ] || vm_credential distro.installsize $((size * 1024**3))
[ -z "$passphrase" ] || vm_credential distro.installencrypt "$passphrase"
if [ -n "$tpm" ]; then
    vm_tpm "$work"
    vm_credential distro.installtpm 1
fi
if [ "$dev" = 1 ]; then
    vm_overlay "$work"
    echo "    development overlay applied: this run does not test the ISO as built"
fi
vm_start "$work"
if [ "$firmware" = secure-boot ]; then
    echo "    enrolling the ISO's key in MokManager"
    scripts/vm-mokmanager.py "$work" enroll-from-disk OBORO_BOOT ENROLL_THIS_KEY_IN_MOKMANAGER.cer ||
        { vm_screenshot "$work" mokmanager; echo "    MokManager failed (see $work)"; exit 1; }
fi
vm_wait "$work" 2700 DISTRO-INSTALLTEST
vm_report "$work" DISTRO-INSTALLTEST | sed 's/^/    /'
firmware_keys=$(grep -a 'DISTRO-INSTALLTEST: FIRMWARE-KEYS' "$work/serial.log" | tail -n1 |
    sed 's/.*FIRMWARE-KEYS //' | tr -d '\r')
secure_boot=$(grep -a 'DISTRO-INSTALLTEST: SECUREBOOT' "$work/serial.log" | tail -n1 |
    sed 's/.*SECUREBOOT //' | tr -d '\r')
vm_screenshot "$work" install
for _ in $(seq 1 45); do vm_running || break; sleep 2; done   # let it power off
vm_stop
cp "$work/serial.log" "$work/serial-install.log"
echo "    install: $VM_RESULT after ${VM_ELAPSED}s"
[ "$VM_RESULT" = pass ] || exit 1

# --- 2. the Windows disk after installing -----------------------------------
echo ">>> [$scenario] Windows disk after the installation"
check_windows after-install | sed 's/^/    /'
# What stays on the target, and the space left free there. Only right after
# the installation: the desktop of the installed system mounts the exFAT
# partition of a USB disk when the user logs in, as it should.
case "$scenario" in
    external-*) target_check=1 ;;
    isolated|whole-disk) target_check=${size:+1} ;;
    *) target_check="" ;;
esac
if [ -n "$target_check" ]; then
    echo ">>> [$scenario] the target disk after the installation"
    check_target after-install | sed 's/^/    /'
fi

# --- 3. boot what was installed ---------------------------------------------
echo ">>> [$scenario] booting the installed system"
# An isolated installation must boot on a machine that has never seen it:
# fresh firmware variables and no other disk, the key enrolled from the disk.
# An external disk that keeps what is on it starts on the computer that
# installed it, Windows disk beside it: the key waits there with the code.
[ "$scenario" != isolated ] || rm -f "$work/OVMF_VARS.fd"
target_boot=1
# With the TPM the computer has a mainboard number from here on: tpm-seal tells
# one computer from another by its TPM and by that number (see 3g).
first_computer=6f626f72-6f20-4000-8000-000000000001
other_computer=6f626f72-6f20-4000-8000-000000000002
[ -z "$tpm" ] || VM_UUID=$first_computer
vm_args "$work" "$firmware"
VM_ARGS+=(-name "${DISTRO_ID}-installed-$scenario")
[ "$scenario" = isolated ] || add_windows
case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
vm_credential distro.selftest tester
[ -z "$tpm" ] || vm_credential distro.greeter 1      # no automatic login with the TPM
vm_credential distro.expect "$system"
if [ -n "$passphrase" ]; then
    vm_credential cryptsetup.passphrase "$passphrase"
    keymap=$(grep -a 'system configured:' "$work/serial-install.log" | tail -n1 |
        sed -n "s/.*'console_keymap': '\([^']*\)'.*/\1/p")
    vm_credential distro.encrypted "${keymap:-us}"
fi
if [ "$dev" = 1 ]; then vm_overlay "$work"; fi
[ "$firmware" != secure-boot ] || vm_credential distro.secureboot "${firmware_keys:-on}"
if [ -n "$tpm" ]; then
    vm_tpm "$work"
    vm_credential distro.tpm bound
fi
vm_start "$work"
if [ "$firmware" = secure-boot ]; then
    if [ "$scenario" = isolated ]; then
        echo "    a computer that has never seen the disk: its key is enrolled from the disk"
        scripts/vm-mokmanager.py "$work" enroll-from-disk OBORO_EXT ENROLL_THIS_KEY_IN_MOKMANAGER.cer
    else
        code=$(python3 -c 'import json, sys; print((json.loads(sys.argv[1] or "{}") or {}).get("code", ""))' "$secure_boot")
        [ -n "$code" ] || { echo "    the installer queued no key for enrolment: $secure_boot"; exit 1; }
        echo "    enrolling the installed system's key with the code the installer showed"
        scripts/vm-mokmanager.py "$work" enroll-mok "$code"
    fi || { vm_screenshot "$work" mokmanager; echo "    MokManager failed (see $work)"; exit 1; }
fi
vm_wait "$work" 600 DISTRO-SELFTEST
[ "$VM_RESULT" != pass ] || sleep 12
vm_screenshot "$work" installed
vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
vm_stop
cp "$work/serial.log" "$work/serial-installed.log"
echo "    installed system: $VM_RESULT after ${VM_ELAPSED}s"
[ "$VM_RESULT" = pass ] || exit 1

# --- 3b. start again without the password: the TPM must open the disk --------
if [ -n "$tpm" ]; then
    echo ">>> [$scenario] starting again without the password, to be opened by the TPM"
    vm_args "$work" "$firmware"
    VM_ARGS+=(-name "${DISTRO_ID}-installed-tpm-$scenario")
    [ "$scenario" = isolated ] || add_windows
    case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
    vm_credential distro.selftest tester
    vm_credential distro.greeter 1
    vm_credential distro.expect "$system"
    vm_credential distro.encrypted "${keymap:-us}"
    vm_credential distro.secureboot "${firmware_keys:-on}"
    vm_credential distro.tpm opened
    if [ "$dev" = 1 ]; then vm_overlay "$work"; fi
    vm_tpm "$work"
    vm_start "$work"
    vm_wait "$work" 600 DISTRO-SELFTEST
    [ "$VM_RESULT" != pass ] || sleep 12
    vm_screenshot "$work" installed-tpm
    vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
    vm_stop
    cp "$work/serial.log" "$work/serial-installed-tpm.log"
    echo "    opened by the TPM: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] ||
        { echo "    (a start that waits at the password prompt means the TPM did not give out the key)"; exit 1; }

    # --- 3c. what anyone with the switched-off computer could do ---------------
    # /boot is not encrypted: GRUB has to read it first. Every boot entry in
    # grub.cfg gets "init=/bin/sh oboro.attack=1"; with a bare kernel that is a
    # shell on the disk the TPM just opened. The kernel images carry their own
    # command line, so the start must be the ordinary one: opened by the TPM,
    # the desktop up, the self-test passing and finding nothing of it in
    # /proc/cmdline. Had it worked, there would be a shell and no self-test.
    echo ">>> [$scenario] adding init=/bin/sh to the boot menu on the unencrypted /boot, then starting"
    case "$scenario" in alongside|shrink-*) disk=windows.img ;; *) disk=target.img ;; esac
    in_tools python3 scripts/tamper-boot-menu.py "$work/$disk" | sed 's/^/    /'
    vm_args "$work" "$firmware"
    VM_ARGS+=(-name "${DISTRO_ID}-installed-attack-$scenario")
    [ "$scenario" = isolated ] || add_windows
    case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
    vm_credential distro.selftest tester
    vm_credential distro.greeter 1
    vm_credential distro.expect "$system"
    vm_credential distro.encrypted "${keymap:-us}"
    vm_credential distro.secureboot "${firmware_keys:-on}"
    vm_credential distro.tpm opened
    vm_credential distro.attack cmdline
    if [ "$dev" = 1 ]; then vm_overlay "$work"; fi
    vm_tpm "$work"
    vm_start "$work"
    vm_wait "$work" 600 DISTRO-SELFTEST
    [ "$VM_RESULT" != pass ] || sleep 12
    vm_screenshot "$work" installed-attack
    vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
    vm_stop
    cp "$work/serial.log" "$work/serial-installed-attack.log"
    echo "    edited boot menu: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] ||
        { echo "    (no self-test: the edited menu may have started a shell on the opened disk; see the screenshot)"; exit 1; }

    # --- 3c2. a link in place of the boot menu, for the updater to write through ---
    # Nothing is asked of the kernel this time: the system's updater, which
    # makes the boot menu anew as root after every update, is to do the work.
    # grub.cfg becomes a link to a script inside the system that grub-mkconfig
    # runs, and a pipe whose name is a shell command lies where the kernel
    # images are (see scripts/tamper-boot-menu.py). GRUB follows the link on
    # /boot to a copy of the menu, so the start is the ordinary one, opened by
    # the TPM. The self-test then does twice what an update does to /boot:
    # with 0.8.1 the second time ran that command as root, on the opened disk.
    echo ">>> [$scenario] a link in place of the boot menu and a pipe named like a command on /boot, then starting"
    in_tools python3 scripts/tamper-boot-menu.py "$work/$disk" --link | sed 's/^/    /'
    vm_args "$work" "$firmware"
    VM_ARGS+=(-name "${DISTRO_ID}-installed-menu-link-$scenario")
    [ "$scenario" = isolated ] || add_windows
    case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
    vm_credential distro.selftest tester
    vm_credential distro.greeter 1
    vm_credential distro.expect "$system"
    vm_credential distro.encrypted "${keymap:-us}"
    vm_credential distro.secureboot "${firmware_keys:-on}"
    vm_credential distro.tpm opened
    vm_credential distro.attack menu-link
    if [ "$dev" = 1 ]; then vm_overlay "$work"; fi
    vm_tpm "$work"
    vm_start "$work"
    vm_wait "$work" 600 DISTRO-SELFTEST
    [ "$VM_RESULT" != pass ] || sleep 12
    vm_screenshot "$work" installed-menu-link
    vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
    vm_stop
    cp "$work/serial.log" "$work/serial-installed-menu-link.log"
    echo "    link in place of the boot menu: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] ||
        { echo "    (the updater must not write the menu through a link on /boot, nor take a pipe's name for an image's)"; exit 1; }

    if [ "$scenario" != isolated ]; then
        # --- 3d. another key in shim's list lets a boot loader start -----------
        # The ISO's key went into shim's list so that the ISO could start. A
        # GRUB signed with it in place of the system's own starts the system's
        # image all the same; PCR 7 says another key let something start, and
        # the TPM refuses. The owner types the password; were the disk bound
        # to that state, whoever has that key would start a loader of theirs
        # with that PCR 7 next time and get the disk's key without one.
        echo ">>> [$scenario] a GRUB signed with the other key in shim's list in place of the system's own, then starting with the password"
        esp=$(esp_with_oboro "$work/$disk") || { echo "    no ESP with EFI/oboro on $disk"; exit 1; }
        uki=$(grep -a -o '/boot/oboro-uki/oboro-[^ ,]*\.efi' "$work/serial-installed.log" | head -n1)
        [ -n "$uki" ] || { echo "    the self-test named no kernel image"; exit 1; }
        other_key_grub "${uki#/boot}" "$work/other-key-grubx64.efi" || exit 1
        mcopy -n -i "$work/$disk@@$esp" ::/EFI/oboro/grubx64.efi "$work/own-grubx64.efi"
        mcopy -o -i "$work/$disk@@$esp" "$work/other-key-grubx64.efi" ::/EFI/oboro/grubx64.efi
        vm_args "$work" "$firmware"
        VM_ARGS+=(-name "${DISTRO_ID}-installed-other-key-$scenario")
        add_windows
        case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
        vm_credential distro.selftest tester
        vm_credential distro.greeter 1
        vm_credential distro.expect "$system"
        vm_credential cryptsetup.passphrase "$passphrase"
        vm_credential distro.encrypted "${keymap:-us}"
        vm_credential distro.secureboot "${firmware_keys:-on}"
        vm_credential distro.tpm refused
        if [ "$dev" = 1 ]; then vm_overlay "$work"; fi
        vm_tpm "$work"
        vm_start "$work"
        vm_wait "$work" 600 DISTRO-SELFTEST
        [ "$VM_RESULT" != pass ] || sleep 12
        vm_screenshot "$work" installed-other-key
        vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
        vm_stop
        cp "$work/serial.log" "$work/serial-installed-other-key.log"
        echo "    GRUB with the other key: $VM_RESULT after ${VM_ELAPSED}s"
        [ "$VM_RESULT" = pass ] || exit 1

        # --- 3e. the system's own GRUB back; a swap partition in the free space ---
        echo ">>> [$scenario] the system's own GRUB back$([ -z "$size" ] || echo ", a swap partition in the free space"), starting without the password"
        mcopy -o -i "$work/$disk@@$esp" "$work/own-grubx64.efi" ::/EFI/oboro/grubx64.efi
        if [ -n "$size" ]; then
            # Not in fstab: the gpt-auto generator would take it by its type.
            echo 'size=64MiB, type=0657FD6D-A4AB-43C4-84E5-0933C84B4F4F' > "$work/swap.sfdisk"
            in_tools sh -c 'sfdisk --quiet --append "$1" < "$2"' sh "$work/$disk" "$work/swap.sfdisk"
            swap_start=$(in_tools sfdisk --json "$work/$disk" | python3 -I -c '
import json, sys
parts = json.load(sys.stdin)["partitiontable"]["partitions"]
print([p for p in parts if p["type"].upper() == "0657FD6D-A4AB-43C4-84E5-0933C84B4F4F"][-1]["start"])')
            truncate -s 64M "$work/swap.img"
            in_tools mkswap -q "$work/swap.img" >/dev/null
            dd if="$work/swap.img" of="$work/$disk" bs=512 seek="$swap_start" conv=notrunc status=none
            rm -f "$work/swap.img"
        fi
        vm_args "$work" "$firmware"
        VM_ARGS+=(-name "${DISTRO_ID}-installed-own-key-$scenario")
        add_windows
        case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
        vm_credential distro.selftest tester
        vm_credential distro.greeter 1
        vm_credential distro.expect "$system"
        vm_credential distro.encrypted "${keymap:-us}"
        vm_credential distro.secureboot "${firmware_keys:-on}"
        vm_credential distro.tpm opened
        if [ "$dev" = 1 ]; then vm_overlay "$work"; fi
        vm_tpm "$work"
        vm_start "$work"
        vm_wait "$work" 600 DISTRO-SELFTEST
        [ "$VM_RESULT" != pass ] || sleep 12
        vm_screenshot "$work" installed-own-key
        vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
        vm_stop
        cp "$work/serial.log" "$work/serial-installed-own-key.log"
        echo "    own GRUB back, opened by the TPM: $VM_RESULT after ${VM_ELAPSED}s"
        [ "$VM_RESULT" = pass ] ||
            { echo "    (a start that waits at the password prompt means the binding was changed in 3d)"; exit 1; }

        # --- 3f. a credential on the ESP, for a copy of the kernel image there ---
        # systemd-stub hands an image every credential in /loader/credentials of
        # the partition it was started from, so someone with the computer can
        # copy the signed image to the ESP and leave one beside it. The test
        # harness's units must not take it: distro.pkgtest would install
        # packages as root. The credential changes PCR 12, so the password is
        # given, and tpm-seal refuses to bind that start.
        echo ">>> [$scenario] a credential for the package test on the ESP, with a copy of the kernel image there"
        read -r boot_start boot_size < <(in_tools sfdisk --json "$work/$disk" | python3 -I -c '
import json, sys
with open(sys.argv[1], "rb") as image:
    for p in json.load(sys.stdin)["partitiontable"]["partitions"]:
        image.seek(p["start"] * 512 + 1080)
        if image.read(2) == b"\x53\xef":                     # ext2/3/4: /boot
            print(p["start"], p["size"])
            break' "$work/$disk")
        dd if="$work/$disk" of="$work/boot-part.img" bs=512 skip="$boot_start" count="$boot_size" conv=sparse status=none
        in_tools debugfs -R "dump -p ${uki#/boot} $work/esp-uki.efi" "$work/boot-part.img" >/dev/null 2>&1
        rm -f "$work/boot-part.img"
        [ -s "$work/esp-uki.efi" ] || { echo "    the kernel image could not be read from /boot"; exit 1; }
        printf run > "$work/distro.pkgtest.cred"
        # The copy is started by a GRUB signed with the other key (3d): the
        # system's own GRUB has no way to start an image of the ESP.
        other_key_grub /EFI/oboro/copy.efi "$work/other-key-copy-grubx64.efi" || exit 1
        mcopy -o -i "$work/$disk@@$esp" "$work/esp-uki.efi" ::/EFI/oboro/copy.efi
        mmd -i "$work/$disk@@$esp" ::/loader 2>/dev/null || true
        mmd -i "$work/$disk@@$esp" ::/loader/credentials 2>/dev/null || true
        mcopy -o -i "$work/$disk@@$esp" "$work/distro.pkgtest.cred" ::/loader/credentials/distro.pkgtest.cred
        mcopy -o -i "$work/$disk@@$esp" "$work/other-key-copy-grubx64.efi" ::/EFI/oboro/grubx64.efi
        vm_args "$work" "$firmware"
        VM_ARGS+=(-name "${DISTRO_ID}-installed-esp-credential-$scenario")
        add_windows
        case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
        vm_credential distro.selftest tester
        vm_credential distro.greeter 1
        vm_credential distro.expect "$system"
        vm_credential cryptsetup.passphrase "$passphrase"
        vm_credential distro.encrypted "${keymap:-us}"
        vm_credential distro.secureboot "${firmware_keys:-on}"
        vm_credential distro.tpm "refused:measured more than the signed kernel image"
        vm_credential distro.attack esp-credential
        if [ "$dev" = 1 ]; then vm_overlay "$work"; fi
        vm_tpm "$work"
        vm_start "$work"
        vm_wait "$work" 600 DISTRO-SELFTEST
        [ "$VM_RESULT" != pass ] || sleep 12
        vm_screenshot "$work" installed-esp-credential
        vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
        vm_stop
        cp "$work/serial.log" "$work/serial-installed-esp-credential.log"
        if grep -a -q 'DISTRO-PKGTEST: START' "$work/serial.log"; then
            echo "    the package test started for the ESP's credential"
            VM_RESULT=fail
        fi
        echo "    credential on the ESP: $VM_RESULT after ${VM_ELAPSED}s"
        [ "$VM_RESULT" = pass ] || exit 1
        mcopy -o -i "$work/$disk@@$esp" "$work/own-grubx64.efi" ::/EFI/oboro/grubx64.efi
        mdeltree -i "$work/$disk@@$esp" ::/loader/credentials
        mdel -i "$work/$disk@@$esp" ::/EFI/oboro/copy.efi
    fi

    # --- 3g to 3j. the firmware's list of revoked boot loaders, here and elsewhere ---
    # dbx only ever grows. The disk is bound to this computer with the list as
    # it is; a copy of the firmware's variables in which the list has lost
    # most of its entries stands for two things:
    #   - this computer, after someone put an old list back so that a revoked
    #     boot loader starts again. They may clear the TPM as well: the
    #     mainboard is still the one of the last binding. The password is
    #     given, and tpm-seal must refuse to bind the disk to that state.
    #   - another computer, whose firmware never got the newer revocations
    #     (an external disk carried from one laptop to another). Its list has
    #     lost nothing: the password is given once, the disk is bound there,
    #     the next start needs no password. Back on the first computer the
    #     same again. (That the disk was bound to the other TPM is what the
    #     start without a password shows; what tpm-seal says about it is
    #     tested in installer/tests/test_tpm_seal.py.)
    start_installed() { # <name> <distro.tpm> <directory of the TPM> <distro.secureboot> [password]
        vm_args "$work" "$firmware"
        VM_ARGS+=(-name "${DISTRO_ID}-installed-$1-$scenario")
        [ "$scenario" = isolated ] || add_windows
        case "$scenario" in alongside|shrink-*) ;; *) add_target ;; esac
        vm_credential distro.selftest tester
        vm_credential distro.greeter 1
        vm_credential distro.expect "$system"
        [ -z "${5:-}" ] || vm_credential cryptsetup.passphrase "$5"
        vm_credential distro.encrypted "${keymap:-us}"
        vm_credential distro.secureboot "$4"
        vm_credential distro.tpm "$2"
        if [ "$dev" = 1 ]; then vm_overlay "$work"; fi
        vm_tpm "$3"
        vm_start "$work"
        vm_wait "$work" 600 DISTRO-SELFTEST
        [ "$VM_RESULT" != pass ] || sleep 12
        vm_screenshot "$work" "installed-$1"
        vm_report "$work" DISTRO-SELFTEST | sed 's/^/    /'
        vm_stop
        cp "$work/serial.log" "$work/serial-installed-$1.log"
    }
    echo ">>> [$scenario] the list of revoked boot loaders has lost entries, the TPM is cleared: starting with the password"
    scripts/vm-dbx.py "$work/OVMF_VARS.fd" "$work/OVMF_VARS.short-dbx.fd" "$VM_OVMF_FORMAT" 40 | sed 's/^/    /'
    [ -s "$work/OVMF_VARS.short-dbx.fd" ] || { echo "    no variables with a shorter list"; exit 1; }
    mv "$work/OVMF_VARS.fd" "$work/OVMF_VARS.first.fd"
    cp "$work/OVMF_VARS.short-dbx.fd" "$work/OVMF_VARS.fd"
    rm -rf "$work/tpm-cleared" "$work/no-number" "$work/other-computer"
    start_installed dbx-lost "refused:(dbx) has lost" "$work/tpm-cleared" on "$passphrase"
    echo "    list with entries lost on this computer: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] ||
        { echo "    (tpm-seal must not bind the disk to a list that lost entries on the computer it was bound on)"; exit 1; }

    # A mainboard that names no number of its own (QEMU's is all zeros, as
    # some firmware's): another TPM there may be this computer's, cleared. Up
    # to 0.8.3 the TPM alone made it another computer, whose shorter list was
    # not compared, and the disk was bound to it.
    echo ">>> [$scenario] the same with a mainboard that has no number of its own: starting with the password"
    VM_UUID=""
    start_installed dbx-lost-no-number "refused:(dbx) has lost" "$work/no-number" on "$passphrase"
    echo "    list with entries lost, mainboard without a number: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] ||
        { echo "    (another TPM alone must not make another computer, whose list is not compared)"; exit 1; }

    echo ">>> [$scenario] the disk on another computer, whose list is the shorter one: starting with the password"
    VM_UUID=$other_computer
    start_installed other-computer bound "$work/other-computer" on "$passphrase"
    echo "    bound on the other computer: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] ||
        { echo "    (another computer's shorter list is not this one's with entries lost)"; exit 1; }

    echo ">>> [$scenario] starting again on the other computer without the password"
    start_installed other-computer-tpm opened "$work/other-computer" on
    echo "    opened by the other computer's TPM: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] ||
        { echo "    (a start that waits at the password prompt means the TPM did not give out the key)"; exit 1; }

    echo ">>> [$scenario] back on the first computer: starting with the password"
    VM_UUID=$first_computer
    mv -f "$work/OVMF_VARS.first.fd" "$work/OVMF_VARS.fd"
    start_installed first-computer-again bound "$work" "${firmware_keys:-on}" "$passphrase"
    echo "    bound on the first computer again: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] || exit 1

    echo ">>> [$scenario] starting again on the first computer without the password"
    start_installed first-computer-again-tpm opened "$work" "${firmware_keys:-on}"
    echo "    opened by the first computer's TPM again: $VM_RESULT after ${VM_ELAPSED}s"
    [ "$VM_RESULT" = pass ] ||
        { echo "    (a start that waits at the password prompt means the TPM did not give out the key)"; exit 1; }
fi

# --- 4. the Windows disk after running next to it ---------------------------
if [ "$scenario" != isolated ]; then
    echo ">>> [$scenario] Windows disk after booting the installed system next to it"
    check_windows after-boot | sed 's/^/    /'
fi

echo ">>> [$scenario] passed (evidence in $work)"
