"""Offline catalogue stills. Surface geometry and yarns are built in pixel units.

Run from the repository root with python3 -B -m scripts.industry_art.
No bitmap inputs, external fonts, training data, network access or extra packages.
"""

from math import cos, pi, sin, tau
from pathlib import Path

import numpy as np
from PIL import Image

from studio.material import bell, blurred, normal_map, pigment, sheet, soft, tint, unit

SIZE = 760
AA = 2
DEST = Path(__file__).resolve().parents[1] / "web" / "img"


def grid():
    a = (np.arange(SIZE * AA, dtype=np.float32) + 0.5) / AA
    return np.meshgrid(a, a)


def turn(x, y, angle):
    """Inverse in-plane rotation, clockwise angles in screen space."""
    return cos(angle) * x + sin(angle) * y, cos(angle) * y - sin(angle) * x


def box(u, v, a, b, r):
    """Rounded rectangle, positive on the inside."""
    x, y = abs(u) - a + r, abs(v) - b + r
    return (
        r - np.sqrt(np.maximum(x, 0) ** 2 + np.maximum(y, 0) ** 2) - np.minimum(np.maximum(x, y), 0)
    )


def norm(x, y):
    return np.sqrt(x * x + y * y)


def mask(d):
    return soft(d, 1.25 / AA)


def noise(rng, field, size=1):
    """Seeded grain or a smooth random field with a given correlation length."""
    if size == 1:
        return rng.standard_normal(field.shape, dtype=np.float32)
    h, w = field.shape
    scale = AA * size
    data = rng.standard_normal((int(h / scale) + 1, int(w / scale) + 1), dtype=np.float32)
    return np.asarray(Image.fromarray(data).resize((w, h), Image.Resampling.BICUBIC))


def paper(x, y, rng):
    u, v = (x - 380) / 257, (y - 380) / 257
    return sheet(u, v, norm(u, v), noise(rng, x))


def blend(amount, base, top):
    a = np.asarray(base, np.float32)
    return a + amount[..., None] * (np.asarray(top, np.float32) - a)


def shadow(scene, coverage, strength, dx, dy, blur):
    dx, dy = round(dx * AA), round(dy * AA)
    shade = np.roll(blurred(coverage, blur * AA), (dy, dx), axis=(0, 1))
    if dx > 0:
        shade[:, :dx] = 0
    if dy > 0:
        shade[:dy] = 0
    if dy < 0:
        shade[dy:] = 0
    scene *= 1 - tint(shade * strength, [1, 1.02, 1.04])


def light(h, amount=1):
    nx, ny, nz = normal_map(h, AA * amount)
    return 0.47 + 0.55 * nz - 0.42 * nx - 0.51 * ny


def fractional(x):
    return x - np.floor(x + 0.5)


def woven(u, v, grain):
    """Crossing warp and weft, with alternating over/under at each intersection."""
    x, y = fractional(u), fractional(v)
    sx, sy = np.cos(pi * x), np.cos(pi * y)
    level = np.cos(pi * u) * np.cos(pi * v)
    a, b = sx + 0.61 * level, sy - 0.61 * level
    across = np.where(a > b, x, y)
    along = np.where(a > b, v, u)
    strand = np.maximum(a, b)
    fiber = np.cos(tau * (across * 3.4 + along * 0.22 + 0.05 * grain))
    fiber += 0.6 * np.cos(tau * (across * 6.7 - along * 0.09))
    return strand, fiber


def plait(r, angle, center, width, turns, hand):
    """Twisting strands closing the cut edge of the mat."""
    cross = (r - center) / width
    t = angle * turns / tau + hand * cross * 0.45
    ridge = np.cos(pi * fractional(t))
    height = np.sqrt(unit(1 - cross**2)) * (width * 0.63 + 1.6 * ridge)
    fiber = 0.055 * np.cos(5 * tau * t + 0.85 * cross) + 0.03 * np.sin(7 * tau * t)
    return height, ridge * 0.25 + 0.79 + fiber


def coaster(scene, x, y, rng, cx, cy, angle, reverse):
    u, v = turn(x - cx, (y - cy) / 0.91, angle)
    u += 1.2 * noise(rng, u, 41) + 0.22 * noise(rng, u, 5)
    v += 1.2 * noise(rng, v, 41) + 0.22 * noise(rng, v, 5)
    grain = noise(rng, u)
    r, theta = norm(u, v), np.arctan2(v, u)
    edge = 233 + 0.8 * np.cos(theta * 124 + 1.2) - r + 0.32 * grain
    for amount, dx, dy, blur in [(0.34, 11, 21, 17), (0.43, 4, 14, 6), (0.30, 2, 9, 2)]:
        shadow(scene, mask(edge), amount, dx, dy, blur)
    flax, clay = [239, 198, 131], [167, 65, 35]
    ground, petal = (clay, flax) if reverse else (flax, clay)
    # Thickness is a second pass of the outside cord, with occlusion below it.
    _, rope = plait(r, theta, 224, 9, 124, 1)
    foot = tint((0.67 + 0.13 * np.cos(theta * 3)) * rope + 0.055 * grain, clay)
    coverage = mask(edge)
    for j in range(10, 0, -1):
        pigment(scene, np.roll(coverage, (j * AA, j), (0, 1)), np.roll(foot, (j * AA, j), (0, 1)))
    span = 5.5
    s, t = u / span, v / span
    strand, fiber = woven(s, t, grain)
    # Evaluate the jacquard at yarn intersections, so its edges follow the weave.
    sx, sy = np.round(s) * span, np.round(t) * span
    rho, a = norm(sx, sy), np.arctan2(sy, sx)
    sector = fractional(a * 8 / tau) * 2
    length = unit((rho - 26) / 154)
    leaf = 0.84 * unit(np.sin(pi * length**0.64)) ** 0.78
    face = (abs(sector) < leaf) & (rho > 26) & (rho < 180)
    vein = (abs(sector) < 0.15) & (rho > 53) & (rho < 124)
    bud = abs(sector) > 0.99 - 0.28 * unit(1 - abs(rho - 153) / 26)
    design = (face & ~vein) | bud | (rho < 18) | (abs(rho - 32) < 4) | (abs(rho - 190) < 4)
    field = blend(design, ground, petal)
    height = strand * 1.6 + 0.12 * fiber
    shade = (0.66 + 0.24 * strand + 0.051 * fiber + 0.065 * grain) * light(height, 0.72)
    shade *= 1 - 0.27 * bell(r - 202, 5) + 0.033 * noise(rng, u, 22)
    field *= shade[..., None]
    # Concentric braided binding. Each cord has a different direction of twist.
    for center, width, n, thread, hand in [
        (205, 6, 159, clay, -1),
        (214, 6, 159, flax, 1),
        (224, 10, 124, clay, -1),
    ]:
        h, value = plait(r, theta, center, width, n, hand)
        shade = light(h, 0.64) * (value + 0.05 * grain) * (0.70 + 0.3 * unit(h * 0.45))
        pigment(field, mask(width - abs(r - center)), tint(shade, thread))
    pigment(scene, coverage, field)


def heritage():
    rng = np.random.default_rng(305)
    x, y = grid()
    scene = paper(x, y, rng)
    coaster(scene, x, y, rng, 290, 274, -0.28, False)
    coaster(scene, x, y, rng, 455, 457, 0.14, True)
    return scene


def render(make):
    scene = Image.fromarray(np.uint8(np.clip(make(), 0, 255)))
    return scene.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def serpentine(x, y, rng):
    """Honed green stone with banded mineral inclusions and a salt-and-pepper grain."""
    grain = noise(rng, x)
    mineral = noise(rng, x, 38) + 0.55 * noise(rng, x, 15) + 0.32 * noise(rng, x, 4)
    fold = y - 0.61 * x + 18 * mineral + 0.7 * grain
    cut = np.sin(0.019 * fold + noise(rng, x, 67))
    vein = bell(cut, 0.036) + 0.18 * bell(cut, 0.26)
    value = 0.95 + 0.066 * mineral + 0.071 * grain + 0.065 * noise(rng, x, 2)
    base = tint(value, [74, 90, 87])
    base += tint(vein, [32, 31, 26]) + tint(unit(3 * (grain - 2.12)), [46, 43, 33])
    return base, grain


def incisions(u, v):
    """A halo rises above two banks of hand-drawn parallel currents."""
    # Signed distance bands approximate a V-cut with a softened point.
    cut = np.zeros_like(u)

    def line(dist, half_width):
        np.maximum(cut, unit(1 - abs(dist) / half_width) * half_width, out=cut)

    arch = norm(u, np.minimum(v, 0))
    line(np.maximum(arch - 195, v - 216), 3.2)
    line(np.maximum(arch - 185, v - 206), 1.65)
    a, b = u - 46, v + 65
    disk = norm(a, b)
    theta = np.arctan2(b, a)
    line(disk - 70, 4)
    line(disk - 61, 1.7)
    for j in range(5):
        line(np.maximum(abs(b - 13 * j + 24), disk - 53), 2.15)
    # Discrete chisel strokes around the sun.
    rays = abs(fractional(theta * 36 / tau)) * tau * disk / 36
    end_radius = 93 + 10 * np.cos(12 * theta)
    line(np.maximum(rays, np.maximum(80 - disk, disk - end_radius)), 2.2)
    # Long contours change amplitude and phase as they approach the foot.
    for j in range(11):
        t = j / 10
        slope = 0.62 - 0.61 * t
        phase = 0.020 * u - 2.06 * t
        wave = 62 + 116 * t + (23 - 14 * t) * np.sin(phase) + slope * (u + 14) * 0.28
        deriv = (23 - 14 * t) * 0.020 * np.cos(phase) + slope * 0.28
        d = (v - wave) / np.sqrt(1 + deriv * deriv)
        line(np.maximum(abs(d), abs(u) - 173), 3.6 if j % 3 == 0 else 2.2)
        if j == 0:
            first = wave
    for j in range(8):
        x = u + 109
        rise = -21 + j * 12 + 41 * (1 - np.cos(0.020 * x))
        d = (v - rise) / np.sqrt(1 + (0.82 * np.sin(0.020 * x)) ** 2)
        line(np.maximum.reduce([abs(d), abs(u) - 173, v - first + 13, 112 - disk]), 2.6)
    return cut


def carving():
    rng = np.random.default_rng(1804)
    x, y = grid()
    scene = paper(x, y, rng)
    stone, grain = serpentine(x, y, rng)
    # A shallow oblique view shows the back edge and the support ledge.
    u = x - 333
    v = y - 336 - 0.091 * u
    side = norm(u, np.minimum(v, 0))
    edge = np.minimum(221 - side, 244 - v)
    slab = np.minimum(221 - norm(u - 52, np.minimum(v + 32, 0)), 244 - v - 32)
    stand = box(x - 333, v - 281, 264, 25, 5)
    shadow(scene, mask(slab), 0.29, 46, 21, 34)
    shadow(scene, mask(edge), 0.31, 31, 50, 33)
    shadow(scene, mask(stand), 0.51, 18, 14, 13)
    shadow(scene, mask(stand), 0.43, 4, 6, 4)
    # The projecting plinth has a stepped bevel and matte black finish.
    end = unit((x - 592) / 101)
    top = np.minimum.reduce(
        [x - 69 + 1.62 * (v - 256), 597 - x - 1.62 * (v - 256), 256 - v, v - 194]
    )
    block = box(x - 333 - 101 * end, v - 281 + 62 * end, 264, 25, 5)
    end_cap = np.minimum.reduce([x - 592, 693 - x, 25 - abs(v - 281 + 62 * end)])
    block = np.maximum(block, end_cap)
    base = stone * 0.51 + 8
    bevel = bell(block - 3, 1.8) * 0.43 - bell(block - 10, 2) * 0.28
    pigment(scene, mask(block), base * (0.78 - 0.23 * unit(25 * end) + bevel)[..., None])
    pigment(scene, mask(top), base * (1.49 - 0.12 * end)[..., None])
    shadow(scene, mask(edge), 0.64, 17, 4, 8)
    # Extrude the arch toward its back plane, bounded by the two tangents.
    t = unit((52 * u - 32 * v) / (52**2 + 32**2))
    t = np.where(v > 0, unit((u - 220) / 52), t)
    body = np.maximum(
        slab, np.minimum(221 - norm(u - 52 * t, np.minimum(v + 32 * t, 0)), 244 - v - 32 * t)
    )
    depth = np.maximum(body, edge)
    side_tone = 0.62 + 0.76 * unit(-v / 140) - 0.11 * bell(depth, 5)
    pigment(scene, mask(depth), stone * side_tone[..., None])
    grooves = incisions(u, v)
    profile = 8 * unit(edge / 10) - grooves * 1.5
    profile -= 1.82 * bell(edge - 16, 1.7)
    profile += 0.05 * grain
    diffuse = light(profile)
    surface = stone * (1.08 + 0.09 * bell(u + v + 180, 97))[..., None]
    surface += tint(unit(grooves * 0.85), [31, 32, 29])
    surface += tint(bell(edge - 10, 1.1), [24, 23, 22])
    # Unpolished furrows are paler at the walls and dark at their junction.
    surface *= (diffuse * (1 - 0.42 * unit(grooves - 1.3)) * (1 - 0.28 * bell(v - 244, 6)))[
        ..., None
    ]
    pigment(scene, mask(edge), surface)
    return scene


def canvas(u, v, grain):
    """A closely spaced two-ply twill with fine slubs in the weft."""
    a, b = u / 2.65, v / 2.9
    weave = 0.5 + 0.5 * np.cos(tau * (a - b) / 3)
    warp = np.cos(tau * a + 0.16 * np.sin(tau * b / 3))
    weft = np.cos(tau * b + 0.2 * np.sin(tau * a / 3))
    return 1 + 0.16 * (weave * warp + (1 - weave) * weft) + 0.07 * grain + 0.05 * warp * weft


def brass(scene, d, u, v):
    """Rolled brass hardware with a pair of strip reflections."""
    h = np.sqrt(unit(d / 2.2))
    nx, ny, _ = normal_map(h, 3 * AA)
    a = 0.43 + 0.018 * u + 0.031 * v + 0.49 * nx + 0.64 * ny
    glow = 0.43 + 0.37 * np.cos(a * 4) + 0.24 * bell(fractional(a), 0.15)
    glow += 0.53 * bell(d - 1.7, 0.8) - 0.22 * bell(d, 0.52)
    pigment(scene, mask(d), tint(glow, [183, 158, 122]) + [79, 43, 15])


def stitch(scene, u, d, color=(241, 213, 161), length=7.2):
    """A run of thread with two punch holes at the ends of each stitch."""
    x = length * fractional(u / length)
    seam = norm(np.maximum(abs(x) - length * 0.26, 0), d)
    scene *= (1 - 0.39 * bell(seam, 1.66))[..., None]
    pigment(scene, mask(0.82 - seam), tint(1 - 0.2 * d, color))


def pencil(scene, u, v, color):
    """Blank hexagonal pencil, including its rolled metal ferrule."""
    d = box(u, v - 112, 13.2, 112, 3.2)
    shadow(scene, mask(d), 0.51, 6, 6, 4)
    facets = 0.88 - 0.17 * np.tanh((u - 6) * 1.3) - 0.14 * np.tanh((u + 6) * 1.3)
    body = tint(facets, color)
    pigment(body, mask(15 - v), tint(0.86 - 0.23 * u / 13 + 0.11 * bell(u + 5, 5), [202, 116, 92]))
    metal = 0.65 + 0.6 * bell(u + 5, 4.2) - 0.28 * bell(u - 6, 3.7) + 0.32 * bell(u - 11, 1.6)
    metal *= 1 + 0.20 * np.cos(v * 2.4) * unit((abs(v - 30) - 5) / 3)
    pigment(body, mask(16 - abs(v - 30)), tint(metal, [217, 189, 134]))
    pigment(scene, mask(d), body)


def slider(scene, u, v):
    """Zip carriage and hinged leather pull with a brass fastening stud."""
    shell = box(u, v, 24, 14, 7)
    shadow(scene, mask(shell), 0.65, 4, 5, 4)
    brass(scene, shell, u, v)
    brass(scene, box(u - 1, v, 16, 8, 5), u, v)
    a, b = turn(u, v, 0.096)
    link = 3.8 - abs(box(a, b - 16, 12, 21, 8))
    shadow(scene, mask(link), 0.52, 4, 4, 3)
    brass(scene, link, a, b)
    strap = box(a, b - 79, 16, 46, 10)
    shadow(scene, mask(strap), 0.55, 7, 8, 5)
    saddle = 1 + 0.25 * bell(b - 38, 5) + 0.14 * bell(strap - 3, 2) - 0.41 * bell(strap, 2)
    pigment(scene, mask(strap), tint(saddle, [168, 82, 37]))
    brass(scene, 5.2 - norm(a, b - 51), a, b)


def wellness():
    rng = np.random.default_rng(314)
    x, y = grid()
    scene = paper(x, y, rng)
    u, v = turn(x - 368, y - 370, -0.194)
    grain = noise(rng, u)
    u += 1.2 * noise(rng, u, 55) + 0.22 * noise(rng, u, 9)
    v += 1.3 * noise(rng, v, 50) + 0.2 * noise(rng, v, 11)
    rim = box(u, v, 279, 209, 34) + 0.2 * grain
    web = box(u - 302, v + 134, 35, 26, 6)
    # A folded webbing loop lies underneath the piped case.
    for amount, dx, dy, blur in [(0.4, 16, 27, 22), (0.42, 7, 14, 8), (0.34, 2, 9, 3)]:
        shadow(scene, mask(np.maximum(rim, web)), amount, dx, dy, blur)
    cloth = canvas(u, v, grain)
    tab = cloth * (0.91 + 0.12 * np.cos(u * 0.79) - 0.45 * bell(u - 279, 21))
    pigment(scene, mask(web), tint(tab, [193, 103, 45]))
    stitch(scene, v, np.maximum(abs(u - 322), abs(v + 134) - 19), length=7)
    edge = mask(rim)
    for i in range(13, 0, -2):
        under = np.roll(edge, (AA * i, i), (0, 1))
        pigment(scene, under, tint((0.65 + 0.16 * np.cos(v * 0.82)) * cloth, [25, 62, 64]))
    panel = scene.copy()
    folds = 1.9 * noise(rng, u, 43) + 0.19 * noise(rng, u, 7)
    folds += (
        1.8 * np.sin(0.18 * v + 0.096 * u + 0.75 * noise(rng, u, 20))
        + 1.8 * np.sin(0.112 * v - 0.08 * u + 0.4)
    ) * bell(rim - 31, 27)
    h = 14 * np.sqrt(unit(rim / 32)) + folds
    h -= 3.9 * bell(rim - 10, 3)
    h += 2.1 * bell(rim - 5, 2)
    shade = cloth * light(h, 0.63) * (1 - 0.26 * bell(rim - 10, 3))
    pigment(panel, edge, tint(shade, [26, 90, 92]))
    # Zipper channel and interleaving teeth on the two tapes.
    zip_y = v + 139 + 2 * np.cos(u * 0.012)
    band = abs(zip_y)
    pigment(panel, mask(25 - band), tint(cloth * (0.74 + 0.19 * bell(band - 19, 4)), [20, 55, 58]))
    pigment(panel, mask(7 - band), [14, 28, 26])
    tooth = 2.1 - abs(6 * fractional((u + 1.45 * np.sign(zip_y)) / 6))
    tooth = np.minimum(tooth, 3.6 - abs(band - 3.55))
    brass(panel, tooth, u, zip_y)
    stitch(panel, u, band - 20, [102, 164, 156])
    for side in (-1, 1):
        stop = box(u - 269 * side, zip_y, 16, 25, 6)
        pigment(panel, mask(stop), tint(shade, [21, 64, 65]))
    slider(panel, u + 219, zip_y)
    # A plain notebook and two unmarked pencils show the pocket clearances.
    a, b = turn(u + 88, v - 59, -0.073)
    book = box(a, b, 103, 139, 11)
    shadow(panel, mask(book), 0.52, 8, 7, 6)
    pigment(panel, mask(book), tint(1 + 0.025 * grain, [115, 44, 28]))
    pigment(
        panel, mask(box(a + 1, b + 3, 101, 138, 9)), tint(1 + 0.03 * np.cos(3 * v), [226, 199, 155])
    )
    cover = box(a + 3, b + 7, 101, 137, 10)
    leather = (
        1
        + 0.028 * grain
        - 0.26 * bell(a + 91, 1.6)
        + 0.18 * bell(a + 97, 3)
        + 0.11 * bell(cover - 2, 1.6)
    )
    pigment(panel, mask(cover), tint(leather, [182, 79, 46]))
    pigment(panel, mask(np.minimum(7 - abs(a - 67), cover + 2)), tint(cloth, [117, 41, 31]))
    pencil(panel, *turn(u - 75, v + 85, 0.063), [241, 172, 61])
    pencil(panel, *turn(u - 129, v + 67, -0.035), [240, 222, 179])
    # A single canvas front is gathered into three pockets by recessed seams.
    divider = np.minimum(abs(u - 36), abs(u - 166))
    lip = v + 8 - 6 * bell(u + 120, 82) - 4 * bell(u - 106, 41)
    ridge = unit(lip / 20)
    height = h + 4.7 * bell(lip - 6, 5) - 2.4 * bell(lip - 21, 3.4)
    height -= 8.2 * bell(divider, 7) + 3.9 * bell(divider - 6, 3)
    height += 8 * bell(divider - 26, 19) * ridge + 3 * bell(u - 104, 36)
    shade = light(height, 0.69) * cloth * (1 - 0.24 * bell(divider, 11) - 0.25 * bell(lip - 21, 4))
    pockets = tint(shade, [209, 178, 129])
    pigment(pockets, mask(17 - lip), tint(shade, [216, 147, 72]))
    stitch(pockets, u, lip - 11)
    stitch(pockets, v, divider - 3.5)
    shadow(panel, mask(lip), 0.52, 2, -6, 6)
    pigment(panel, mask(lip), pockets)
    # Raised binding and a close line of saddle stitches around the perimeter.
    pigment(panel, mask(14 - rim), tint(shade, [24, 74, 73]))
    stitch(panel, u + v, rim - 18, [226, 196, 142])
    pigment(scene, edge, panel)
    return scene


def knit(u, v, grain):
    """Slanted loops on alternating sides of each rib."""
    rib = fractional(u)
    loop = np.cos(tau * (v + 0.93 * abs(rib)))
    pair = np.cos(2 * tau * rib)
    value = 1 - 0.12 * pair + 0.19 * loop - 0.23 * bell(rib, 0.098)
    value += 0.12 * np.cos(2 * tau * (v + 0.89 * abs(rib))) + 0.08 * grain
    return value


def laces(scene, u, v):
    """Crossed flat cotton laces through two converging rows of eyelets."""
    # Only evaluate the relatively small lace bed.
    iy, ix = np.nonzero((abs(u) < 85) & (abs(v + 48) < 109))
    crop = np.s_[iy.min() : iy.max() + 1, ix.min() : ix.max() + 1]
    patch, x, y = scene[crop], u[crop], v[crop]
    row = np.clip(np.round((y + 111) / 27), 0, 4)
    hole = norm(abs(x) - 40 - 3 * row, y + 111 - 27 * row)
    eyelet = 8.8 - hole
    patch *= (1 - 0.29 * bell(eyelet, 2.3))[..., None]
    brass(patch, eyelet, x, y)
    pigment(patch, mask(5.9 - hole), [19, 32, 28])

    def draw_lace(a, b, c, d):
        t = unit(((x - a) * (c - a) + (y - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2))
        bend = 3 * np.sin(pi * t)
        cross = y - b - t * (d - b) - bend
        distance = norm(x - a - t * (c - a), cross)
        edge = 5.55 - distance
        shadow(patch, mask(edge), 0.58, 2, 4, 2)
        shade = 0.72 + 0.36 * np.sqrt(unit(edge / 4)) - 0.19 * bell(edge, 1)
        shade += 0.08 * np.sin(tau * (t * 38 + abs(cross) * 0.38)) + 0.07 * np.cos(cross * 3.7)
        shade -= 0.27 * bell(abs(t - 0.5) - 0.5, 0.064)
        pigment(patch, mask(edge), tint(shade, [239, 225, 188]))

    draw_lace(-40, -111, 40, -111)
    for i in range(4):
        y0, side = -111 + 27 * i, 40 + 3 * i
        draw_lace(-side, y0, side + 3, y0 + 27)
        draw_lace(side, y0, -side - 3, y0 + 27)


def trainer(scene, x, y, rng, cx, cy, angle, handed):
    # Bound each last plus its penumbra, keeping the two views at full resolution.
    crop = np.s_[:, (cx - 215) * AA : (cx + 231) * AA]
    im = scene[crop]
    u, v = turn(x[crop] - cx, y[crop] - cy, angle)
    grain = noise(rng, u)
    # Width and medial offset follow the ball, waist, and heel of the foot.
    half = 82 + 31 * bell(v + 125, 135) - 5 * bell(v - 76, 68)
    medial = 14 * bell(v + 235, 66) - 9 * bell(v - 48, 102) + 4 * bell(v + 105, 61)
    p = u - handed * medial
    q = np.minimum(v + 143, 0) * 0.87 + np.maximum(v - 166, 0) * 0.91
    edge = half - norm(p, q)
    sole = mask(edge)
    shadow(im, sole, 0.29, 17, 25, 20)
    shadow(im, sole, 0.53, 7, 13, 7)
    shadow(im, sole, 0.39, 3, 7, 3)
    # Rubber welt, tread lugs and thin ivory piping.
    tread = 0.74 - 0.18 * np.cos(0.72 * (p + v)) + 0.024 * grain
    pigment(im, np.roll(sole, (9 * AA, 5 * AA), (0, 1)), tint(tread, [117, 82, 51]))
    sidewall = 0.96 + 0.15 * bell(edge - 5, 3.4) - 0.29 * bell(edge - 13, 3) + 0.026 * grain
    sidewall -= 0.18 * bell(edge, 1.5) + 0.15 * bell(edge - 9, 0.8)
    pigment(im, sole, tint(sidewall, [233, 218, 184]))
    # Knit coordinates compress at the sides of the domed upper.
    d = edge - 13
    a = p * (1 + 0.15 * unit(abs(p) / half) ** 3) + 0.34 * noise(rng, u, 8)
    b = v - 0.0014 * p * p + 0.28 * noise(rng, u, 9)
    fiber = knit(a / 4.25, b / 3.55, grain)
    arc = norm(a * 0.94, b + 73) - 97
    face = tint(fiber, [39, 112, 113])
    pigment(face, mask(arc - 35), tint(fiber, [20, 74, 80]))
    pigment(face, mask(11 - abs(arc - 21)), tint(fiber, [120, 179, 160]))
    pigment(face, mask(4.5 - abs(arc - 7)), tint(fiber, [236, 183, 96]))
    # Mesh vents follow the knit rather than a separate projected bitmap.
    eye = norm(5.5 * fractional(a / 5.5 + 0.5 * np.round(b / 7.2)), 7.2 * fractional(b / 7.2))
    vent = bell(eye, 1.48) * unit((-b - 132) / 10) * unit((-arc - 7) / 6)
    face *= (1 - 0.64 * vent)[..., None]
    opening = norm((p + handed * 3) * 1.04, (v - 128) * 0.56) - 53
    center = box(p, v + 36, 46 + 0.106 * (v + 36), 103, 34)
    guard = 11 - abs(center)
    pigment(face, mask(center), tint(fiber, [23, 74, 78]))
    pigment(face, mask(guard), tint(fiber, [31, 89, 90]))
    stitch(face, v + p * 0.4, guard - 3, [100, 157, 143], length=5.8)
    # Domed vamp with a hollow, ribbed collar. A deep insole shadow gives depth.
    height = 43 * np.sqrt(unit(d / (half - 13))) + 12 * bell(p, 57) * bell(v + 31, 112)
    height += 0.86 * noise(rng, d, 22) + 1.7 * bell(guard - 6, 5)
    height += 6 * bell(opening - 6, 8) - 2 * bell(opening - 20, 2)
    shade = light(height, 0.95) * (1 - 0.34 * bell(d, 7))
    collar = 0.9 + 0.13 * np.cos(np.arctan2(v - 128, p * 1.8) * 130) + 0.09 * grain
    pigment(face, mask(18 - opening), tint(collar, [24, 70, 73]))
    pigment(face, mask(1.8 - abs(opening - 16)), tint(collar, [228, 165, 78]))
    face *= shade[..., None]
    sock = (0.46 + 0.37 * unit(-opening / 25) + 0.20 * bell(v - 176, 78)) * canvas(u, v, grain)
    pigment(face, mask(-opening), tint(sock, [14, 42, 45]))
    lining = unit((-opening - 10) / 20) * unit((v - 54) / 56)
    pigment(face, mask(-opening - 10), tint((0.19 + 0.66 * lining) * fiber, [99, 132, 118]))
    pigment(im, mask(d), face)
    laces(im, p, v)
    # A folded grosgrain heel loop, stitched to the collar.
    tab = box(u, v - 244, 18, 28, 5)
    shadow(im, mask(tab), 0.48, 4, 8, 5)
    web = 1 + 0.15 * np.cos(u * 2.6) + 0.16 * bell(v - 226, 5) - 0.25 * bell(v - 249, 3)
    pigment(im, mask(tab), tint(web + 0.054 * grain, [203, 127, 52]))
    stitch(im, u, np.maximum(abs(v - 261), abs(u) - 12))


def apparel():
    rng = np.random.default_rng(822)
    x, y = grid()
    scene = paper(x, y, rng)
    trainer(scene, x, y, rng, 243, 404, -0.235, 1)
    trainer(scene, x, y, rng, 517, 334, -0.14, -1)
    return scene


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    for make in (apparel, wellness, carving, heritage):
        render(make).save(DEST / f"{make.__name__}.jpg", quality=96, subsampling=0)


if __name__ == "__main__":
    main()
