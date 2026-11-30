#!/bin/bash
# Builds the optional software listed in installer/extras.json as binary
# packages. They go on the ISO next to the live system, so the installer can
# add them without a network connection. Runs inside the "extras" build stage.
set -euo pipefail

export PKGDIR=/var/cache/oboro-extras
# Package everything that gets merged, and merge nothing that was fetched
# ready-made: whatever a component needs must end up in PKGDIR.
# These packages are built here and carry no signature. They are trusted the
# way the live system on the same medium is: through the ISO's checksum.
export FEATURES="${FEATURES:-} buildpkg -getbinpkg -binpkg-request-signature"
mkdir -p "$PKGDIR"

python3 - > /tmp/components <<'PY'
import json
for name, entry in json.load(open("/run/extras.json")).items():
    print(name, *entry["packages"])
PY

while read -r name atoms; do
    echo ">>> extras: $name ($atoms)"
    # shellcheck disable=SC2086
    emerge --usepkg=n --with-bdeps=n --quiet-build=y --color=n --oneshot $atoms
    if [ "$name" = nvidia-current ]; then
        # Not pinned to a series: whatever Gentoo has released when the ISO is
        # built, so that a build with --latest carries the driver for the
        # newest cards. The log says which one it was.
        echo ">>> extras: nvidia-current is $(portageq best_version / x11-drivers/nvidia-drivers)"
        # NVIDIA's own list of supported cards, which also names the legacy
        # series for cards the current driver has dropped. The installer reads
        # it to pick the driver for the hardware it finds.
        list=$(find /usr/share/doc -path '*nvidia-drivers-*' -name 'supported-gpus.json*' | head -n1)
        [ -n "$list" ] || { echo "supported-gpus.json not found" >&2; exit 1; }
        case "$list" in
            *.bz2) bzcat "$list" ;;
            *.xz) xzcat "$list" ;;
            *.gz) zcat "$list" ;;
            *) cat "$list" ;;
        esac > "$PKGDIR/nvidia-supported-gpus.json"
        python3 -c 'import json, sys; json.load(open(sys.argv[1]))' "$PKGDIR/nvidia-supported-gpus.json"
    fi
done < /tmp/components

emaint binhost --fix
cp /run/extras.json "$PKGDIR/extras.json"
echo ">>> extras: $(find "$PKGDIR" -name '*.gpkg.tar' | wc -l) packages, $(du -sh "$PKGDIR" | cut -f1)"
