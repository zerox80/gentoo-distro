"""What a server holds: images, their versions, and which of them may go."""

import re
from dataclasses import dataclass

# One line of "rsync --list-only": mode, size, date, time, name.
_LINE = re.compile(r"(\S{10})\s+([0-9.,]+)\s+(\d{4})/(\d\d)/(\d\d)\s+\d\d:\d\d:\d\d\s+(.+)$")


@dataclass(frozen=True)
class Image:
    name: str
    version: str
    size: int
    date: str  # the day it was built, YYYY-MM-DD
    has_checksum: bool = True

    @property
    def checksum_name(self) -> str:
        return self.name + ".sha256"


def image_name(distro: str, version: str) -> str:
    return f"{distro}-{version}-amd64.iso"


def version_of(name: str, distro: str) -> str | None:
    """The version in an image's file name, None for any other file."""
    match = re.fullmatch(re.escape(distro) + r"-([0-9][0-9A-Za-z.]*)-amd64\.iso", name)
    return match.group(1) if match else None


def version_key(version: str) -> tuple:
    """Sorts versions as numbers, part by part: 0.10 comes after 0.9."""
    key = []
    for part in version.split("."):
        digits = re.match(r"[0-9]*", part).group(0)
        key.append((int(digits) if digits else -1, part[len(digits):]))
    return tuple(key)


def parse_listing(text: str, distro: str) -> list[Image]:
    """The images in the output of "rsync --list-only", newest version first.
    Files that are not images of this distribution are not looked at."""
    files = {}
    for line in text.splitlines():
        match = _LINE.match(line.strip())
        if not match or not match.group(1).startswith("-"):
            continue
        size = int(re.sub(r"[.,]", "", match.group(2)))
        files[match.group(6)] = (size, "-".join(match.group(3, 4, 5)))
    images = []
    for name, (size, date) in files.items():
        version = version_of(name, distro)
        if version is not None:
            images.append(Image(name, version, size, date, name + ".sha256" in files))
    return sorted(images, key=lambda image: version_key(image.version), reverse=True)


def to_remove(images: list[Image], keep: int, current: str | None = None) -> list[Image]:
    """The images that go when only the `keep` newest versions stay. The
    version that was just published stays whatever its number."""
    if keep < 1:
        raise ValueError("at least one version has to stay")
    ordered = sorted(images, key=lambda image: version_key(image.version), reverse=True)
    staying = [image for image in ordered if image.version == current]
    for image in ordered:
        if len(staying) >= keep:
            break
        if image not in staying:
            staying.append(image)
    return [image for image in ordered if image not in staying]


def human_size(size: int) -> str:
    """A size as people say it, in powers of 1000 like the makers of disks."""
    value = float(size)
    for unit in ("B", "kB", "MB", "GB", "TB"):
        if value < 1000 or unit == "TB":
            return f"{int(value)} B" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1000
    raise AssertionError("unreachable")
