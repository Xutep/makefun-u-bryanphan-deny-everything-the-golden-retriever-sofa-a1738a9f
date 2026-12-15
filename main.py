#!/usr/bin/env python3
"""Editorial cartoon: a golden retriever denies everything.

Deterministic, standard-library-only raster cartoon rendered at 2x and
box-downsampled to a 1024x1024 PNG at /output/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
SW = W * SS

INK = (43, 32, 28)
WALL = (250, 233, 199)
WALL_D = (243, 219, 176)
FLOOR = (196, 132, 84)
FLOOR_D = (172, 110, 66)
RUG = (176, 72, 72)
RUG_D = (150, 54, 58)
TEAL = (31, 122, 114)
TEAL_D = (22, 92, 88)
TEAL_L = (52, 150, 140)
GOLD = (232, 164, 76)
GOLD_D = (198, 124, 48)
GOLD_L = (247, 196, 116)
CREAM = (255, 240, 210)
FLUFF = (255, 252, 244)
FLUFF_SH = (216, 222, 226)
WHITE = (255, 255, 255)
PINK = (240, 150, 140)

buf = bytearray(bytes(WALL) * (SW * SW))


def span(y, x0, x1, col):
    y = int(y)
    if y < 0 or y >= SW:
        return
    x0 = max(0, int(x0))
    x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, x * SS, (x + w) * SS - 1, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, (cx - dx) * SS, (cx + dx) * SS, col)


def ell_out(cx, cy, rx, ry, col, lw=5):
    ellipse(cx, cy, rx, ry, INK)
    ellipse(cx, cy, rx - lw, ry - lw, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i] * SS, xs[i + 1] * SS, col)


def line(x1, y1, x2, y2, col, lw=5):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, lw / 2, col)


def poly_out(pts, col, lw=5):
    poly(pts, col)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        line(a[0], a[1], b[0], b[1], INK, lw)


def rrect(x, y, w, h, r, col, outline=True):
    if outline:
        rrect(x, y, w, h, r, INK, False)
        rrect(x + 5, y + 5, w - 10, h - 10, max(2, r - 5), col, False)
        return
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def arc(cx, cy, rx, ry, a0, a1, col, lw=5):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], col, lw)
        prev = p


def fluff(cx, cy, s=1.0):
    """One cloud of cushion stuffing."""
    blobs = [(-38, 8, 30), (-14, -10, 36), (16, -12, 34), (40, 8, 28), (0, 12, 38)]
    for dx, dy, r in blobs:
        circle(cx + dx * s, cy + (dy + 7) * s, r * s, FLUFF_SH)
    for dx, dy, r in blobs:
        circle(cx + dx * s, cy + dy * s, r * s, FLUFF)
    arc(cx - 16 * s, cy - 4 * s, 20 * s, 15 * s, 200, 330, FLUFF_SH, 4)
    arc(cx + 22 * s, cy + 2 * s, 16 * s, 12 * s, 190, 320, FLUFF_SH, 4)


def tuft(cx, cy, s=1.0, ang=0):
    for k in range(5):
        a = math.radians(ang + k * 72)
        line(cx, cy, cx + 26 * s * math.cos(a), cy + 26 * s * math.sin(a), FLUFF, 9 * s)
    circle(cx, cy, 10 * s, FLUFF)


FONT = {
    "I": ["111", "010", "010", "010", "010", "010", "111"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "'": ["010", "010", "100", "000", "000", "000", "000"],
    ".": ["0", "0", "0", "0", "0", "0", "1"],
    " ": ["000"] * 7,
}


def text(cx, cy, s, scale, col=INK):
    widths = [len(FONT[ch][0]) for ch in s]
    total = (sum(widths) + len(s) - 1) * scale
    x = cx - total / 2
    for ch, wch in zip(s, widths):
        for r, row in enumerate(FONT[ch]):
            for c, bit in enumerate(row):
                if bit == "1":
                    rect(x + c * scale, cy + r * scale, scale + 1, scale + 1, col)
        x += (wch + 1) * scale


def scene():
    # room
    rect(0, 0, 1024, 806, WALL)
    for x in range(0, 1024, 128):
        rect(x, 0, 3, 806, WALL_D)
    rect(0, 806, 1024, 218, FLOOR)
    for y in range(846, 1024, 44):
        rect(0, y, 1024, 4, FLOOR_D)
    ellipse(512, 918, 430, 86, RUG_D)
    ellipse(512, 912, 416, 78, RUG)
    ellipse(512, 912, 330, 56, (190, 88, 84))

    # framed portrait of the cushion, in happier times (left wall)
    rrect(52, 196, 150, 150, 8, (140, 92, 52))
    rect(66, 210, 122, 122, (214, 236, 232))
    rrect(84, 244, 86, 62, 16, TEAL)
    circle(127, 275, 7, TEAL_D)
    line(92, 252, 162, 252, TEAL_L, 5)

    # wall clock, stopped at the moment of the incident (right wall)
    ell_out(892, 258, 62, 62, WHITE, 6)
    line(892, 258, 892, 216, INK, 7)
    line(892, 258, 924, 276, INK, 7)
    circle(892, 258, 7, INK)

    # sofa back and side cushions
    rrect(96, 356, 832, 330, 56, TEAL)
    rrect(120, 382, 240, 240, 40, TEAL_L)
    rrect(664, 382, 240, 240, 40, TEAL_L)
    for cx in (240, 784):
        circle(cx, 502, 10, TEAL_D)
    # burst centre back-cushion: jagged dark crater behind the dog
    crater = [(372, 430), (430, 398), (470, 446), (522, 404), (566, 448),
              (620, 412), (652, 470), (618, 520), (656, 580), (590, 612),
              (540, 578), (486, 620), (440, 576), (382, 606), (398, 536),
              (356, 500)]
    poly_out(crater, (18, 64, 62), 6)
    # torn fabric flaps flapping outward from the crater
    for pts in ([(386, 448), (316, 396), (356, 500)],
                [(640, 452), (716, 398), (674, 508)],
                [(420, 600), (348, 656), (466, 640)],
                [(612, 598), (690, 654), (566, 642)]):
        poly_out(pts, TEAL_D, 5)
        line(pts[0][0], pts[0][1], pts[1][0], pts[1][1], TEAL_L, 4)

    # seat base + arms
    rrect(96, 618, 832, 150, 36, TEAL_D)
    rrect(118, 632, 236, 92, 28, TEAL)
    rrect(670, 632, 236, 92, 28, TEAL)
    rrect(64, 500, 118, 292, 48, TEAL)
    rrect(842, 500, 118, 292, 48, TEAL)
    rect(150, 790, 26, 52, INK)
    rect(848, 790, 26, 52, INK)

    # guilty tail thumping out the right side, motion lines
    poly_out([(640, 712), (806, 668), (848, 706), (676, 764)], GOLD_D, 6)
    arc(838, 640, 66, 44, -70, 30, INK, 6)
    arc(866, 636, 88, 60, -70, 30, INK, 6)

    # hind legs splayed, paws up in surrender-fluff
    ell_out(352, 742, 104, 62, GOLD, 6)
    ell_out(672, 742, 104, 62, GOLD, 6)
    ell_out(286, 786, 62, 34, GOLD_L, 6)
    ell_out(738, 786, 62, 34, GOLD_L, 6)
    for px in (262, 286, 310, 714, 738, 762):
        line(px, 766, px, 788, INK, 5)

    # body: proud chest, planted dead centre of the wreckage
    ell_out(512, 640, 168, 176, GOLD, 7)
    ellipse(512, 672, 104, 128, CREAM)
    for i in range(5):  # chest fur zigzag
        x = 452 + i * 30
        poly([(x, 566), (x + 30, 566), (x + 15, 606)], CREAM)

    # front legs straight as pillars, paws resting on the fluff
    rrect(420, 646, 62, 168, 28, GOLD_L)
    rrect(542, 646, 62, 168, 28, GOLD_L)
    ell_out(451, 822, 52, 30, CREAM, 6)
    ell_out(573, 822, 52, 30, CREAM, 6)
    for px in (430, 451, 472, 552, 573, 594):
        line(px, 806, px, 826, INK, 5)

    # ears first, then the head held high
    poly_out([(404, 300), (318, 330), (330, 520), (404, 560), (446, 430)], GOLD_D, 7)
    poly_out([(620, 300), (706, 330), (694, 520), (620, 560), (578, 430)], GOLD_D, 7)
    ell_out(512, 402, 158, 148, GOLD, 7)
    ellipse(512, 330, 120, 74, GOLD_L)
    # muzzle
    ell_out(512, 478, 92, 66, CREAM, 6)
    ell_out(512, 448, 42, 30, (58, 40, 38), 4)
    ellipse(498, 438, 13, 8, (150, 128, 120))
    # smug, flat, utterly innocent mouth, slightly off-centre
    line(512, 478, 512, 500, INK, 6)
    arc(478, 492, 36, 22, 20, 130, INK, 7)
    arc(552, 490, 34, 20, 50, 160, INK, 7)
    # side-eye: pupils slid hard right, lids half lowered
    for cx in (448, 576):
        ell_out(cx, 392, 34, 30, WHITE, 6)
        circle(cx + 15, 396, 13, INK)
        circle(cx + 19, 391, 4, WHITE)
        arc(cx, 384, 36, 30, 180, 360, GOLD_D, 10)
    # one eyebrow raised in wounded dignity
    arc(448, 336, 40, 20, 190, 340, INK, 9)
    arc(576, 322, 40, 20, 200, 350, INK, 9)
    ellipse(398, 462, 26, 15, PINK)
    ellipse(626, 462, 26, 15, PINK)

    # the fluff mountain he is enthroned on (over legs' tops, under paws)
    fluff(512, 806, 1.9)
    fluff(356, 820, 1.25)
    fluff(668, 820, 1.25)
    fluff(512, 856, 1.5)
    # drifts burying the seat cushions and spilling to the floor
    fluff(216, 668, 1.15)
    fluff(808, 668, 1.15)
    fluff(150, 876, 1.2)
    fluff(874, 876, 1.2)
    fluff(330, 924, 1.0)
    fluff(706, 928, 1.05)
    fluff(512, 950, 0.9)
    # stuffing still escaping the crater, behind his shoulders
    fluff(352, 540, 0.8)
    fluff(672, 540, 0.8)
    # jagged torn fabric flaps peeled back beside his chest
    poly_out([(392, 516), (296, 462), (334, 528), (282, 548), (348, 606),
              (398, 612)], TEAL_L, 6)
    poly_out([(632, 516), (728, 462), (690, 528), (742, 548), (676, 606),
              (626, 612)], TEAL_L, 6)

    # airborne tufts with little flight arcs
    for cx, cy, s, a in ((250, 330, 1.0, 20), (788, 318, 1.1, 60),
                         (168, 470, 0.8, 10), (862, 462, 0.85, 40),
                         (318, 210, 0.7, 80), (716, 196, 0.75, 30),
                         (120, 640, 0.7, 0), (908, 636, 0.7, 50)):
        arc(cx, cy + 34, 44, 22, 200, 320, (196, 168, 128), 5)
        tuft(cx, cy, s, a)

    # incriminating fluff: a wig on his head, a blob on his nose
    fluff(452, 262, 0.85)
    fluff(548, 250, 0.7)
    tuft(548, 430, 0.55, 15)
    tuft(451, 796, 0.5, 40)

    # speech bubble: the denial itself
    poly_out([(560, 196), (640, 150), (586, 150)], WHITE, 6)
    rrect(212, 34, 600, 140, 44, WHITE)
    text(512, 58, "I'VE NEVER SEEN", 7)
    text(512, 118, "THIS CUSHION.", 7)


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            raw += bytes((r // 4, g // 4, b // 4))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    scene()
    data = png_bytes()
    out = "/output"
    try:
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, "entry.png")
        with open(path, "wb") as fh:
            fh.write(data)
    except OSError:
        os.makedirs("output", exist_ok=True)
        with open(os.path.join("output", "entry.png"), "wb") as fh:
            fh.write(data)


if __name__ == "__main__":
    main()
