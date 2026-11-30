#!/usr/bin/env bash
# Builds the live ISO into ./out. Needs only podman; no root.
#
#   build/build.sh             build from the pinned snapshot in distro.conf
#   build/build.sh --latest    build from Gentoo's newest snapshot, and pin it:
#                              distro.conf is set to it, so that the next
#                              build without --latest gets the very same, and
#                              from the same cache
#   build/build.sh --image     stop after the rootfs image (no ISO)
#
# Environment: JOBS (parallel build jobs), OUT (output directory),
#              SQUASHFS_LEVEL (zstd level 1-22, lower is faster; default 6,
#              use 15 for a release).
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf

latest=0 image_only=0
for arg in "$@"; do
    case "$arg" in
        --latest) latest=1 ;;
        --image) image_only=1 ;;
        *) echo "unknown option: $arg" >&2; exit 2 ;;
    esac
done
# The newest tag of an image on Docker Hub that matches a pattern.
newest_tag() { # <image> <extended regex>
    local tags
    if command -v skopeo >/dev/null; then
        tags=$(skopeo list-tags "docker://$1" |
            python3 -c 'import json, sys; print("\n".join(json.load(sys.stdin)["Tags"]))')
    else
        tags=$(podman search --list-tags --limit 10000 --format '{{.Tag}}' "$1")
    fi
    printf '%s\n' "$tags" | grep -E "$2" | sort | tail -n1
}

if [ "$latest" = 1 ]; then
    # Gentoo's newest dated snapshot, not the moving "latest": a dated tag
    # does not change during the hour the rootfs takes, so the rootfs, the
    # extras and the ISO tools are all built from the same one. It is written
    # into distro.conf: the next build without --latest is then made from
    # exactly this snapshot, and from what this build left in the cache.
    STAGE3_TAG=$(newest_tag docker.io/gentoo/stage3 '^amd64-desktop-systemd-[0-9]{8}$')
    PORTAGE_TAG=$(newest_tag docker.io/gentoo/portage '^[0-9]{8}$')
    [ -n "$STAGE3_TAG" ] && [ -n "$PORTAGE_TAG" ] ||
        { echo "Gentoo's newest snapshot could not be found" >&2; exit 1; }
    sed -i -e "s/^STAGE3_TAG=.*/STAGE3_TAG=\"$STAGE3_TAG\"/" \
           -e "s/^PORTAGE_TAG=.*/PORTAGE_TAG=\"$PORTAGE_TAG\"/" distro.conf
    echo ">>> newest Gentoo snapshot: stage3 $STAGE3_TAG, portage $PORTAGE_TAG (pinned in distro.conf)"
fi
pull="--pull=missing"

KERNEL=${KERNEL:-stable}
case "$KERNEL" in
    latest|stable) ;;
    *[!0-9.]*|.*|*.|*..*|*.*.*|"") echo "KERNEL in distro.conf must be latest, stable or a series like 6.18, not '$KERNEL'" >&2; exit 2 ;;
    *.*) ;;
    *) echo "KERNEL in distro.conf must be latest, stable or a series like 6.18, not '$KERNEL'" >&2; exit 2 ;;
esac

JOBS=${JOBS:-$(nproc)}
OUT=${OUT:-$PWD/out}
rootfs_image="localhost/${DISTRO_ID}-rootfs:latest"
extras_image="localhost/${DISTRO_ID}-extras:latest"
tools_image="localhost/${DISTRO_ID}-isotools:latest"

build_stage() { # <stage> <tag>
    podman build "$pull" --target "$1" --tag "$2" \
        --build-arg STAGE3_TAG="$STAGE3_TAG" \
        --build-arg PORTAGE_TAG="$PORTAGE_TAG" \
        --build-arg JOBS="$JOBS" \
        --build-arg KERNEL="$KERNEL" \
        --build-arg FLUTTER_VERSION="$FLUTTER_VERSION" \
        --build-arg FLUTTER_SHA256="$FLUTTER_SHA256" \
        --file build/Containerfile .
}

echo ">>> rootfs image (stage3 $STAGE3_TAG, portage $PORTAGE_TAG)"
build_stage rootfs "$rootfs_image"
[ "$image_only" = 0 ] || exit 0

echo ">>> optional software as binary packages"
build_stage extras "$extras_image"

echo ">>> ISO tools image"
build_stage isotools "$tools_image"

echo ">>> ISO"
mkdir -p "$OUT"
# The rootfs image is mounted with a throwaway writable layer, so the image
# itself stays untouched. No network is needed to assemble the ISO.
podman run --rm --network=none --security-opt label=disable \
    --mount "type=image,source=${rootfs_image},destination=/rootfs,rw=true" \
    --mount "type=image,source=${extras_image},destination=/extras" \
    --volume "$OUT:/out" \
    --volume "$PWD/distro.conf:/distro.conf:ro" \
    --volume "$PWD/build/make-iso.sh:/make-iso.sh:ro" \
    --env SQUASHFS_LEVEL="${SQUASHFS_LEVEL:-6}" \
    "$tools_image" bash /make-iso.sh

echo ">>> done: $(ls "$OUT"/*.iso)"
