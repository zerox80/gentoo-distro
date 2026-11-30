#!/bin/bash
# Builds the optional software listed in installer/extras.json as binary
# packages. They go on the ISO next to the live system, so the installer can
# add them without a network connection. Runs inside the "extras" build stage.
set -euo pipefail

# The repository that goes on the ISO: exactly the packages merged here.
repo=/var/cache/oboro-extras
# What earlier builds compiled here, kept in a cache mount (build/Containerfile).
# Portage takes a package from it only where version, USE flags and
# dependencies still match, so a rerun of this stage mostly installs instead
# of compiling.
export PKGDIR=/var/cache/extras-binpkgs
# Package everything that gets compiled, and merge nothing that was fetched
# ready-made: whatever a component needs must end up in the repository.
# These packages are built here and carry no signature. They are trusted the
# way the live system on the same medium is: through the ISO's checksum.
export FEATURES="${FEATURES:-} buildpkg -getbinpkg -binpkg-request-signature"
mkdir -p "$repo" "$PKGDIR"

# The kernel is the live system's, and nothing here may replace it: kernel
# modules (the NVIDIA driver's) must be built for exactly this one.
opts=(--binpkg-respect-use=y --with-bdeps=n --quiet-build=y --color=n --oneshot
      --exclude "sys-kernel/gentoo-kernel-bin virtual/dist-kernel")
kernel=$(sed -n -E 's|^dir (/usr)?/lib/modules/([^/]+)$|\2|p' /var/db/pkg/sys-kernel/*/CONTENTS | sort -u)
[ "$(printf '%s\n' "$kernel" | grep -c .)" = 1 ] ||
    { echo "extras: expected one installed kernel, found: $kernel" >&2; exit 1; }

# Portage numbers every merge (COUNTER, a file without a final newline).
last_counter() { awk '$1 > max { max = $1 } END { print max + 0 }' /var/db/pkg/*/*/COUNTER; }
# Every package merged after the given counter, with the time it was built:
# together they name the binary package it was merged from or made into.
merged_since() {
    local dir
    for dir in /var/db/pkg/*/*; do
        [ "$(cat "$dir/COUNTER")" -gt "$1" ] || continue
        echo "${dir#/var/db/pkg/} $(cat "$dir/BUILD_TIME")"
    done
}
# Of the packages merged after the given counter, those with kernel modules
# for another kernel than the installed one.
wrong_kernel() {
    local pkg built versions
    merged_since "$1" | while read -r pkg built; do
        versions=$(sed -n -E 's|^obj (/usr)?/lib/modules/([^/]+)/.*|\2|p' "/var/db/pkg/$pkg/CONTENTS" | sort -u)
        if [ -n "$versions" ] && [ "$versions" != "$kernel" ]; then echo "$pkg"; fi
    done
}

python3 - > /tmp/components <<'PY'
import json
for name, entry in json.load(open("/run/extras.json")).items():
    print(name, *entry["packages"])
PY

: > /tmp/merged
while read -r name atoms; do
    echo ">>> extras: $name ($atoms)"
    before=$(last_counter)
    # shellcheck disable=SC2086
    emerge "${opts[@]}" --usepkg=y $atoms
    # A cached package with modules for an older kernel is not taken: its
    # modules depend on virtual/dist-kernel:= (sub-slot: the kernel version),
    # which the installed kernel no longer matches. Should one get through
    # all the same, it is compiled again here.
    stale=$(wrong_kernel "$before")
    if [ -n "$stale" ]; then
        echo ">>> extras: built for another kernel than $kernel, compiling again:" $stale
        # shellcheck disable=SC2046
        emerge "${opts[@]}" --usepkg=n $(printf '=%s ' $stale)
        stale=$(wrong_kernel "$before")
        [ -z "$stale" ] || { echo "extras: modules for another kernel than $kernel:" $stale >&2; exit 1; }
    fi
    merged=$(merged_since "$before")
    [ -n "$merged" ] || { echo "extras: $name merged nothing" >&2; exit 1; }
    echo "$merged" >> /tmp/merged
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
        esac > "$repo/nvidia-supported-gpus.json"
        python3 -c 'import json, sys; json.load(open(sys.argv[1]))' "$repo/nvidia-supported-gpus.json"
    fi
done < /tmp/components

# Copies the binary package of every merged package into the repository: the
# one with its build time, whether it was just made or taken from the cache.
python3 - "$repo" /tmp/merged <<'PY'
import os, shutil, sys
import portage

repo, merged = sys.argv[1:]
bintree = portage.db[portage.root]["bintree"]
bintree.populate()
cached = bintree.dbapi.cpv_all()
for line in sorted(set(open(merged).read().splitlines())):
    cpv, built = line.split()
    found = [p for p in cached
             if p == cpv and bintree.dbapi.aux_get(p, ["BUILD_TIME"])[0] == built]
    if len(found) != 1:
        sys.exit(f"extras: {len(found)} binary packages of {cpv} built at {built}")
    path = bintree.getname(found[0])
    target = os.path.join(repo, os.path.relpath(path, bintree.pkgdir))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copy2(path, target)
PY

PKGDIR=$repo emaint binhost --fix
cp /run/extras.json "$repo/extras.json"
echo ">>> extras: $(find "$repo" -name '*.gpkg.tar' | wc -l) packages, $(du -sh "$repo" | cut -f1)"
python3 /run/prune-binpkgs.py || echo ">>> warning: $PKGDIR was not pruned" >&2
