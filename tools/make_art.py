"""Draw the images the PSP's menu shows for the reader, and the downloader's icon.

    ICON0.PNG  144x80   the icon in the Game list
    PIC1.PNG   480x272  the backdrop shown behind the menu when it is selected
    app.ico    16-256   the desktop app's window and executable icon

All are drawn from scratch with Pillow and the project's own fonts, so
there are no third-party art assets to license.

    python tools/make_art.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "psp_reader" / "assets"
FONTS = ASSETS / "fonts"
APP_ICON = ROOT / "ao3psp" / "assets" / "app.ico"
ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)

INK = (16, 14, 12)
PAPER = (244, 239, 230)
PAPER_LINE = (176, 167, 152)
RED = (153, 0, 0)
RED_LIGHT = (201, 62, 54)
MUTED = (150, 143, 132)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    """Vertical gradient, with a little ordered noise so it does not band on a 16-bit screen."""
    w, h = size
    img = Image.new("RGB", size)
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        for x in range(w):
            dither = ((x * 7 + y * 13) % 5 - 2) * 0.6
            px[x, y] = tuple(
                max(0, min(255, round(top[i] + (bottom[i] - top[i]) * t + dither))) for i in range(3)
            )
    return img


def page(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], *, line_gap: int, radius: int,
         lines: list[float]) -> None:
    """A sheet of paper with ragged-right lines of 'text' and a bookmark ribbon."""
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=radius, fill=PAPER)
    margin = max(4, (x1 - x0) // 8)
    y = y0 + margin + 1
    thickness = max(1, line_gap // 4)
    for fraction in lines:
        if y + thickness > y1 - margin:
            break
        if fraction > 0:
            width = round((x1 - x0 - 2 * margin) * fraction)
            draw.rounded_rectangle((x0 + margin, y, x0 + margin + width, y + thickness - 1),
                                   radius=thickness // 2, fill=PAPER_LINE)
        y += line_gap
    # the ribbon hangs over the top edge, with a notch cut out of its end
    rw = max(5, (x1 - x0) // 7)
    rx = x1 - margin - rw
    rb = y0 + (y1 - y0) * 2 // 5
    draw.polygon([(rx, y0 - 2), (rx + rw, y0 - 2), (rx + rw, rb), (rx + rw // 2, rb - rw // 2), (rx, rb)],
                 fill=RED_LIGHT)


def make_icon() -> Image.Image:
    scale = 4                               # draw large, then shrink: free anti-aliasing
    w, h = 144 * scale, 80 * scale
    img = gradient((w, h), (38, 12, 10), INK)
    draw = ImageDraw.Draw(img)

    page(draw, (10 * scale, 9 * scale, 56 * scale, 71 * scale), line_gap=6 * scale, radius=3 * scale,
         lines=[0.55, 0, 1, 0.92, 1, 0.74, 0, 1, 0.88, 0.6])

    title = font("ReaderSerif-Bold.ttf", 25 * scale)
    sub = font("ReaderSans-Regular.ttf", 11 * scale)
    draw.text((66 * scale, 14 * scale), "AO3", font=title, fill=PAPER)
    draw.text((67 * scale, 42 * scale), "Reader", font=font("ReaderSerif-Italic.ttf", 17 * scale), fill=PAPER)
    draw.text((67 * scale, 64 * scale), "offline", font=sub, fill=MUTED)
    return img.resize((144, 80), Image.LANCZOS)


def make_backdrop() -> Image.Image:
    scale = 2
    w, h = 480 * scale, 272 * scale
    img = gradient((w, h), (46, 12, 10), (6, 5, 5))
    draw = ImageDraw.Draw(img)

    # two pages on the right; the menu's own text sits on the left
    page(draw, (300 * scale, 44 * scale, 420 * scale, 214 * scale), line_gap=11 * scale, radius=5 * scale,
         lines=[0.5, 0, 1, 0.94, 1, 0.82, 1, 0.4, 0, 1, 0.9, 1, 0.97, 0.66])
    shade = Image.new("RGB", (w, h), INK)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((300 * scale, 44 * scale, 420 * scale, 214 * scale),
                                           radius=5 * scale, fill=120)
    img = Image.composite(shade, img, mask)  # push the back page into the shadows
    draw = ImageDraw.Draw(img)
    page(draw, (338 * scale, 66 * scale, 458 * scale, 236 * scale), line_gap=11 * scale, radius=5 * scale,
         lines=[0.62, 0, 1, 0.9, 1, 0.96, 0.78, 0, 1, 0.92, 1, 0.5, 0, 1])

    draw.text((30 * scale, 176 * scale), "AO3 Reader", font=font("ReaderSerif-Bold.ttf", 30 * scale), fill=PAPER)
    draw.text((31 * scale, 216 * scale), "Stories from the Archive, offline.",
              font=font("ReaderSerif-Italic.ttf", 13 * scale), fill=MUTED)
    return img.resize((480, 272), Image.LANCZOS)


def make_app_icon() -> Image.Image:
    """The downloader's icon: the same page and ribbon on a rounded tile."""
    scale = 2
    size = 256 * scale
    tile = gradient((size, size), (64, 18, 14), INK)
    page(ImageDraw.Draw(tile), (62 * scale, 42 * scale, 194 * scale, 218 * scale), line_gap=17 * scale,
         radius=9 * scale, lines=[0.55, 0, 1, 0.92, 1, 0.74, 0, 1, 0.88])
    corners = Image.new("L", (size, size), 0)
    ImageDraw.Draw(corners).rounded_rectangle((0, 0, size - 1, size - 1), radius=56 * scale, fill=255)
    icon = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    icon.paste(tile, (0, 0), corners)
    return icon.resize((256, 256), Image.LANCZOS)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for name, image in (("ICON0.PNG", make_icon()), ("PIC1.PNG", make_backdrop())):
        path = ASSETS / name
        image.save(path, optimize=True)
        print(f"{path.relative_to(ROOT)}  {image.size[0]}x{image.size[1]}  {path.stat().st_size} bytes")

    APP_ICON.parent.mkdir(parents=True, exist_ok=True)
    make_app_icon().save(APP_ICON, sizes=[(n, n) for n in ICON_SIZES])
    print(f"{APP_ICON.relative_to(ROOT)}  {ICON_SIZES[0]}-{ICON_SIZES[-1]} px  {APP_ICON.stat().st_size} bytes")


if __name__ == "__main__":
    main()
