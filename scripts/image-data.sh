#!/usr/bin/env bash
# Copies the data files the installer reads (glibc's locale list, keyboard
# layouts, time zones, iso-codes and their translations) out of the rootfs
# image into out/image-data, for the unit tests:
#
#   scripts/image-data.sh
#   OBORO_TEST_ROOT=out/image-data python3 -m pytest installer/tests
#
# Without it, the tests that need the real data are skipped.
set -euo pipefail
cd "$(dirname "$0")/.."
. ./distro.conf
image=${IMAGE:-localhost/${DISTRO_ID}-rootfs:${IMAGE_TAG:-latest}}
dest=out/image-data
rm -rf "$dest"
mkdir -p "$dest"
podman run --rm --network=none --security-opt label=disable --volume "$PWD/$dest:/dest" "$image" bash -c '
set -e
cd /
paths="usr/share/i18n/SUPPORTED usr/share/i18n/locales usr/share/X11/xkb/rules/evdev.xml usr/share/zoneinfo
       usr/share/iso-codes/json usr/share/systemd/kbd-model-map usr/share/keymaps etc/locale.gen
       etc/passwd etc/group"
for domain in iso_639-3 iso_3166-1 xkeyboard-config gnome-control-center-2.0-timezones; do
    paths="$paths $(ls -d usr/share/locale/*/LC_MESSAGES/$domain.mo 2>/dev/null | tr "\n" " ")"
done
tar -cf - $paths | tar -C /dest -xf -
'
echo "image data in $dest ($(du -sh "$dest" | cut -f1))"
