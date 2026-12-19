"""Generate the TornadoWire PWA app icons into assets/icons/.

Design: dark slate (#263238, the site header colour) rounded square
with a white funnel silhouette. Drawn at 4x and downscaled for crisp
edges. Run once (or whenever the design changes); the PNGs are
committed and build.py copies assets/ into dist/ verbatim.

    python3 make_icons.py
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "icons")

SLATE = (38, 50, 56, 255)       # #263238
WHITE = (255, 255, 255, 255)
SS = 4                          # supersampling factor


def draw_icon(size, path, *, bleed=False, span=0.84):
    s = size * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if bleed:
        d.rectangle([0, 0, s, s], fill=SLATE)
    else:
        r = int(s * 0.18)
        d.rounded_rectangle([0, 0, s - 1, s - 1], radius=r, fill=SLATE)
    # funnel: wide cloud band tapering to a point, centred, spanning
    # `span` of the width
    cx = s / 2
    half = s * span / 2
    top = s * 0.24
    pts = [
        (cx - half, top),
        (cx + half, top),
        (cx + half * 0.55, top + s * 0.16),
        (cx + half * 0.22, top + s * 0.34),
        (cx + half * 0.10, top + s * 0.52),
        (cx, s * 0.86),
        (cx - half * 0.10, top + s * 0.52),
        (cx - half * 0.22, top + s * 0.34),
        (cx - half * 0.55, top + s * 0.16),
    ]
    d.polygon(pts, fill=WHITE)
    img = img.resize((size, size), Image.LANCZOS)
    os.makedirs(OUT, exist_ok=True)
    img.save(path)
    print("wrote", path)


if __name__ == "__main__":
    draw_icon(192, os.path.join(OUT, "icon-192.png"))
    draw_icon(512, os.path.join(OUT, "icon-512.png"))
    draw_icon(512, os.path.join(OUT, "icon-maskable-512.png"),
              bleed=True, span=0.6)
    draw_icon(180, os.path.join(OUT, "apple-touch-icon.png"))
