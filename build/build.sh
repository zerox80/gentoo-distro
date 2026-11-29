#!/usr/bin/env bash
# Builds the live ISO into ./out. Needs only podman; no root.
#
#   build/build.sh             build from the pinned snapshot in distro.conf
#   build/build.sh --latest    build from today's Gentoo instead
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
if [ "$latest" = 1 ]; then
    STAGE3_TAG="amd64-desktop-systemd"
    PORTAGE_TAG="latest"
    # The rootfs, the extras and the ISO tools are three builds and the first
    # takes about an hour. "latest" moves in the meantime, so the base images
    # are pulled once and every stage starts from what was pulled: extras
    # compiled against a newer Portage tree than the rootfs would not install.
    podman pull "docker.io/gentoo/portage:$PORTAGE_TAG"
    podman pull "docker.io/gentoo/stage3:$STAGE3_TAG"
    pull="--pull=never"
else
    pull="--pull=missing"
fi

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
