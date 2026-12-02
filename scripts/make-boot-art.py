#!/usr/bin/env python3
"""Makes the pictures of the boot menu and the start screen from one drawing.

    scripts/make-boot-art.py [drawing]

The drawing (build/artwork/start-screen.webp unless another is named) is the
start screen as it was designed, 16:9: the sign, the name, a progress line
under them, mist along the bottom. The results are in the repository; this is
run again only when the drawing changes. It needs Pillow.

  usr/share/plymouth/themes/oboro/
      background.png   the drawing at 1920x1080 without its progress line:
                       GRUB's menu and the start screen both show this file,
                       so one hands over to the other without a jump
      track.png, glow.png
                       the line and the light that runs along it, drawn by
                       the start screen where the drawing had its line
      lock.png, entry.png, bullet.png
                       for a password asked for while the start screen shows
  usr/share/grub/themes/oboro/
      starting.png     the picture with the line and the light at rest a fifth
                       of the way along it: what stays on the screen from the moment an
                       entry starts until the start screen moves the light on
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
PLYMOUTH = REPO / "build/rootfs-overlay/usr/share/plymouth/themes/oboro"
GRUB = REPO / "build/rootfs-overlay/usr/share/grub/themes/oboro"
SIZE = (1920, 1080)
# Where the drawing has its line, as parts of its width and height. The theme
# files name the same place (oboro.script, theme.txt).
LINE_Y = 0.7428
LINE_WIDTH = 694                    # pixels at 1920 across
# Where the light rests in starting.png, as a part of the line's width from
# its left end; oboro.script starts its first run of the light there.
REST = 0.20
LAVENDER = (214, 208, 255)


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
    # that a screen with raised blacks shows. Where there is light, nothing changes.
    # "Dark" is where nothing near is lit: the brightest pixel around counts,
    # so the thin letters under the name keep their edges.
    lit = art.convert("L").filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(10))
    dark = lit.point(lambda v: 255 if v <= 40 else 0 if v >= 64 else int(255 * (64 - v) / 24))
    return Image.composite(art.filter(ImageFilter.GaussianBlur(12)), art, dark)


def track() -> Image.Image:
    image = Image.new("RGBA", (LINE_WIDTH, 3), (0, 0, 0, 0))
    pixels = image.load()
    for x in range(LINE_WIDTH):
        alpha = 150 * min(1.0, min(x, LINE_WIDTH - 1 - x) / 60)     # fades out at both ends
        for y, part in enumerate((0.45, 1.0, 0.45)):
            pixels[x, y] = (92, 88, 140, int(alpha * part))
    return image


def glow() -> Image.Image:
    """The light: a white core, a halo, and a tail behind it (it runs to the right)."""
    width, height = 340, 96
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pixels = image.load()
    centre_x, centre_y = width * 0.68, height / 2
    for y in range(height):
        for x in range(width):
            dx, dy = x - centre_x, y - centre_y
            stretch = 3.6 if dx < 0 else 1.6
            halo = max(0.0, 1 - ((dx / (stretch * 40)) ** 2 + (dy / 40) ** 2) ** 0.5) ** 2.0
            core = max(0.0, 1 - ((dx / (stretch * 34)) ** 2 + (dy / 2.6) ** 2) ** 0.5) ** 1.2
            white = min(1.0, core * 1.25)
            pixels[x, y] = (int(176 + 79 * white), int(166 + 89 * white), int(238 + 17 * white),
                            int(255 * min(1.0, 0.5 * halo + core)))
    return image


def starting(picture: Image.Image, line: Image.Image, light: Image.Image) -> Image.Image:
    """The picture as the start screen's first frame has it: line and light, at rest."""
    image = picture.convert("RGBA")
    left = (SIZE[0] - LINE_WIDTH) // 2
    y = round(SIZE[1] * LINE_Y)
    image.alpha_composite(line, (left, y - line.size[1] // 2))
    image.alpha_composite(light, (left + round(REST * LINE_WIDTH) - int(light.size[0] * 0.68), y - light.size[1] // 2))
    return image.convert("RGB")


def lock() -> Image.Image:
    s = 4                                           # drawn four times the size, then reduced
    image = Image.new("RGBA", (40 * s, 48 * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    colour = (*LAVENDER, 255)
    draw.arc((9 * s, 3 * s, 31 * s, 31 * s), 180, 360, fill=colour, width=4 * s)
    draw.line((11 * s, 17 * s, 11 * s, 24 * s), fill=colour, width=4 * s)
    draw.line((29 * s, 17 * s, 29 * s, 24 * s), fill=colour, width=4 * s)
    draw.rounded_rectangle((4 * s, 21 * s, 36 * s, 45 * s), radius=5 * s, fill=colour)
    draw.ellipse((17 * s, 29 * s, 23 * s, 35 * s), fill=(20, 18, 44, 255))
    draw.rectangle((19 * s, 33 * s, 21 * s, 40 * s), fill=(20, 18, 44, 255))
    return image.resize((40, 48), Image.LANCZOS)


def entry() -> Image.Image:
    s = 4
    image = Image.new("RGBA", (360 * s, 44 * s), (0, 0, 0, 0))
    ImageDraw.Draw(image).rounded_rectangle(
        (s, s, 359 * s - 1, 43 * s - 1), radius=21 * s, fill=(12, 11, 30, 215),
        outline=(150, 142, 214, 255), width=6)
    return image.resize((360, 44), Image.LANCZOS)


def bullet() -> Image.Image:
    image = Image.new("RGBA", (48, 48), (0, 0, 0, 0))
    ImageDraw.Draw(image).ellipse((2, 2, 45, 45), fill=(232, 228, 255, 255))
    return image.resize((12, 12), Image.LANCZOS)


def thin_line(colour: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGBA", (8, 28), (0, 0, 0, 0))
    for x in range(8):
        for y in (13, 14):
            image.putpixel((x, y), (*colour, 255))
    return image


def main() -> int:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    PLYMOUTH.mkdir(parents=True, exist_ok=True)
    GRUB.mkdir(parents=True, exist_ok=True)
    picture, line, light = background(source), track(), glow()
    made = {
        PLYMOUTH / "background.png": picture,
        PLYMOUTH / "track.png": line,
        PLYMOUTH / "glow.png": light,
        GRUB / "starting.png": starting(picture, line, light),
        PLYMOUTH / "lock.png": lock(),
        PLYMOUTH / "entry.png": entry(),
        PLYMOUTH / "bullet.png": bullet(),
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
