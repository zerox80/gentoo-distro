#!/usr/bin/env bash
# Runs Flutter for the installer's window (installer/app) in the same
# container the ISO build uses, so nothing has to be installed on the host.
#
#   scripts/flutter.sh test                 unit and widget tests
#   scripts/flutter.sh analyze
#   scripts/flutter.sh build linux --release
#   scripts/flutter.sh pub get
#   scripts/flutter.sh --image              only build the SDK image
#
# The SDK image is built from build/Containerfile (stage flutter-sdk) with the
# versions pinned in distro.conf. Downloaded Dart packages are kept in a podman
# volume between runs.
set -euo pipefail

cd "$(dirname "$0")/.."
. ./distro.conf

image="localhost/${DISTRO_ID}-flutter-sdk:${FLUTTER_VERSION}"

build_image() {
    podman build --pull=missing --target flutter-sdk --tag "$image" \
        --build-arg FLUTTER_VERSION="$FLUTTER_VERSION" \
        --build-arg FLUTTER_SHA256="$FLUTTER_SHA256" \
        --file build/Containerfile .
}

if [ "${1:-}" = --image ]; then
    build_image
    exit
fi
podman image exists "$image" || build_image

tty=()
[ -t 0 ] && [ -t 1 ] && tty=(-it)
# The host's fonts, for the page pictures (test_screens), where it has them.
fonts=()
[ -d /usr/share/fonts ] && fonts=(--volume /usr/share/fonts:/fonts:ro)
exec podman run --rm "${tty[@]}" --security-opt label=disable "${fonts[@]}" \
    --volume "$PWD/installer/app:/src" --workdir /src \
    --volume "${DISTRO_ID}-pub-cache:/var/cache/pub" \
    "$image" flutter "$@"
