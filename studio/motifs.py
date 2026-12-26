"""Parametric coastal designs. No external corpus or raster source."""

from math import cos, pi, sin

from .latent import heading, infer
from .paths import TAU, Panel, arc, cubic, rotate

FILM = "湾灯 月亮 海浪 金边 水珠"


def rim(p, v):
    w = 2.1 + v["thick"] * 5
    p.line(0, arc(500, 500, 407, n=360), 20)
    p.line(1, arc(500, 500, 405, n=256), w)
    if v["edge"] > 0.42:
        p.line(3, arc(500, 500, 397, 184, 356), max(2, w * 0.5))
        p.line(2, arc(500, 500, 397, 7, 171), max(2, w * 0.5))
    if v["edge"] > 0.62:
        n = int(v["count"] * 16 + 14)
        for i in range(n):
            a = TAU * (i + 0.5) / n
            p.disc(3, 500 + 382 * cos(a), 500 + 382 * sin(a), 4 if i % 2 == 0 else 2.6)


def sun(p, v, x, y, r):
    p.disc(0, x, y, r + 12)
    p.line(1, arc(x, y, r + 12, n=135), 2.7 + v["thick"] * 2)
    p.disc(1, x, y, r)
    p.fill(
        3,
        cubic(
            (x - r * 0.88, y + 0.36 * r),
            (x - 1.18 * r, y - 0.5 * r),
            (x - 0.23 * r, y - 1.24 * r),
            (x + 0.52 * r, y - 0.76 * r),
            (x - 0.2 * r, y - 0.9 * r),
            (x - 0.72 * r, y - 0.33 * r),
            (x - r * 0.88, y + 0.36 * r),
        ),
    )
    if v["gold"] < 0.49:
        p.disc(0, x + 0.30 * r, y - 0.30 * r, 0.78 * r)
    for i in range(int(45 + v["count"] * 31)):
        a = i * TAU / int(45 + v["count"] * 31)
        length = 8 + (6 + cos(4 * a) * 7) * v["spark"] * (1.6 if i % 3 == 0 else 0.35)
        p.line(
            3 if i % 3 == 0 else 1,
            [(x + (r + t) * cos(a), y + (r + t) * sin(a)) for t in (19, 19 + length)],
            3,
        )


def drops(p, v, spots):
    for i, (x, y, r) in enumerate(spots[: round(len(spots) * (0.25 + 0.75 * v["spark"]))]):
        if i % 3 == 1:
            p.glint(5, x, y, r * (0.86 + v["spark"] * 0.55))
        else:
            p.disc(1 if i % 3 == 2 else 2, x, y, r * 0.42)


def tide(p, v):
    sx = 640 + (v["drift"] - 0.5) * 190
    sy = 326 - (v["lift"] - 0.5) * 62
    radius = 48 + v["pupil"] * 56
    sun(p, v, sx, sy, radius)
    # Moon trail and distant islets.
    for i in range(8):
        x = sx + 17 * cos(i * 2.1)
        y = sy + radius + 45 + 13 * i
        d = (95 - i * 7) * (0.56 + 0.4 * cos(i * 1.6) ** 2)
        p.line(3 if i < 4 else 2, [(x - d, y), (x + d, y)], 4 + i % 2)
    island = 600 + (v["spacing"] - 0.5) * 140
    for i in range(3):
        dy = 21 * i
        a = cubic(
            (island - 66, 580 + dy),
            (island + 20, 559 + dy),
            (730, 497 + dy),
            (782, 444 + dy),
            (822, 415 + dy),
            (861, 522 + dy),
            (910, 473 + dy),
        )
        p.line([2, 1, 4][i], a, 6 + 4 * (i == 2))

    # First crest. Warp a hand-authored path and its cuts with the same
    # continuous map. The crest can lean and rise without moving the moon.
    def sweep(pts):
        out = []
        for x, y in pts:
            h = max(0.0, min(1.0, (722 - y) / 438))
            x += h * ((v["tilt"] - 0.5) * 175 + (v["curl"] - 0.58) * 100)
            y += h * (0.63 - v["lift"]) * 182
            out.append((x, y))
        return out

    def stroke(ink, width, *args):
        p.line(ink, sweep(cubic(*args)), width * (0.58 + v["thick"] * 0.84))

    a = (
        (92, 508),
        (239, 490),
        (263, 210),
        (418, 278),
        (479, 305),
        (492, 350),
        (453, 407),
        (466, 361),
        (425, 340),
        (393, 363),
        (355, 390),
        (362, 471),
        (436, 526),
        (553, 614),
        (746, 488),
        (911, 596),
    )
    b = ((838, 596), (696, 710), (574, 716), (427, 724), (264, 620), (138, 677))
    p.fill(4, sweep(cubic(*a, *b)))
    p.fill(
        2,
        sweep(
            cubic(
                *a,
                (784, 552),
                (649, 666),
                (485, 600),
                (371, 555),
                (320, 378),
                (256, 450),
                (209, 503),
                (155, 544),
                (92, 541),
            )
        ),
    )
    p.fill(
        1,
        sweep(
            cubic(
                *a[:7],
                (458, 349),
                (414, 329),
                (385, 340),
                (324, 347),
                (321, 427),
                (253, 431),
                (316, 379),
                (274, 372),
                (227, 448),
                (180, 516),
                (127, 539),
                (92, 535),
            )
        ),
    )
    stroke(3, 9, *a[:7])
    stroke(3, 6, (392, 363), (355, 390), (362, 471), (436, 526), (553, 614), (746, 488), (911, 596))
    stroke(0, 9, (244, 526), (263, 510), (295, 463), (306, 417))
    stroke(3, 6, (168, 548), (215, 539), (251, 493), (282, 440))
    stroke(0, 6, (289, 525), (363, 436), (300, 357), (398, 343))
    stroke(1, 8, (306, 549), (328, 522), (311, 453), (348, 404))
    stroke(0, 6, (341, 498), (362, 558), (407, 582), (483, 604))
    stroke(3, 5, (336, 309), (373, 270), (439, 288), (458, 336))
    stroke(3, 13, (416, 331), (424, 332), (430, 338), (438, 344))
    stroke(2, 7, (178, 442), (248, 378), (233, 315), (336, 260))
    stroke(1, 5, (278, 278), (331, 221), (425, 219), (474, 281))
    stroke(3, 4, (350, 237), (386, 220), (442, 229), (473, 260))
    # Parallel tapered currents. Close the lower edge inside the round die.
    count = 3 + round(v["count"] * 3)
    w = 1 + v["thick"] * 0.49
    for i in range(count):
        t = i / (count - 1)
        y = 535 + t * 312
        amp = 78 + v["curl"] * 31 - t * 49
        bend = 81 * (0.55 + v["spread"]) - 52 * t
        off = (1.0 - t) * (v["tilt"] - 0.5) * 202 + 48 * sin(t * pi * 2)
        q = cubic(
            (66, y + 28),
            (292 + off, y - amp),
            (365 + off, y + bend + 39),
            (547 + off, y + bend),
            (703 + off, y + bend + 4),
            (783, y - 11),
            (936, y - 30),
        )
        p.fill(0, q + [(990, 981), (10, 981)])
        j = [1, 2, 3, 4, 1, 2][i] if v["gold"] >= 0.44 else [2, 4, 1, 2, 3, 4][i]
        p.fill(
            j,
            q
            + cubic(
                q[-1],
                (790, y + 6),
                (696 + off, y + bend + 54 * w),
                (547 + off, y + bend + 34 * w),
                (357 + off, y + bend + 19),
                (288 + off, y - amp + 61 * w),
                (66, y + 28),
            ),
        )
        p.line(3 if j == 1 else 2, q, 4.5)
        if v["count"] > 0.46:
            p.line(1 if j in (2, 4) else 2, [(x, y + 35 * w) for x, y in q[19:49]], 3.7)
    drops(
        p,
        v,
        [
            (460, 196, 14),
            (265, 318, 25),
            (490, 377, 17),
            (215, 389, 11),
            (527, 434, 20),
            (418, 176, 9),
            (618, 152, 9),
            (502, 236, 20),
            (268, 382, 10),
            (771, 268, 11),
            (788, 358, 18),
            (476, 462, 12),
            (246, 342, 12),
            (358, 191, 18),
            (485, 300, 7),
            (829, 391, 10),
        ],
    )


def panel(recipe):
    p = Panel()
    v = recipe["values"]
    {"tide": tide, "orbit": orbit, "arch": arch, "shell": shell, "ridge": ridge, "bloom": bloom}[
        recipe["theme"]
    ](p, v)
    rim(p, v)
    return p


def inlay():
    return panel(infer(FILM, 2026)).image(1024, clear=True, foil=True)


def bloom(p, v):
    petals = 5 + int(v["count"] * 9)
    w = 2.2 + v["thick"] * 5
    twist = heading(v["tilt"])
    for layer in range(3):
        n = petals if layer < 2 else max(4, petals // 2)
        length = (293 + 116 * v["spread"]) * (1 - layer * (0.31 - 0.124 * v["lift"]))
        breadth = length * pi / n * (1.15 - 0.6 * v["spacing"])
        for i in range(n):
            a = TAU * (i + (0.5 if layer == 1 else 0)) / n + twist
            b = breadth
            h = length
            t = (v["curl"] - 0.4) * b

            def form(pts):
                return rotate([(x, y) for x, y in pts], a)

            shape = form(
                cubic(
                    (28, 0),
                    (h * 0.54, -b * 0.31),
                    (h * 0.57, -1.39 * b),
                    (h, t),
                    (h * 0.58, 1.3 * b),
                    (h * 0.48, b * 0.48),
                    (28, 0),
                )
            )
            p.fill(0, shape)
            p.line([1, 2, 3][layer], shape, w)
            p.fill(
                [2, 1, 4][layer],
                form(
                    cubic(
                        (58, 0),
                        (h * 0.61, -0.20 * b),
                        (h * 0.77, -b * 0.75),
                        (h * 0.90, t),
                        (h * 0.78, -0.33 * b),
                        (h * 0.56, 0.1 * b),
                        (58, 0),
                    )
                ),
            )
            p.line(
                3,
                form(
                    cubic(
                        (h * 0.48, 0.20 * b),
                        (h * 0.55, 0.28 * b),
                        (h * 0.67, 0.44 * b),
                        (h * 0.82, 0.29 * b + t * 0.25),
                    )
                ),
                w * 0.6,
            )
            if layer == 0:
                x, y = form([(h * 0.82, 0.06 * b + t * 0.42)])[0]
                p.disc(3, x, y, w * 1.03)
                x, y = rotate([(h * 0.94, 0)], a + pi / n)[0]
                p.glint(1, x, y, 14 + v["spark"] * 16)
    r = 31 + v["pupil"] * 56
    p.disc(0, 500, 500, r + 20)
    p.line(1, arc(500, 500, r + 17), w)
    p.disc(1, 500, 500, r)
    p.disc(3, 500 - r * 0.26, 500 - r * 0.31, r * 0.44)
    p.disc(5, 500 - r * 0.28, 500 - r * 0.4, r * 0.17)


def orbit(p, v):
    w = 1.8 + v["thick"] * 5.4
    length = 276 + 99 * v["spread"]
    radius = 121 + 64 * v["pupil"]
    n = 4 + int(v["count"] * 4) * 2
    v0 = heading(v["tilt"])
    p.line(4, arc(500, 500, length - 40, n=230), w)
    for j in range(2 * n):
        a = pi * j / n + v0
        h = length if not j % 2 else length * (0.59 + 0.22 * v["lift"])
        b = h * pi / (2 * n) * (1.09 - 0.55 * v["spacing"])
        shape = rotate([(0, 0), (0.35 * h, -b), (h, 0), (0.35 * h, b), (0, 0)], a)
        p.fill(0, shape)
        p.fill((1 if v["gold"] > 0.47 else 2) if not j % 2 else 2, shape[:3])
        p.line(3 if j % 2 == 0 else 1, shape, w)
        p.line(1, rotate([(h * 0.36, 0), (h * 0.72, 0)], a), w * 0.66)
        if j % 2 == 1:
            p.line(3, arc(500, 500, h + 35, a * 180 / pi - 50 / n, a * 180 / pi + 50 / n), w)
            x, y = rotate([(length, 0)], a)[0]
            p.glint(5, x, y, 12 + v["spark"] * 21)
            for dy in (-25, 25):
                x, y = rotate([(length - 11, dy)], a)[0]
                p.disc(2, x, y, w * 0.93)
    p.disc(0, 500, 500, radius * 0.74)
    p.line(3, arc(500, 500, radius * 0.7), w)
    sun(p, v, 500, 500, radius * 0.45)
    for i in range(2 * n):
        a = 180 * i / n
        p.line(1 if i % 2 else 2, arc(500, 500, 373, a + 3, a + 180 / n - 3, n=16), w * 0.7)


def ridge(p, v):
    w = 2.8 + v["thick"] * 7
    sun(p, v, 486 + (v["drift"] - 0.5) * 405, 289 + (v["lift"] - 0.5) * 82, 44 + 56 * v["pupil"])
    count = int(2 + v["count"] * 4)
    for j in range(count):
        u = j / (count - 1)
        x = 494 - 151 * cos(pi * j) + (v["tilt"] - 0.5) * 173 + sin(j * 4) * 87
        y = 344 + u * 302 - (v["lift"] - 0.56) * 119
        rise = (182 - 65 * u) * (0.69 + v["lift"] * 0.53)
        offset = v["curl"] * 77
        contour = cubic(
            (x - 655, y + rise * 1.7),
            (x - 276, y + rise * 1.3),
            (x - 249, y + rise * 0.4),
            (x - 162, y + rise * 0.6),
            (x - 96, y + rise * 0.67),
            (x - 66, y + offset),
            (x, y),
            (x + 67, y - 21),
            (x + 98, y + rise * 0.7),
            (x + 179, y + rise * 0.9),
            (x + 243, y + rise * 0.89),
            (x + 381, y + rise * 1.63),
            (x + 676, y + rise * 0.86),
        )
        p.fill(0, contour + [(1200, 1350), (-200, 1350)])
        p.fill(
            [4, 2, 1][j % 3],
            contour[:63]
            + cubic(
                (x, y),
                (x - 37, y + 121),
                (x - 82, y + rise * 0.88),
                (x - 119, y + rise * 0.83),
                (x - 190, y + rise * 0.81),
                (x - 254, y + rise * 0.86),
                (x - 409, y + rise * 1.5),
            ),
        )
        p.line(3 if j % 2 == 0 else 2, contour, w * 0.73)
        for i in range(2 + int(v["count"] * 4)):
            q = 16 + i * 19
            p.line(
                1 if i == 0 else 4,
                cubic(
                    (x + q * 0.65, y + q),
                    (x + q + 59, y + q + 21),
                    (x + q * 0.69 + 37, y + rise * 0.93 + q * 0.38),
                    (x + 205 + q * 0.52, y + rise * 0.94 + q * 0.47),
                ),
                w * 0.62,
            )
    for j in range(5):
        u = (-1) ** j * 32
        h = 800 + j * 15
        p.line(
            [1, 3, 2][j % 3],
            cubic(
                (197, h + 4),
                (298, h + 12),
                (391 + u, h - 17),
                (511 + u, h - 5),
                (721, h + 8),
                (738, h - 14),
                (831, h + 9),
            ),
            w * 0.71,
        )
    drops(
        p,
        v,
        [
            (229, 362, 13),
            (684, 258, 20),
            (779, 392, 17),
            (637, 204, 14),
            (309, 281, 13),
            (589, 179, 12),
            (730, 296, 16),
        ],
    )


def shell(p, v):
    top = 188 - (v["lift"] - 0.6) * 135
    base = 757 + (v["drift"] - 0.5) * 70
    n = 7 + 2 * round(v["count"] * 5)
    angle = 1.05 + 0.84 * v["spread"]
    w = 3 + v["thick"] * 5

    def edge(i):
        a = angle * (i / n - 0.5)
        r = base - top - (88 + 44 * v["spacing"]) * (a / angle * 2) ** 2
        return 500 + r * sin(a), base - r * cos(a)

    for i in range(n):
        x, y = edge(i)
        a, b = edge(i + 1)
        m = (x + a) * 0.5
        c = (y + b) * 0.5
        lean = 120 * (v["curl"] - 0.5)
        h = 500 + (i / n - 0.5) * 70
        pts = cubic(
            (h, base),
            (h + lean, base - 84),
            (x, y + 139),
            (x, y),
            (x - 20, y - 56),
            (a + 17, b - 58),
            (a, b),
            (a, b + 139),
            (h + lean, base - 84),
            (h, base),
        )
        p.fill(4 if i % 2 == 0 else 0, pts)
        p.line(1, pts, w)
        p.fill(
            2 if i % 2 == 0 else 1,
            cubic(
                (h, base - 32),
                (h + lean, base - 178),
                (m - 17, c + 122),
                (m, c + 14),
                (m + 24, c + 65),
                (h + lean, base - 150),
                (h, base - 32),
            ),
        )
        p.disc(3, m, c - 14, w * 1.3)
        if i % 2 == 1:
            p.line(
                3,
                cubic(
                    (m + 10, c + 55),
                    (m + 20, c + 127),
                    (h + lean + 35, base - 115),
                    (h + 17, base - 97),
                ),
                w * 0.59,
            )
    point = (500, base + 14)
    for s in (-1, 1):
        p.fill(
            1,
            cubic(
                point,
                (500 + s * 84, base - 119),
                (500 + s * 233, base - 49),
                (500 + s * 290, base - 129),
                (500 + s * 199, base + 33),
                (500 + s * 120, base - 19),
                point,
            ),
        )
        p.line(
            2,
            cubic(
                point,
                (500 + s * 74, base + 56),
                (500 + s * 177, base - 23),
                (500 + s * 190, base + 19),
            ),
            w,
        )
        p.line(
            3,
            cubic(
                (500 + s * 66, base - 81),
                (500 + s * 149, base - 125),
                (500 + s * 230, base - 103),
                (500 + s * 260, base - 155),
            ),
            w * 0.69,
        )
    sun(p, v, 500, base - 28, 37 + v["pupil"] * 31)
    drops(
        p,
        v,
        [
            (213, 533, 13),
            (788, 522, 30),
            (294, 756, 12),
            (276, 583, 10),
            (250, 439, 26),
            (741, 731, 17),
            (681, 805, 13),
        ],
    )


def arch(p, v):
    w = 4 + v["thick"] * 6
    r = 147 + v["spread"] * 90
    y = 652 + (v["drift"] - 0.5) * 93
    k = 1.06 + v["lift"] * 0.24
    sun(p, v, 500 + (v["tilt"] - 0.5) * 119, y - 0.45 * r, 33 + v["pupil"] * 38)

    def upper(s):
        return [(x, y + (b - y) * k) for x, b in arc(500, y, s, 180, 360)]

    p.line(1, upper(r + 5), w * 1.2)
    p.line(3, upper(r + 26), w * 0.8)
    for j in range(23):
        ax = pi + pi * (j + 0.5) / 23
        p.line(2, [(500 + s * cos(ax), y + k * s * sin(ax)) for s in (r + 32, r + 47)], w * 0.81)
    z = y - (r + 55) * k

    def road(rise):
        return cubic(
            (60, y - 21 - rise),
            (208, y - 45 - rise),
            (307, z - rise),
            (500, z - rise),
            (693, z - rise),
            (792, y - 45 - rise),
            (940, y - 21 - rise),
        )

    p.line(3, road(0), w * 0.95)
    p.line(2, road(14), w * 0.78)
    p.line(1, road(52), w * 1.3)
    for i in range(6, 58, 5):
        x, b = road(57)[i]
        p.line(1, [(x, b), (x, b + 52)], w + 3)
        p.disc(3, x, b - 7, w + 2)
    for s in (-1, 1):
        for i in range(4):
            x = 500 + s * (r + 80 + i * 52)
            p.line(4, [(x, y - 119 + 35 * i), (x, y)], w * 1.4)
    for i in range(4 + round(v["count"] * 6)):
        z = y + 21 * i
        d = 37 * sin(i * 4)
        p.line(
            [2, 3, 1, 4][i % 4],
            cubic(
                (74, z + 4),
                (238 + d, z - 35),
                (344, z + 31),
                (500 + d, z),
                (628, z - 33),
                (751 + d, z + 29),
                (936, z - 7),
            ),
            w,
        )
    drops(
        p,
        v,
        [
            (299, 243, 15),
            (633, 220, 19),
            (308, 327, 10),
            (784, 367, 12),
            (223, 384, 21),
            (710, 276, 18),
            (584, 181, 11),
        ],
    )
