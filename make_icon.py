"""Draws the Lesson Formatter icon: blue rounded square, a white page with tidy
right-aligned lines, and a gold sparkle ("messy text in, neat lesson out").

Writes:
  formatter.ico              multi-size icon (16, 24, 32, 48, 64, 128, 256) used by the shortcut
  assets/formatter-256.png   preview / source raster
The vector source of the same design is assets/formatter.svg.

Needs Pillow (pip install pillow). Run: python make_icon.py
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SIZES = [16, 24, 32, 48, 64, 128, 256]
SS = 4  # supersampling factor for smooth edges

TOP = (59, 130, 246)      # gradient top
BOTTOM = (37, 70, 200)    # gradient bottom
PAGE = (255, 255, 255)
FOLD = (203, 220, 252)
INK = (37, 70, 200)
GOLD = (255, 200, 61)


def sparkle(d, cx, cy, r, fill):
    """Four-point star centred on (cx, cy) with outer radius r."""
    k = r * 0.28
    pts = [(cx, cy - r), (cx + k, cy - k), (cx + r, cy), (cx + k, cy + k),
           (cx, cy + r), (cx - k, cy + k), (cx - r, cy), (cx - k, cy - k)]
    d.polygon(pts, fill=fill)


def render(size):
    W = size * SS
    u = W / 100.0  # design units: 0..100, same grid as assets/formatter.svg
    small = size <= 24

    # background: vertical gradient clipped to a rounded square
    grad = Image.new('RGBA', (W, W))
    gd = ImageDraw.Draw(grad)
    for y in range(W):
        t = y / (W - 1)
        gd.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(TOP, BOTTOM)) + (255,))
    mask = Image.new('L', (W, W), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, W - 1], radius=22 * u, fill=255)
    img = Image.new('RGBA', (W, W), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)

    # page with a folded top-right corner
    x0, y0, x1, y1, f = 22 * u, 15 * u, 70 * u, 85 * u, 14 * u
    d.rounded_rectangle([x0, y0, x1, y1], radius=5 * u, fill=PAGE)
    d.polygon([(x1 - f, y0 - 1), (x1 + 1, y0 - 1), (x1 + 1, y0 + f)], fill=TOP)  # cut the corner
    d.polygon([(x1 - f, y0), (x1 - f, y0 + f), (x1, y0 + f)], fill=FOLD)          # the fold

    # tidy lines, right-aligned like Arabic text; the first is a heading
    right = x1 - 7 * u
    if small:
        lines = [(36, 22, 9), (53, 30, 7), (68, 20, 7)]
    else:
        lines = [(35, 24, 7), (49, 34, 5), (60, 28, 5), (71, 20, 5)]
    for cy, length, h in lines:
        d.rounded_rectangle([right - length * u, (cy - h / 2) * u, right, (cy + h / 2) * u],
                            radius=h / 2 * u, fill=INK)

    # gold sparkle overlapping the bottom-right of the page, with a blue halo
    cx, cy = 74 * u, 73 * u
    sparkle(d, cx, cy, (22 if small else 19) * u, TOP)
    sparkle(d, cx, cy, (17 if small else 15) * u, GOLD)
    if not small:
        sparkle(d, 84 * u, 52 * u, 5.5 * u, GOLD)

    return img.resize((size, size), Image.LANCZOS)


def main():
    images = [render(s) for s in SIZES]
    os.makedirs(os.path.join(HERE, 'assets'), exist_ok=True)
    images[-1].save(os.path.join(HERE, 'assets', 'formatter-256.png'))
    images[-1].save(os.path.join(HERE, 'formatter.ico'), format='ICO',
                    sizes=[(s, s) for s in SIZES], append_images=images[:-1])


if __name__ == '__main__':
    main()
