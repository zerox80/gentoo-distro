#!/bin/bash
# Brings an installed Oboro OS 0.8.6 or 0.8.7 to what 0.8.8 does at its start:
# from the choice in the boot menu on, the screen shows what is being done
# (a line from GRUB, then systemd's lines for every service), and there is no
# start screen with a picture any more.
#
#   sudo bash upgrade-to-0.8.8.sh
#
# Updates of the packages do not bring this: the files it changes are the
# system's own, not a package's. Nothing here is downloaded; all it needs is
# in this file and on the system. What it does, in this order:
#
#   1. keeps a copy of every file it changes (/var/lib/oboro/upgrade-0.8.8)
#   2. the kernel's command line (/etc/kernel/cmdline and /etc/default/grub):
#      "splash" and "video=efifb:nobgrt" go, "loglevel=3 fbcon=nodefer
#      systemd.show_status=true" come
#   3. Plymouth, the start screen, is switched off (its units masked). The
#      package stays until the next update takes it away: it is taken out of
#      what the system asks Portage for.
#   4. the boot menu: its entries say what they load, GRUB's terminal is black
#      again (no picture behind it); the menu itself keeps its picture
#   5. the initramfs is made anew (it then says "Oboro OS" when it starts, not
#      "Gentoo Linux"), with the signed kernel images of an encrypted system,
#      and the boot menu is written again. This takes a minute or two.
#
# A disk that the TPM opens stays bound: the new kernel images are signed
# with this computer's key like those of any kernel update. Restore points
# made before keep their own images and start as they did.
#
#   bash upgrade-to-0.8.8.sh --show "<command line>"
#      prints what step 2 makes of a command line, and changes nothing.
set -euo pipefail

keep=/var/lib/oboro/upgrade-0.8.8
shown="loglevel=3 fbcon=nodefer systemd.show_status=true"

say() { echo ">>> $*"; }
die() { echo "upgrade-to-0.8.8: $*" >&2; exit 1; }

command_line() { # <command line>: the same with the start shown in place of the start screen
    local word out="" added=no
    for word in $1; do
        case "$word" in
            splash|video=efifb:nobgrt|loglevel=*|fbcon=nodefer|systemd.show_status=*) continue ;;
        esac
        out="$out $word"
        if [ "$word" = quiet ] && [ "$added" = no ]; then
            out="$out $shown"
            added=yes
        fi
    done
    [ "$added" = yes ] || out="$out $shown"
    echo "${out# }"
}

if [ "${1:-}" = --show ]; then
    command_line "${2:-}"
    exit 0
fi
[ $# -eq 0 ] || die "usage: upgrade-to-0.8.8.sh [--show <command line>]"

[ "$(id -u)" = 0 ] || die "this changes the system: run it with sudo"
! grep -qw 'rd.live.image' /proc/cmdline || die "this is the live system; it is for an installed one"
version=$(sed -n 's/^VERSION_ID=//p' /etc/os-release | tr -d '"')
[ "$(sed -n 's/^ID=//p' /etc/os-release | tr -d '"')" = oboro ] || die "this is not Oboro OS"
case "$version" in
    0.8.6|0.8.7) ;;
    0.8.8) say "this system is 0.8.8 already; what is not yet as 0.8.8 has it is done again" ;;
    *) die "this system is Oboro OS ${version:-of an unknown version}; this is for 0.8.6 and 0.8.7" ;;
esac
case "$(findmnt -n -o FSROOT / 2>/dev/null)" in
    /@snapshots/*) die "started from a restore point; start the system itself and run this there" ;;
esac
for tool in grub-mkconfig dracut python3 /usr/libexec/distro/secureboot; do
    command -v "$tool" >/dev/null || die "$tool is missing"
done
python3 -c 'import sys; sys.path.insert(0, "/usr/lib/oboro-updater"); from oboro_updater import snapshots; snapshots.make_boot_menu; snapshots.write_text_file' 2>/dev/null ||
    die "the updater's code that writes to /boot safely is missing (/usr/lib/oboro-updater)"

# --- 1. copies ------------------------------------------------------------------
install -d -m 0700 "$keep"
for file in /etc/kernel/cmdline /etc/default/grub /etc/grub.d/09_oboro_uki /etc/grub.d/05_oboro_screen \
            /etc/os-release /usr/share/grub/themes/oboro/theme.txt; do
    name=$(echo "${file#/}" | tr / _)
    if [ -f "$file" ] && [ ! -e "$keep/$name" ]; then cp -p "$file" "$keep/$name"; fi
done
say "copies of what is changed are in $keep"

# --- 2. the kernel's command line -----------------------------------------------
uki=no
grep -qx 'UKI=yes' /etc/oboro/secureboot/config 2>/dev/null && uki=yes
if [ -s /etc/kernel/cmdline ]; then
    old=$(tr -s '[:space:]' ' ' < /etc/kernel/cmdline | sed 's/^ //; s/ $//')
    new=$(command_line "$old")
    if [ "$old" != "$new" ]; then
        echo "$new" > /etc/kernel/cmdline.new
        mv -f /etc/kernel/cmdline.new /etc/kernel/cmdline
        say "kernel images' command line: $new"
    fi
fi
if grep -q '^GRUB_CMDLINE_LINUX_DEFAULT=' /etc/default/grub; then
    old=$(sed -n 's/^GRUB_CMDLINE_LINUX_DEFAULT="\(.*\)"$/\1/p' /etc/default/grub | tail -n 1)
    new=$(command_line "$old")
    if [ "$old" != "$new" ]; then
        # The last such line is the installer's; a "|" is in no kernel argument here.
        case "$new" in *'|'*|*'"'*|*'&'*|*'\'*) die "the command line in /etc/default/grub has a character this cannot write back" ;; esac
        sed -i "$(grep -n '^GRUB_CMDLINE_LINUX_DEFAULT=' /etc/default/grub | tail -n 1 | cut -d: -f1)s|.*|GRUB_CMDLINE_LINUX_DEFAULT=\"$new\"|" /etc/default/grub
        say "GRUB's command line: $new"
    fi
fi

# --- 3. no start screen -----------------------------------------------------------
units="plymouth-start.service plymouth-read-write.service plymouth-quit.service plymouth-quit-wait.service
       plymouth-poweroff.service plymouth-reboot.service plymouth-halt.service plymouth-kexec.service
       plymouth-switch-root.service plymouth-switch-root-initramfs.service
       systemd-ask-password-plymouth.path systemd-ask-password-plymouth.service"
# shellcheck disable=SC2086 # one unit per word
systemctl mask --quiet $units 2>/dev/null || true
rm -f /etc/portage/package.use/80-startscreen /etc/portage/sets/distro-startscreen
[ ! -f /var/lib/portage/world_sets ] || sed -i '/^@distro-startscreen$/d' /var/lib/portage/world_sets
say "the start screen (Plymouth) is switched off; the next update removes the package"

# --- 4. the boot menu ---------------------------------------------------------------
rm -f /etc/grub.d/05_oboro_screen
cat > /etc/grub.d/09_oboro_uki.new << 'OBORO_UKI_END'
#! /bin/sh
set -e
# Oboro OS: the boot entries of a system that starts from unified kernel
# images (UKIs: kernel, initramfs and command line in one signed file, made by
# /usr/libexec/distro/secureboot under /boot/oboro-uki), for an encrypted
# system: the tool was set up with --uki, and 10_linux is gone there. It goes
# by the tool's configuration, not by a variable in /etc/default/grub:
# grub-mkconfig hands the scripts only the GRUB_* variables it knows, and a
# system with no other entries must never get an empty menu.
#
# GRUB starts a UKI with "chainloader": shim checks its signature, and
# systemd-stub inside it ignores a command line given from outside while
# Secure Boot is on. The newest kernel comes first and is the default.
#
# First the menu goes and a line says what is being done: reading and
# checking the image takes seconds, in which the menu used to stand there as
# if nothing had happened. The system's own lines follow it.
grep -qx 'UKI=yes' /etc/oboro/secureboot/config 2>/dev/null || exit 0

prefix="/usr"
exec_prefix="/usr"
datarootdir="/usr/share"
. "$pkgdatadir/grub-mkconfig_lib"

dir=/boot/oboro-uki
# /boot is not encrypted: whoever has the switched-off computer can leave a
# file of any kind and any name there, and what is printed here becomes GRUB's
# menu, written by root. Only regular files are listed, no links, and only
# with the names the tool gives its images: letters, digits and "._+-", so
# nothing in a name is more than a name to GRUB or to a shell.
[ -d "$dir" ] && [ ! -L "$dir" ] || exit 0
ukis=$(for uki in "$dir"/oboro-*.efi; do
        [ -f "$uki" ] && [ ! -L "$uki" ] || continue
        version=${uki##*/oboro-}
        version=${version%.efi}
        case "$version" in ""|[!A-Za-z0-9]*|*[!A-Za-z0-9._+-]*) continue ;; esac
        echo "$uki"
    done | version_sort -r) || true
[ -n "$ukis" ] || exit 0

device=$(${grub_probe} --target=device "$dir")
path=$(make_system_path_relative_to_its_root "$dir")
access=$(prepare_grub_to_access_device "$device" | grub_add_tab)
name=${GRUB_DISTRIBUTOR:-Oboro OS}
first=true
for uki in $ukis; do
    file=${uki##*/}
    version=${file#oboro-}
    version=${version%.efi}
    if [ "$first" = true ]; then
        title=$name
        id=oboro-uki
        first=false
    else
        title="$name (Linux $version)"
        id=oboro-uki-$version
    fi
    echo "Found kernel image: $uki" >&2
    cat << ENTRY
menuentry '$(echo "$title" | grub_quote)' --class oboro --class gnu-linux --class os --unrestricted \$menuentry_id_option '$id' {
$access
	clear
	echo 'Loading $(echo "$name" | grub_quote) ...'
	chainloader $path/$file
}
ENTRY
done
OBORO_UKI_END
chmod 0755 /etc/grub.d/09_oboro_uki.new
mv -f /etc/grub.d/09_oboro_uki.new /etc/grub.d/09_oboro_uki
install -d -m 0755 /usr/share/grub/themes/oboro
cat > /usr/share/grub/themes/oboro/theme.txt << 'OBORO_THEME_END'
# Oboro OS: the boot menu, on our picture (background.png; GRUB's fonts are
# put beside it when the image is built: build/configure-rootfs.sh). GRUB
# cannot fit a picture to the screen any other way than by stretching it.
title-text: ""
desktop-image: "background.png"
desktop-image-scale-method: "stretch"
desktop-color: "#06060f"

# GRUB's terminal over the whole screen, black and without a frame. When an
# entry starts, the menu and the picture go and the entry's own line stands
# there ("Loading Oboro OS ..."), where the system's lines follow as soon as
# the kernel runs: from the choice in the menu on, the screen says what is
# being done.
terminal-font: "Unifont Regular 16"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"

# The countdown: a thin line under the name (the bar itself is 28 pixels high
# and empty but for the line: GRUB's progress bar is never lower).
+ progress_bar {
  id = "__timeout__"
  left = 50%-347
  top = 74%-11
  width = 694
  height = 28
  text = ""
  bar_style = "track_*.png"
  highlight_style = "fill_*.png"
}

+ boot_menu {
  left = 50%-260
  top = 79%
  width = 520
  height = 17%
  item_font = "DejaVu Sans Regular 16"
  item_color = "#9d97c4"
  selected_item_color = "#ffffff"
  item_height = 30
  item_padding = 0
  item_spacing = 4
  icon_width = 0
  icon_height = 0
  item_icon_space = 12
  selected_item_pixmap_style = "select_*.png"
  scrollbar = false
}
OBORO_THEME_END
# On /boot, which is not encrypted, nothing is written through a link that
# someone may have left there: the updater's own code for that does it.
python3 - << 'ON_BOOT'
import os
import sys
from pathlib import Path

sys.path.insert(0, "/usr/lib/oboro-updater")
from oboro_updater import snapshots

boot = snapshots.BOOT
theme = "grub/themes/oboro"
try:
    directory = snapshots._open_dir(boot, theme)
except OSError as problem:
    sys.exit(f"upgrade-to-0.8.8: {boot / theme} is not a directory of its own ({problem}); the menu's theme is left as it is")
try:
    try:
        os.unlink("starting.png", dir_fd=directory)
    except FileNotFoundError:
        pass
    source = os.open("background.png", os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
    with os.fdopen(source, "rb") as picture:
        Path("/usr/share/grub/themes/oboro/background.png").write_bytes(picture.read())
finally:
    os.close(directory)
snapshots.write_text_file(boot / theme / "theme.txt", Path("/usr/share/grub/themes/oboro/theme.txt").read_text(), boot)
ON_BOOT
say "the boot menu's entries say what they load; the picture stays in the menu only"

# --- 5. initramfs, kernel images, boot menu -------------------------------------------
if [ "$version" != 0.8.8 ]; then
    sed -i 's/^VERSION_ID=.*/VERSION_ID=0.8.8/; s/^PRETTY_NAME=.*/PRETTY_NAME="Oboro OS 0.8.8"/' /etc/os-release
fi
named() { # <initramfs>: does it call itself by the system's name already?
    [ -s "$1" ] && lsinitrd -f usr/lib/initrd-release "$1" 2>/dev/null | grep -q '^NAME=.*Oboro'
}
for directory in /lib/modules/*/; do
    kver=$(basename "$directory")
    [ -e "${directory}vmlinuz" ] || continue
    if [ "$uki" = yes ]; then
        if named "/var/lib/oboro-uki/initramfs-$kver.img"; then continue; fi
        say "making the initramfs and the kernel image for $kver anew (about a minute)"
        /usr/libexec/distro/secureboot kernel-added "$kver"
    elif [ -f "/boot/initramfs-$kver.img" ]; then
        if named "/boot/initramfs-$kver.img"; then continue; fi
        say "making the initramfs for $kver anew (about a minute)"
        dracut --force --kver "$kver" "/boot/initramfs-$kver.img.new"
        chmod 0600 "/boot/initramfs-$kver.img.new"
        mv -f "/boot/initramfs-$kver.img.new" "/boot/initramfs-$kver.img"
    fi
done
# Every kernel image that does not have the new command line yet is made anew.
[ "$uki" != yes ] || /usr/libexec/distro/secureboot refresh
python3 - << 'MENU'
import subprocess
import sys

sys.path.insert(0, "/usr/lib/oboro-updater")
from oboro_updater import snapshots


def run(argv):
    done = subprocess.run(argv, capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


print(">>> the boot menu is written anew" if snapshots.make_boot_menu(run) else ">>> there is no boot menu to write here")
MENU
say "done. Restart: after the choice in the boot menu the screen shows what is being started."
