"""One geometry for artwork, relief and export. All coordinates are internal."""

from html import escape
from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageColor, ImageDraw

TAU = 2 * pi
BASE = ["#094652", "#f4c069", "#69cbb7", "#ffe8ab", "#208887", "#fff6cf"]


def arc(x, y, r, start=0.0, end=360.0, n=94):
    return [
        (x + r * cos(a), y + r * sin(a)) for a in np.linspace(start * pi / 180, end * pi / 180, n)
    ]


def cubic(start, *segments, n=31):
    pts = [start]
    for b, c, d in zip(segments[::3], segments[1::3], segments[2::3], strict=True):
        a = pts[-1]
        for k in range(1, n + 1):
            t = k / n
            u = 1 - t
            pts.append(
                tuple(
                    a[j] * u**3 + 3 * b[j] * t * u**2 + 3 * c[j] * t * t * u + d[j] * t**3
                    for j in range(2)
                )
            )
    return pts


def rotate(pts, a, x=500.0, y=500.0):
    ax, ay = cos(a), sin(a)
    return [(x + u * ax - v * ay, y + u * ay + v * ax) for u, v in pts]


class Panel:
    def __init__(self):
        self.items = []

    def fill(self, ink, pts):
        self.items.append((ink, pts, 0))

    def line(self, ink, pts, width):
        self.items.append((ink, pts, width))

    def disc(self, ink, x, y, r):
        self.fill(ink, arc(x, y, r, n=max(20, round(min(160, r * 0.87)))))

    def glint(self, ink, x, y, r):
        a = [
            (0, -r),
            (0.15 * r, -0.18 * r),
            (0.79 * r, 0),
            (0.15 * r, 0.18 * r),
            (0, r),
            (-0.15 * r, 0.18 * r),
            (-0.79 * r, 0),
            (-0.15 * r, -0.18 * r),
        ]
        self.fill(ink, rotate(a, 0, x, y))

    def inks(self, size):
        out = Image.new("L", (size, size))
        brush = ImageDraw.Draw(out)
        s = size * 0.001
        for ink, pts, w in self.items:
            coords = [(round(s * x), round(s * y)) for x, y in pts]
            if w:
                brush.line(coords, ink, width=max(1, round(w * s)), joint="curve")
            else:
                brush.polygon(coords, ink)
        mask = Image.new("L", out.size)
        ImageDraw.Draw(mask).ellipse(
            (0.088 * size, 0.088 * size, 0.912 * size, 0.912 * size), fill=255
        )
        out.paste(0, (0, 0, *out.size), mask.point(lambda x: 255 - x))
        return out

    def image(self, size=480, palette=BASE, clear=False, foil=False):
        side = min(2400, size * (2 if size >= 840 else 3))
        idx = np.array(self.inks(side))
        colors = np.array([ImageColor.getrgb(col) for col in palette], dtype=np.uint8)
        pix = colors[idx]
        if foil:
            y, x = np.ogrid[:side, :side]
            band = np.cos((0.74 * x + y) * (9 / side) - 1.5) ** 10
            soft = np.sin((2 * x - y) * (4.7 / side) - 0.38)
            for c in range(3):
                pix[:, :, c] = np.clip(
                    pix[:, :, c] * (0.97 + 0.09 * soft)
                    + band * np.where(idx % 2 == 1, [30, 53, 54][c], 21.0),
                    0,
                    255,
                )
        scene = Image.fromarray(pix)
        if clear:
            scene.putalpha(Image.fromarray((idx > 0).astype(np.uint8) * 255))
        return scene.resize((size, size), Image.Resampling.LANCZOS)

    def svg(self, title, palette=BASE, clear=False):
        header = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000" role="img">'
        nodes = [
            header,
            "<title>" + escape(title) + "</title>",
            '<defs><clipPath id="cut"><circle cx="500" cy="500" r="412"/></clipPath></defs>',
        ]
        if not clear:
            nodes.append(f'<rect width="1000" height="1000" fill="{palette[0]}"/>')
        nodes.append('<g clip-path="url(#cut)" stroke-linejoin="round">')
        # When clear, punch ground-colored relief cuts out of accumulated shapes.
        if clear and any(i == 0 for i, _, _ in self.items):
            raise ValueError("含底色遮挡的构图请导出有底色的 SVG，透明图请用 PNG")
        for ink, pts, w in self.items:
            xy = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
            if not w:
                nodes.append(f'<polygon fill="{palette[ink]}" points="{xy}"/>')
            else:
                nodes.append(
                    f'<polyline fill="none" stroke="{palette[ink]}" stroke-width="{w:.2f}" points="{xy}"/>'
                )
        return "\n".join(nodes + ["</g></svg>"])
