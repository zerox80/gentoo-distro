#!/bin/bash
# Runs once inside the rootfs image, after all packages are installed.
# Files that depend on the distro name are written later by make-iso.sh.
set -euo pipefail

# --- locale and time -------------------------------------------------------
# English is the default. The installer generates the locale the user picks.
# Every UTF-8 locale glibc supports is listed as a comment in the two-column
# form ("de_DE.UTF-8 UTF-8"), and only en_US is switched on. Calamares'
# localecfg job can enable lines that exist here and nothing else, and so can
# systemd-localed when a language is added later: a file holding just en_US
# leaves the user's language ungenerated, and the installed system comes up in
# the C locale. glibc's own file cannot be used for this since 2.43: it lists
# bare names ("# de_DE   # German"), which neither of them can switch on.
{
    echo "# Locales this system can generate. Switched on by the installer, or by"
    echo "# systemd-localed when a language is added; run locale-gen afterwards."
    echo "en_US.UTF-8 UTF-8"
    awk '$2 == "UTF-8" && $1 != "en_US.UTF-8" { print "# " $0 }' /usr/share/i18n/SUPPORTED
} > /etc/locale.gen
grep -q '^en_US\.UTF-8 UTF-8$' /etc/locale.gen &&
    grep -q '^# de_DE\.UTF-8 UTF-8$' /etc/locale.gen ||
    { echo "/etc/locale.gen does not list the locales the installer can enable" >&2; exit 1; }
locale-gen --quiet
echo 'LANG=en_US.UTF-8' > /etc/locale.conf
# /etc/env.d/02locale is a link to that file. Login shells, and with them the
# desktop session, take LANG from /etc/profile.env, which env-update builds
# from /etc/env.d; without this the session keeps the stage's C.UTF-8.
env-update
grep -q "LANG='en_US.UTF-8'" /etc/profile.env ||
    { echo "/etc/profile.env does not carry the system language" >&2; exit 1; }
ln -sf ../usr/share/zoneinfo/UTC /etc/localtime

# --- services --------------------------------------------------------------
# systemd-resolved answers name lookups; /etc/resolv.conf points at it (see
# make-iso.sh) and NetworkManager hands it the name servers of each network.
systemctl enable gdm.service NetworkManager.service systemd-resolved.service bluetooth.service \
    systemd-timesyncd.service distro-live-setup.service distro-selftest.service \
    distro-installtest.service distro-test-overlay.service distro-updatetest.service distro-pkgtest.service \
    oboro-updater-check.timer oboro-updater-resume.service oboro-updater-boot.service
systemctl set-default graphical.target
# For every user: keeps the programs in compatibility environments up to date.
systemctl --global enable oboro-pkg-update.timer
# For every user: the sound server. PipeWire, its PulseAudio side and
# WirePlumber, which finds the sound cards, are services of the user's own
# session, and Gentoo installs them switched off. Without them the kernel has
# a sound card and the desktop shows none: no output device in the settings,
# no volume slider, silence in every application.
systemctl --global enable pipewire.socket pipewire-pulse.socket wireplumber.service
for unit in sockets.target.wants/pipewire.socket sockets.target.wants/pipewire-pulse.socket \
    pipewire.service.wants/wireplumber.service; do
    [ -e "/etc/systemd/user/$unit" ] ||
        { echo "the sound server is not enabled for every user: $unit is missing" >&2; exit 1; }
done

# --- administration ----------------------------------------------------------
# The installer grants the first user sudo rights through a file in here.
install -d -m 0750 /etc/sudoers.d

# --- desktop defaults --------------------------------------------------------
# Enabled for every user by default; anyone can still turn it off in Extensions.
eselect gnome-shell-extensions enable gdx-dock@zerox80.github.io
# Picks up the overrides under /usr/share/glib-2.0/schemas (pinned apps).
glib-compile-schemas /usr/share/glib-2.0/schemas

# --- installer ---------------------------------------------------------------
# Calamares reads its configuration from /etc/calamares.
# Calamares' unpackfs job insists on its own "mount" job running first. Our
# disk job does the mounting instead, so the job is used under another name
# with that one requirement removed; its code is untouched.
unpack=/usr/lib/oboro-installer/calamares/modules/oboro-unpackfs
rm -rf "$unpack"
cp -r /usr/lib64/calamares/modules/unpackfs "$unpack"
sed -i -E -e 's/^name:.*/name:       "oboro-unpackfs"/' -e '/^requiredModules:/d' "$unpack/module.desc"
grep -q '^name: *"oboro-unpackfs"' "$unpack/module.desc" && ! grep -q requiredModules "$unpack/module.desc" ||
    { echo "could not adapt the unpackfs module" >&2; exit 1; }

mkdir -p /etc/calamares
cp -r /usr/lib/oboro-installer/calamares/config/. /etc/calamares/
python3 -m compileall -q /usr/lib/oboro-installer
python3 -m compileall -q /usr/lib/oboro-updater
python3 -m compileall -q /usr/lib/oboro-pkg
python3 -m compileall -q /usr/lib/oboro-scroll

# --- live initramfs --------------------------------------------------------
# A second initramfs that can find and mount the squashfs on the ISO. The
# regular one, built by the kernel package, stays for the installed system.
kver=$(basename "$(find /lib/modules -mindepth 1 -maxdepth 1 -type d | sort -V | tail -n1)")
[ -n "$kver" ] || { echo "no kernel modules found under /lib/modules" >&2; exit 1; }
dracut --force --no-hostonly --add "dmsquash-live" --kver "$kver" /boot/initramfs-live.img

echo "configured rootfs for kernel $kver"
