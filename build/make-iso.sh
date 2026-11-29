#!/bin/bash
# Assembles the ISO. Runs inside the isotools container, started by build.sh:
#   /rootfs       the rootfs image, mounted with a throwaway writable layer
#   /extras       the extras image (optional software as binary packages)
#   /out          output directory on the host
#   /distro.conf  the distro identity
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
# Installer branding: Calamares' stock theme with our name in it.
brand="$root/etc/calamares/branding/oboro"
rm -rf "$brand"
mkdir -p "$(dirname "$brand")"
cp -r "$root/usr/share/calamares/branding/default" "$brand"
sed -i -E \
    -e "s|^componentName:.*|componentName:  oboro|" \
    -e "s|^(\\s+productName:).*|\\1         \"$DISTRO_NAME\"|" \
    -e "s|^(\\s+shortProductName:).*|\\1    \"$DISTRO_NAME\"|" \
    -e "s|^(\\s+version:).*|\\1             \"$DISTRO_VERSION\"|" \
    -e "s|^(\\s+shortVersion:).*|\\1        \"$DISTRO_VERSION\"|" \
    -e "s|^(\\s+versionedName:).*|\\1       \"$DISTRO_NAME $DISTRO_VERSION\"|" \
    -e "s|^(\\s+shortVersionedName:).*|\\1  \"$DISTRO_NAME $DISTRO_VERSION\"|" \
    -e "s|^(\\s+bootloaderEntryName:).*|\\1 \"$DISTRO_ID\"|" \
    "$brand/branding.desc"
# No offer to upload the installation log to a public paste service.
awk '/^uploadServer/ {skip = 1; next} skip && /^[ \t]/ {next} {skip = 0; print}' \
    "$brand/branding.desc" > "$brand/branding.desc.new"
mv "$brand/branding.desc.new" "$brand/branding.desc"
# A plain progress page instead of the stock theme's placeholder text.
cat > "$brand/show.qml" <<QML
import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation
    Slide {
        anchors.fill: parent
        Text {
            anchors.centerIn: parent
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: 22
            text: "Installing $DISTRO_NAME $DISTRO_VERSION\n\nYour other disks are write-protected until this is finished."
        }
    }
    function onActivate() {}
    function onLeave() {}
}
QML
grep -q '^componentName:  oboro' "$brand/branding.desc" && ! grep -q uploadServer "$brand/branding.desc" ||
    { echo "installer branding was not written" >&2; exit 1; }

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
live_args="root=live:CDLABEL=$ISO_LABEL rd.live.image rd.live.overlay.overlayfs=1"
cat > "$iso/boot/grub/grub.cfg" <<EOF
set default=0
set timeout=5
insmod all_video

menuentry "$DISTRO_NAME $DISTRO_VERSION (Live)" {
    linux /boot/vmlinuz $live_args quiet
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

# Hybrid image: boots from DVD and USB stick, on UEFI and legacy BIOS.
# ISO level 3 allows the squashfs to grow beyond 4 GiB.
grub-mkrescue -o "$iso_file" "$iso" -volid "$ISO_LABEL" -iso-level 3

rm -rf "$work"
(cd /out && sha256sum "$(basename "$iso_file")" > "$(basename "$iso_file").sha256")
ls -l "$iso_file"
