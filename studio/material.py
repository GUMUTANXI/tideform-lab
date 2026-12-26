"""Small, deterministic look development renderer. No photographic assets."""

from functools import lru_cache

import numpy as np
from PIL import Image, ImageColor, ImageFilter

from .motifs import panel
from .paths import BASE

PALETTES = {
    "lagoon": ("湾青", BASE),
    "persimmon": ("丹柿", ["#5f201c", "#ed9a58", "#d24e25", "#ffdc8a", "#a53929", "#fff1c5"]),
    "iris": ("雾蓝", ["#1b244b", "#a5c6fd", "#d5b3ec", "#e5e8fe", "#546bb2", "#f6fcff"]),
    "sand": ("沙汀", ["#f2e5c8", "#b07038", "#447574", "#884a32", "#9abad0", "#8c271b"]),
    "ink": ("烟墨", ["#242321", "#deab5c", "#c8c3ac", "#ffdf98", "#706f60", "#fffcec"]),
    "chestnut": ("漆栗", ["#51271a", "#d09052", "#b97342", "#f7c780", "#834122", "#ffda92"]),
}


def design_grid(kind, v):
    """Indicative scales, never inferred measurements of raw materials."""
    if kind == "jewelry":
        return dict(
            length_mm=round(24 + v["spread"] * 12, 1),
            wall_mm=1.2,
            prong_mm=0.6,
            stone_mm=round(1.6 + v["pupil"] * 2.7, 1),
            line_mm=round(0.15 + v["thick"] * 0.46, 2),
            depth_mm=round(0.08 + v["edge"] * 0.20, 2),
        )
    return dict(
        width_mm=round(151 + v["spread"] * 135, 1),
        panel_mm=20,
        tenon_mm=8,
        moisture_pct=10,
        line_mm=round(1.2 + v["thick"] * 2.9, 1),
        depth_mm=round(2 + v["edge"] * 4, 1),
    )


def unit(y):
    return np.clip(y, 0, 1)


def soft(z, width):
    return unit(0.5 + z / width)


def bell(d, s):
    return np.exp(-np.square(d / s))


def tint(a, color):
    return a[:, :, None] * np.array(color, dtype=np.float32)


def lacquer(u):
    """Warm polished ridges under two strip softboxes."""
    light = unit(u)
    return np.stack((59 + 299 * light, 31 + 237 * light**1.17, 10 + 192 * light**1.7), axis=2)


def normal_map(field, amount):
    dy, dx = np.gradient(field * amount)
    inv = 1 / np.sqrt(1 + dx * dx + dy * dy)
    return -dx * inv, -dy * inv, inv


def polish(nx, ny, nz, x, y):
    # Approximate a studio reflection from the front and the right.
    a = 2 * nz * nx + 0.09 * x
    b = 2 * nz * ny + 0.11 * y
    diffuse = unit(0.31 * nz - 0.19 * ny - 0.12 * nx)
    s = bell(a + 0.58 * b + 0.34, 0.18) * 0.63 + bell(b - 0.62 * a - 0.72, 0.20) * 0.43
    c = bell(a + 0.58 * b - 0.08, 0.06) * 0.40 + bell(b - 0.3 * a + 0.59, 0.035) * 0.30
    return unit(0.12 + diffuse + s + c + 0.11 * np.sin(a * 13 + b * 11))


def pigment(im, mask, overlay):
    im += mask[:, :, None] * (overlay - im)


def blurred(img, sigma):
    im = Image.fromarray(np.uint8(unit(img) * 255))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(sigma)), dtype=np.float32) / 255


def warp(uv):
    return np.sqrt(uv[0] * uv[0] + uv[1] * uv[1])


def sheet(x, y, d, grain):
    a = 1.0 - 0.09 * x - 0.058 * y - 0.037 * d
    a = a + 0.06 * np.sin(0.66 * x - 1.6 * y + 1.5) + 0.036 * np.cos(2.7 * y + x)
    a = a - 0.13 * bell(y - 0.59 * x + 1.35, 0.12) - 0.079 * bell(y - 0.59 * x + 1.62, 0.09)
    return tint(a + grain * 0.014, [225, 210, 182])


def timber(x, y, grain):
    t = 2.5 * x + 0.175 * np.sin(y * 2.35) + 0.27 * np.sin(8 * x + 0.14 * y)
    t += 0.032 * np.sin(x * 14 - 3 * y) + 0.03 * np.sin(x * 18 + 4 * y) + grain * 0.008
    b = (
        0.96
        + 0.02 * np.sin(t * 96)
        + 0.07 * np.cos(t * 18)
        + 0.08 * np.sin(t * 3.8)
        + 0.02 * np.cos(t * 60)
    )
    b += 0.05 * np.sin(320 * x + 0.12 * y) + grain * 0.052
    return b


def bezel(x, y, d, grain, n):
    # Projected relief of the case, rolled edge and milgrain border.
    h = 0.054 * soft(1 - d, 0.009) + 0.033 * bell(d - 0.971, 0.025) + 0.01 * bell(d - 0.921, 0.009)
    h += 0.00017 * (grain + 0.2) * bell(d - 0.95, 0.047)
    theta = np.arctan2(x, y)
    h += 0.008 * bell(d - 0.944, 0.01) * (0.5 + 0.5 * np.cos(125 * theta))
    normal = normal_map(h, n / 3.08)
    a = polish(*normal, x, y) * (0.92 + 0.16 * np.sin(5 * theta))
    a += 0.28 * bell(d - 0.998, 0.004) + 0.43 * bell(d - 0.903, 0.006)
    return lacquer(a)


def chain(im, x, y, grain, n):
    # Alternating elliptical links following a suspended curve. Cast shadows
    # below the links, then the upper suspension loop and the fluted bail.
    def link(u, v):
        return np.abs(warp((u, v)) - 0.098)

    path = y + 1.045 + 0.72 * x * x + 0.12 * x
    frac = (x + x**3 * 0.28 + 0.06 * x * x) * 8.6
    along = frac - np.rint(frac)
    call = np.rint(frac) % 2 != 0

    d = warp((along * 0.033, path / (1.25 + x * x) * np.where(call, 0.72, 1.55)))
    silhouette = unit(1 - np.abs(d - 0.016) / 0.007)
    angle = np.arctan2(along * 0.023, path + 0.001)
    gold = unit(
        0.17 + 0.78 * silhouette + 0.25 * np.cos(angle * 3 - x * 13) + 0.12 * np.sin(angle * 2)
    )
    m = soft(0.008 - abs(d - 0.017), 3.2 / n)
    shadow = np.roll(blurred(m, 1 + n * 0.003), [round(0.009 * n), round(0.004 * n)], axis=(0, 1))
    im *= 1 - 0.62 * shadow[:, :, None]
    pigment(im, m, lacquer(gold))
    u = x + 0.003
    v = (y + 1.055) * 0.72
    k = link(u, v)
    pearl = warp((x, (y + 1.063) * 0.96))
    m = soft(0.038 - k, 4 / n)
    pigment(
        im, m, lacquer(0.15 + 0.83 * bell(k + 0.009, 0.031) + 0.19 * np.cos(np.arctan2(u, v) * 6))
    )
    profile = 0.072 + 0.027 * bell(y + 1.135, 0.036) + 0.01 * bell(y + 1.01, 0.04)
    bar = soft(profile - np.abs(u), 4 / n) * soft(0.123 - np.abs(y + 1.075), 4 / n)
    a = 0.30 + 0.49 * bell(u + 0.036, 0.019) + 0.40 * bell(u - 0.061, 0.011)
    a += 0.13 * np.cos(126 * u) + 0.26 * bell(np.abs(y + 1.075) - 0.108, 0.006)
    pigment(im, bar, lacquer(a))
    # Faceted accent set in the bail.
    m = soft(0.052 - pearl, 4 / n)
    angle = np.arctan2(x, y + 1.063)
    j = 0.30 + 0.68 * np.cos(np.floor(4 * angle / np.pi) * 0.81 + pearl * 37) ** 2 + 0.015 * grain
    pigment(im, m, tint(j, [207, 255, 229]))


@lru_cache(maxsize=4)
def plane(side, kind):
    ya, xa = np.mgrid[:side, :side].astype(np.float32)
    wood = kind == "wood"
    z = 3.13 if not wood else 2.77
    x = (xa / side - 0.5) * z
    y = (ya / side - (0.57 if not wood else 0.506)) * z
    d = warp((x, y))
    fiber = np.random.default_rng(914).standard_normal(d.shape, dtype=np.float32)
    im = sheet(x, y, d, fiber)
    if wood:

        def dist(a, b):
            return np.power(a**22 + b**22, 1 / 22)

        alt = dist(x - 0.066, y - 0.09)
        mask = dist(x, y)
        im *= (
            1
            - 0.44 * soft(1.099 - alt, 0.24)[:, :, None]
            - 0.32 * soft(1.08 - alt, 0.10)[:, :, None]
        )
        pigment(im, soft(1.075 - alt, 4 / side), tint(timber(x, y, fiber), [61, 32, 18]))
        grain = timber(x, y, fiber)
        edge = (
            0.90
            + 0.28 * bell(mask - 1.043, 0.017)
            - 0.59 * bell(mask - 0.991, 0.012)
            + 0.13 * np.sin(y - x)
        )
        board = tint(grain * edge, [141, 76, 44])
        pigment(im, soft(1.076 - mask, 4 / side), board)
        for i, h in enumerate([0.919, 0.94, 0.955]):
            pigment(
                im,
                soft(0.004 - abs(d - h), 3 / side),
                tint(grain, [78, 36, 19] if i != 1 else [197, 119, 61]),
            )
        radius = 0.906
    else:
        chain(im, x, y, fiber, side)
        shadow = warp((x - 0.059, y - 0.121))
        im *= (
            1
            - 0.30 * soft(1.04 - shadow, 0.43)[:, :, None]
            - 0.28 * soft(0.99 - shadow, 0.18)[:, :, None]
        )
        alt = warp((x - 0.009, y - 0.044))
        pigment(
            im,
            soft(1.0 - alt, 4 / side),
            lacquer(0.16 + 0.24 * np.sin(x * 9) ** 2 + 0.22 * bell(alt - 0.99, 0.005)),
        )
        pigment(im, soft(1.0 - d, 4 / side), bezel(x, y, d, fiber, side))
        radius = 0.902
    return x, y, d, fiber, im, radius


def still(recipe, colors, kind, size=760):
    n = int(size * 1.22)
    x, y, d, fiber, base, r = plane(n, kind)
    scene = base.copy()
    source = np.asarray(panel(recipe).inks(n * 2))
    hi = tuple(np.int32(unit(0.5 + k * 0.412 / r) * (2 * n - 1)) for k in (y, x))
    idx = source[hi]
    coverage = np.float32(idx != 0)
    z = blurred(coverage, max(0.7, n * 0.00125))
    norm = normal_map(z, n * 0.0038)
    tones = np.array([ImageColor.getrgb(c) for c in colors], np.float32)
    if kind == "wood":
        wood = timber(x, y, fiber)
        field = tint(wood, [105, 53, 27])
        grain = tint(wood, [1, 1, 1])
        face = tones[idx] * grain
        body = tint(wood, [187, 112, 61])
        color = 0.58 * body + 0.42 * face
        pigment(field, z, color)
        shade = unit(0.64 - 0.32 * norm[1] - 0.29 * norm[0] + 0.045 * np.cos(x * 4))
        field *= 0.44 + 0.83 * shade[:, :, None]
    else:
        face = tones[idx]
        foil = norm[0] * -0.34 + norm[1] * -0.25 + norm[2] * 0.4 + 0.55
        field = face * foil[:, :, None]
        gleam = bell(x + 0.73 * y + 0.57, 0.35) * 0.36 + bell(x + 0.74 * y - 0.87, 0.19) * 0.35
        glint = bell(x - 0.74 * y - 0.42, 0.48) * 0.14
        field += tint(gleam + glint, [77, 86, 80])
        field += tint(fiber * 0.014, [214, 172, 118])
        field += tint(z * polish(*norm, x, y), [65, 49, 47])
        field *= unit(1.24 - 0.30 * d - 0.4 * bell(d - r - 0.01, 0.025))[:, :, None]
    pigment(scene, soft(r - d, 4 / n), field)
    return Image.fromarray(np.uint8(np.clip(scene, 0, 255))).resize(
        (size, size), Image.Resampling.LANCZOS
    )
