#!/usr/bin/env python3
"""Makes the pictures of the boot menu from one drawing.

    scripts/make-boot-art.py [drawing]

The drawing (build/artwork/start-screen.webp unless another is named) is 16:9:
the sign, the name, a progress line under them, mist along the bottom. The
results are in the repository; this is run again only when the drawing
changes. It needs Pillow.

  build/rootfs-overlay/usr/share/grub/themes/oboro/
      background.png   the drawing at 1920x1080 without its progress line
                       (the menu draws its countdown there)
      select_c.png     the bar under the chosen menu entry
      track_c.png, fill_c.png
                       the countdown: GRUB's progress bar is never lower than
                       28 pixels, so its two halves are a thin line on nothing
"""
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "build/artwork/start-screen.webp"
GRUB = REPO / "build/rootfs-overlay/usr/share/grub/themes/oboro"
SIZE = (1920, 1080)


def background(source: Path) -> Image.Image:
    art = Image.open(source).convert("RGB")
    width, height = art.size
    # The line goes: each column is filled from the rows above and below it.
    left, right = int(width * 0.285), int(width * 0.715)
    top, bottom = int(height * 0.695), int(height * 0.795)
    pixels = art.load()
    noise = random.Random(7)
    for x in range(left, right):
        above = [sum(pixels[x, y][c] for y in range(top - 6, top)) / 6 for c in range(3)]
        below = [sum(pixels[x, y][c] for y in range(bottom, bottom + 6)) / 6 for c in range(3)]
        for y in range(top, bottom):
            t = (y - top) / (bottom - top)
            t = t * t * (3 - 2 * t)
            pixels[x, y] = tuple(round(above[c] + (below[c] - above[c]) * t + noise.uniform(-0.6, 0.6))
                                 for c in range(3))
    band = art.crop((left - 40, top - 10, right + 40, bottom + 10)).filter(ImageFilter.GaussianBlur(6))
    ends = Image.new("L", band.size, 0)
    draw = ImageDraw.Draw(ends)
    draw.rectangle((0, 0, 80, band.size[1]), fill=255)
    draw.rectangle((band.size[0] - 80, 0, band.size[0], band.size[1]), fill=255)
    art.paste(band, (left - 40, top - 10), ends.filter(ImageFilter.GaussianBlur(12)))
    art = art.resize(SIZE, Image.LANCZOS)
    # The dark sky is smoothed: the drawing's compression left blocks there
    # that a screen with raised blacks shows. "Dark" is where nothing near is
    # lit: the brightest pixel around counts, so the thin letters under the
    # name keep their edges.
    lit = art.convert("L").filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(10))
    dark = lit.point(lambda v: 255 if v <= 40 else 0 if v >= 64 else int(255 * (64 - v) / 24))
    return Image.composite(art.filter(ImageFilter.GaussianBlur(12)), art, dark)


def thin_line(colour: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGBA", (8, 28), (0, 0, 0, 0))
    for x in range(8):
        for y in (13, 14):
            image.putpixel((x, y), (*colour, 255))
    return image


def main() -> int:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    GRUB.mkdir(parents=True, exist_ok=True)
    made = {
        GRUB / "background.png": background(source),
        GRUB / "select_c.png": Image.new("RGBA", (8, 8), (168, 160, 236, 52)),
        GRUB / "track_c.png": thin_line((60, 58, 96)),
        GRUB / "fill_c.png": thin_line((206, 199, 255)),
    }
    for path, image in made.items():
        image.save(path, optimize=True)
        print(f"{path.relative_to(REPO)}: {image.size[0]}x{image.size[1]}, {path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
