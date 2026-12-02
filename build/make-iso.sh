#!/bin/bash
# Assembles the ISO. Runs inside the isotools container, started by build.sh:
#   /rootfs       the rootfs image, mounted with a throwaway writable layer
#   /extras       the extras image (optional software as binary packages)
#   /out          output directory on the host
#   /distro.conf  the distro identity
#   /secureboot   the key the ISO's boot chain is signed with (db.key, db.crt)
set -euo pipefail

. /distro.conf

root=/rootfs
work=/out/work
iso=$work/iso
iso_file="/out/${DISTRO_ID}-${DISTRO_VERSION}-amd64.iso"
# Level 6 is several times faster than 15 and makes the image a few percent
# larger. Set SQUASHFS_LEVEL=15 for a release.
squashfs_level=${SQUASHFS_LEVEL:-6}

rm -rf "$work"
mkdir -p "$iso/LiveOS" "$iso/boot/grub"

# --- last touches that need the distro name or cannot be done in a build ----
# (a container build bind-mounts /etc/hostname and /etc/resolv.conf)
echo "$DISTRO_ID" > "$root/etc/hostname"
# Name lookups go through systemd-resolved. Without this link nothing on the
# system can resolve a host name.
ln -sfn ../run/systemd/resolve/stub-resolv.conf "$root/etc/resolv.conf"
rm -f "$root/etc/os-release"
cat > "$root/etc/os-release" <<EOF
NAME="$DISTRO_NAME"
ID=$DISTRO_ID
ID_LIKE=gentoo
VERSION_ID=$DISTRO_VERSION
PRETTY_NAME="$DISTRO_NAME $DISTRO_VERSION"
EOF
# Empty machine-id: every boot of the live medium and every installed system
# gets its own.
: > "$root/etc/machine-id"
rm -rf "$root"/var/tmp/portage "$root"/var/log/emerge* "$root"/var/log/portage \
       "$root"/root/.cache "$root"/tmp/* "$root"/run/*

# --- kernel and live initramfs ---------------------------------------------
# Gentoo's installkernel names the image kernel-<version>; others use vmlinuz-.
kernel=$(find "$root/boot" -maxdepth 1 \( -name 'kernel-*' -o -name 'vmlinuz-*' \) \
    ! -name '*.old' | sort -V | tail -n1)
[ -n "$kernel" ] || { echo "no kernel in $root/boot" >&2; exit 1; }
[ -f "$root/boot/initramfs-live.img" ] || { echo "live initramfs is missing" >&2; exit 1; }
cp "$kernel" "$iso/boot/vmlinuz"
cp "$root/boot/initramfs-live.img" "$iso/boot/initramfs.img"

# --- root file system ------------------------------------------------------
mksquashfs "$root" "$iso/LiveOS/squashfs.img" \
    -noappend -no-progress -comp zstd -Xcompression-level "$squashfs_level" -b 1M \
    -e boot/initramfs-live.img

# --- optional software -----------------------------------------------------
# Beside the live system, not inside it: the installer adds these packages to
# an installation on request, and nobody who does not ask carries them.
if [ -d /extras/var/cache/oboro-extras ]; then
    cp -r /extras/var/cache/oboro-extras "$iso/oboro-extras"
    [ -f "$iso/oboro-extras/extras.json" ] || { echo "extras without a manifest" >&2; exit 1; }
fi

# --- boot menu -------------------------------------------------------------
live_args="root=live:CDLABEL=$ISO_LABEL rd.live.image rd.overlay=1"
# The menu is on the picture the start screen shows later, as on an installed
# system (the theme the image carries under /boot/grub/themes). When the live
# system is chosen the menu goes and the picture stays ("clear"), the kernel
# keeps the screen as GRUB set it up (gfxpayload) and leaves the picture on
# it, and the start screen takes over once a graphics driver is loaded. The
# other two entries are for when that goes wrong: they show what the kernel
# says. A GRUB that cannot load the font keeps its text menu.
theme=$root/boot/grub/themes/oboro
[ -f "$theme/theme.txt" ] && [ -f "$theme/background.png" ] && [ -f "$theme/starting.png" ] &&
    [ -f "$theme/unicode.pf2" ] ||
    { echo "the boot menu's theme is not in the rootfs ($theme)" >&2; exit 1; }
start_screen="splash loglevel=3 video=efifb:nobgrt"
menu_screen() { # <the theme's directory as GRUB names it>: the lines that put the menu on the picture
    cat <<SCREEN
if loadfont $1/unicode.pf2; then
    loadfont $1/dejavu_16.pf2
    insmod gfxterm
    insmod gfxterm_background
    insmod gfxmenu
    insmod png
    set gfxmode=auto
    terminal_output gfxterm
    background_image -m stretch $1/starting.png
    clear
    set theme=$1/theme.txt
    export theme
fi
SCREEN
}
mkdir -p "$iso/boot/grub/themes"
cp -r "$theme" "$iso/boot/grub/themes/oboro"
cat > "$iso/boot/grub/grub.cfg" <<EOF
set default=0
set timeout=5
insmod all_video
$(menu_screen /boot/grub/themes/oboro)

menuentry "$DISTRO_NAME $DISTRO_VERSION (Live)" {
    clear
    set gfxpayload=keep
    linux /boot/vmlinuz $live_args quiet $start_screen
    initrd /boot/initramfs.img
}
menuentry "$DISTRO_NAME $DISTRO_VERSION (Live, safe graphics)" {
    linux /boot/vmlinuz $live_args nomodeset
    initrd /boot/initramfs.img
}
menuentry "$DISTRO_NAME $DISTRO_VERSION (Live, boot messages on serial console)" {
    linux /boot/vmlinuz $live_args console=tty0 console=ttyS0,115200
    initrd /boot/initramfs.img
}
EOF

# --- Secure Boot -------------------------------------------------------------
# Secure Boot stays on: switching it off makes a BitLocker Windows on the same
# computer ask for its recovery key. The firmware starts shim, which Microsoft
# signed; shim starts a GRUB signed with the key in /secureboot (see
# build.sh), and GRUB has shim check the kernel, signed with the same key.
# A computer meets that key once: shim says "Verification failed", MokManager
# opens, and "Enroll key from disk" finds the key at the top of the boot image
# as ENROLL_THIS_KEY_IN_MOKMANAGER.cer. With Secure Boot off, shim starts
# GRUB without asking.
sb=/secureboot
[ -f "$sb/db.key" ] && [ -f "$sb/db.crt" ] ||
    { echo "no Secure Boot key in $sb (build.sh makes one)" >&2; exit 1; }
share=$root/usr/share/oboro-secureboot
shim=$root/usr/share/shim
enrol=ENROLL_THIS_KEY_IN_MOKMANAGER.cer
[ -f "$shim/BOOTX64.EFI" ] && [ -f "$shim/mmx64.efi" ] || { echo "shim is not in the rootfs" >&2; exit 1; }

sign() { # <in> <out>
    sbsign --key "$sb/db.key" --cert "$sb/db.crt" --output "$2" "$1" >/dev/null
    sbverify --cert "$sb/db.crt" "$2" >/dev/null 2>&1 || { echo "$2 does not verify" >&2; exit 1; }
}
sign "$iso/boot/vmlinuz" "$work/vmlinuz.signed"
mv "$work/vmlinuz.signed" "$iso/boot/vmlinuz"

# The signed GRUB loads no module from disk, so it carries every one it
# needs. Its SBAT data says which generation of GRUB's security fixes it has.
#
# Its menu is inside it as well (a memdisk, signed with it), with the SHA-256
# of the kernel and the initramfs: it starts them only from a medium that
# carries exactly these. It takes the medium from the disk it was started
# from when a file of this build is there ($cmdpath is (cd0)/EFI/BOOT from a
# DVD, (hd0,gpt2)/EFI/BOOT or the like from a USB stick; some firmware names
# a device of its own for the boot image), else from the first disk with that
# file. Up to 0.5 the menu itself was read from that first disk: the file's
# name is in every copy of the ISO, so a disk of the computer could carry it,
# with a menu that started the signed kernel with someone else's initramfs.
id_file=boot/grub/${DISTRO_ID}-$(date -u +%Y%m%d%H%M%S)-$(od -An -N4 -tx4 /dev/urandom | tr -d ' ').id
: > "$iso/$id_file"
mkdir -p "$work/memdisk/boot/grub/themes"
(cd "$iso" && sha256sum boot/vmlinuz boot/initramfs.img) > "$work/memdisk/boot/grub/files.sha256"
# The theme is inside the signed GRUB as well: the picture it reads is the
# one it was built with. It is on the screen before the kernel and the
# initramfs are read through for their checksums, which takes a while from a
# USB stick and used to be a black screen.
cp -r "$theme" "$work/memdisk/boot/grub/themes/oboro"
cat > "$work/memdisk/boot/grub/grub.cfg" <<EOF
set default=0
set timeout=5
insmod all_video
$(menu_screen "(memdisk)/boot/grub/themes/oboro")

regexp --set 1:bootdisk '^\\(([^,)]+)' "\$cmdpath"
set root=
if [ -n "\$bootdisk" ]; then
    for dev in \$bootdisk \$bootdisk,gpt1 \$bootdisk,msdos1 \$bootdisk,gpt2 \$bootdisk,msdos2 \$bootdisk,gpt3 \$bootdisk,msdos3; do
        if [ -z "\$root" ]; then
            if [ -f "(\$dev)/$id_file" ]; then set root=\$dev; fi
        fi
    done
fi
if [ -z "\$root" ]; then
    search --no-floppy --set=root --file /$id_file
fi
set verified=
if [ -n "\$root" ]; then
    if hashsum --hash sha256 --check (memdisk)/boot/grub/files.sha256 --prefix "(\$root)"; then
        set verified=yes
    fi
fi

if [ "\$verified" = yes ]; then
    menuentry "$DISTRO_NAME $DISTRO_VERSION (Live)" {
        clear
        set gfxpayload=keep
        linux /boot/vmlinuz $live_args quiet $start_screen
        initrd /boot/initramfs.img
    }
    menuentry "$DISTRO_NAME $DISTRO_VERSION (Live, safe graphics)" {
        linux /boot/vmlinuz $live_args nomodeset
        initrd /boot/initramfs.img
    }
    menuentry "$DISTRO_NAME $DISTRO_VERSION (Live, boot messages on serial console)" {
        linux /boot/vmlinuz $live_args console=tty0 console=ttyS0,115200
        initrd /boot/initramfs.img
    }
else
    # In text, on the firmware's own console (and its serial port), not on the picture.
    terminal_output console
    echo "The kernel and initramfs on (\$root) are not the ones this GRUB was built with, or there is no $DISTRO_NAME medium."
    menuentry "Not the $DISTRO_NAME medium this GRUB belongs to: switch off" {
        halt
    }
fi
EOF
tar -C "$work/memdisk" -cf "$work/memdisk.tar" boot
sed "s/@GRUB_VERSION@/$(grub-mkimage --version | awk '{print $NF}')/g" "$share/sbat.csv.in" > "$work/sbat.csv"
# shellcheck disable=SC2046 # one module per word
grub-mkimage -O x86_64-efi -o "$work/grubx64.efi" -p "(memdisk)/boot/grub" -m "$work/memdisk.tar" \
    --sbat "$work/sbat.csv" $(grep -v -E '^[[:space:]]*(#|$)' "$share/grub-modules") \
    memdisk tar hashsum gcry_sha256
sign "$work/grubx64.efi" "$work/grubx64.signed.efi"
openssl x509 -in "$sb/db.crt" -outform DER -out "$work/$enrol"
cp "$work/$enrol" "$iso/$enrol"

# The EFI boot image, FAT, which the firmware reads from a DVD (El Torito)
# and from a USB stick (a partition of its own). There is no fallback loader
# in it: that would write boot entries into the firmware.
mkfs.vfat -C -n OBORO_BOOT "$work/efiboot.img" 16384 >/dev/null
mmd -i "$work/efiboot.img" ::/EFI ::/EFI/BOOT
mcopy -i "$work/efiboot.img" "$shim/BOOTX64.EFI" ::/EFI/BOOT/BOOTX64.EFI
mcopy -i "$work/efiboot.img" "$shim/mmx64.efi" ::/EFI/BOOT/mmx64.efi
mcopy -i "$work/efiboot.img" "$work/grubx64.signed.efi" ::/EFI/BOOT/grubx64.efi
mcopy -i "$work/efiboot.img" "$work/$enrol" "::/$enrol"

# grub-mkrescue builds the rest, as before: the BIOS boot code, the hybrid
# layout for DVD and USB stick. Its own EFI boot image starts an unsigned
# GRUB; xorriso is called through this wrapper, which swaps that image for
# ours just before the ISO is written.
# Every other call (grub-mkrescue first asks xorriso what it can do) passes
# through; the check after the build is what proves the swap.
cat > "$work/xorriso" <<'EOF'
#!/bin/bash
for arg in "$@"; do
    if [ -f "$arg/efi.img" ]; then
        cp "$EFIBOOT_IMG" "$arg/efi.img"
        rm -rf "$arg/efi"
    fi
done
exec xorriso "$@"
EOF
chmod +x "$work/xorriso"

# Hybrid image: boots from DVD and USB stick, on UEFI and legacy BIOS.
# ISO level 3 allows the squashfs to grow beyond 4 GiB.
EFIBOOT_IMG=$work/efiboot.img grub-mkrescue --xorriso="$work/xorriso" \
    -o "$iso_file" "$iso" -volid "$ISO_LABEL" -iso-level 3

# What the firmware will find: shim, MokManager, the signed GRUB and the key.
xorriso -osirrox on -indev "$iso_file" -extract /efi.img "$work/check.img" >/dev/null 2>&1
mcopy -n -i "$work/check.img" ::/EFI/BOOT/BOOTX64.EFI ::/EFI/BOOT/grubx64.efi "$work/" 2>/dev/null ||
    { echo "the ISO's EFI boot image has no shim and GRUB" >&2; exit 1; }
cmp -s "$work/BOOTX64.EFI" "$shim/BOOTX64.EFI" || { echo "the ISO does not start shim" >&2; exit 1; }
sbverify --cert "$sb/db.crt" "$work/grubx64.efi" >/dev/null 2>&1 ||
    { echo "the ISO's GRUB is not signed with the build's key" >&2; exit 1; }
mdir -i "$work/check.img" "::/$enrol" >/dev/null || { echo "the key to enrol is missing" >&2; exit 1; }

rm -rf "$work"
(cd /out && sha256sum "$(basename "$iso_file")" > "$(basename "$iso_file").sha256")
ls -l "$iso_file"
