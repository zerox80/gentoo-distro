#!/bin/bash
# Runs once inside the rootfs image, after all packages are installed.
# Files that depend on the distro name are written later by make-iso.sh.
set -euo pipefail

# --- locale and time -------------------------------------------------------
# English is the default. The installer generates the locale the user picks.
printf '%s\n' 'en_US.UTF-8 UTF-8' > /etc/locale.gen
locale-gen --quiet
echo 'LANG=en_US.UTF-8' > /etc/locale.conf
ln -sf ../usr/share/zoneinfo/UTC /etc/localtime

# --- services --------------------------------------------------------------
systemctl enable gdm.service NetworkManager.service bluetooth.service \
    systemd-timesyncd.service distro-live-setup.service distro-selftest.service
systemctl set-default graphical.target

# --- desktop defaults --------------------------------------------------------
# Enabled for every user by default; anyone can still turn it off in Extensions.
eselect gnome-shell-extensions enable gdx-dock@zerox80.github.io
# Picks up the overrides under /usr/share/glib-2.0/schemas (pinned apps).
glib-compile-schemas /usr/share/glib-2.0/schemas

# --- live initramfs --------------------------------------------------------
# A second initramfs that can find and mount the squashfs on the ISO. The
# regular one, built by the kernel package, stays for the installed system.
kver=$(basename "$(find /lib/modules -mindepth 1 -maxdepth 1 -type d | sort -V | tail -n1)")
[ -n "$kver" ] || { echo "no kernel modules found under /lib/modules" >&2; exit 1; }
dracut --force --no-hostonly --add "dmsquash-live" --kver "$kver" /boot/initramfs-live.img

echo "configured rootfs for kernel $kver"
