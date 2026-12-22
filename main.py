"""Draw a calm, innocent cat beside a freshly knocked-over coffee mug.

Pure standard library, so the entry runs anywhere Python does: shapes
are rasterised into an RGB buffer at twice the final size,
box-downsampled for smooth edges, and encoded as a 1024x1024 PNG
with zlib. The scene is fixed, so every run produces the same image:
an orange tabby sitting upright with wide eyes glancing away, a halo
of innocence, one paw raised in a shrug, and beside it a tipped mug
with coffee spilled across the table and a paw-print trail leading
back toward the cat.
"""

import math
import os
import struct
import zlib

SS = 2
W = H = 1024 * SS


class Canvas:
    """A tiny supersampled RGB rasteriser with the shapes we need."""

    def __init__(self):
        self.px = bytearray(W * H * 3)

    def rect(self, x0, y0, x1, y1, c):
        x0, y0, x1, y1 = [int(v * SS) for v in (x0, y0, x1, y1)]
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * W + x0) * 3
            self.px[i:i + len(row)] = row

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = (y / SS - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.rect(cx - dx, y / SS, cx + dx, y / SS + 0.5, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self.rect(a, y, b, y + 0.5, c)

    def line(self, x1, y1, x2, y2, w, c):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                         w / 2, w / 2, c)

    def arc(self, cx, cy, rx, ry, a0, a1, w, c):
        steps = 110
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], w, c)
            prev = p

    def curve(self, pts, w, c):
        """Smooth polyline through pts (Catmull-Rom), for steam/tail."""
        ext = [pts[0]] + list(pts) + [pts[-1]]
        prev = None
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i:i + 4]
            for j in range(24):
                t = j / 24
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                           + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                           + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                           + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                           + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                if prev:
                    self.line(prev[0], prev[1], x, y, w, c)
                prev = (x, y)


def save_png(canvas, path):
    n = 1024
    raw = bytearray()
    src = canvas.px
    for y in range(n):
        raw.append(0)
        for x in range(n):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += src[i]
                    acc[1] += src[i + 1]
                    acc[2] += src[i + 2]
            raw += bytes(v // (SS * SS) for v in acc)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


# Palette
WALL_TOP = (246, 233, 205)
WALL_BOT = (233, 211, 176)
TABLE = (172, 120, 80)
TABLE_DARK = (146, 98, 62)
FUR = (238, 152, 74)
FUR_DARK = (214, 118, 48)
CREAM = (255, 240, 214)
PINK = (242, 160, 158)
COFFEE = (94, 58, 34)
COFFEE_DARK = (66, 38, 20)
MUG = (58, 128, 156)
MUG_DARK = (42, 98, 122)
INK = (62, 44, 34)


def draw():
    c = Canvas()

    # Wall with a soft vertical gradient, then the table.
    for y in range(0, 716, 4):
        t = y / 716
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, 1024, y + 4, col)
    c.rect(0, 716, 1024, 1024, TABLE)
    c.rect(0, 716, 1024, 734, TABLE_DARK)
    for x in (150, 430, 710, 950):  # plank seams
        c.line(x, 734, x - 60, 1024, 5, TABLE_DARK)

    # A crooked picture frame on the wall: something happened here.
    c.poly([(96, 96), (330, 76), (344, 262), (110, 284)], (120, 84, 54))
    c.poly([(118, 116), (312, 98), (324, 242), (130, 262)], (214, 228, 220))
    c.ellipse(220, 158, 34, 34, (244, 196, 92))          # little sun
    c.poly([(130, 262), (210, 196), (268, 262)], (122, 168, 118))
    c.poly([(220, 262), (282, 210), (324, 242), (324, 262)], (96, 148, 100))

    # Soft shadows under cat and mug.
    c.ellipse(392, 902, 250, 44, (150, 102, 66))
    c.ellipse(782, 900, 210, 38, (150, 102, 66))

    # ---- The cat: sitting upright, very calm, eyes elsewhere. ----
    # Tail curled around the front, striped.
    c.curve([(560, 860), (640, 880), (600, 930), (470, 936), (360, 922)],
            52, FUR)
    for tx in (585, 520, 445):
        c.line(tx, 892, tx - 14, 934, 16, FUR_DARK)
    # Body and cream chest.
    c.ellipse(392, 690, 196, 228, FUR)
    c.ellipse(392, 726, 104, 168, CREAM)
    # Side stripes.
    for sy in (612, 668, 724):
        c.arc(392, sy, 188, 40, 168, 196, 15, FUR_DARK)
        c.arc(392, sy, 188, 40, -16, 12, 15, FUR_DARK)
    # Front legs and paws; the right paw is raised in a shrug.
    c.ellipse(322, 856, 44, 74, FUR)
    c.ellipse(322, 922, 52, 30, CREAM)
    c.curve([(486, 760), (548, 712), (566, 648)], 62, FUR)
    c.ellipse(568, 632, 46, 52, CREAM)
    for dx in (-22, 0, 22):  # toe beans on the raised paw
        c.ellipse(568 + dx, 606, 11, 15, PINK)
    c.ellipse(568, 640, 20, 16, PINK)

    # Ears with pink inners.
    c.poly([(252, 322), (272, 142), (402, 238)], FUR)
    c.poly([(532, 322), (512, 142), (382, 238)], FUR)
    c.poly([(286, 296), (298, 192), (368, 244)], PINK)
    c.poly([(498, 296), (486, 192), (416, 244)], PINK)
    # Head, cheeks, forehead stripes.
    c.ellipse(392, 392, 186, 168, FUR)
    for dx in (-52, 0, 52):
        c.line(392 + dx, 238, 392 + dx, 282, 15, FUR_DARK)
    c.ellipse(392, 470, 96, 66, CREAM)
    # Wide innocent eyes, pupils glancing up and away from the mug.
    for ex in (318, 466):
        c.ellipse(ex, 392, 42, 52, (255, 255, 255))
        c.ellipse(ex - 13, 376, 24, 34, (84, 148, 92))
        c.ellipse(ex - 17, 372, 12, 22, (30, 34, 30))
        c.ellipse(ex - 22, 360, 8, 8, (255, 255, 255))
        c.arc(ex, 330, 46, 26, 205, 335, 9, FUR_DARK)  # raised brows
    # Nose, small flat mouth, whiskers, blush.
    c.poly([(376, 452), (408, 452), (392, 472)], (216, 104, 116))
    c.arc(392, 472, 30, 18, 20, 160, 7, INK)
    for wy, tilt in ((452, -14), (472, 0), (492, 14)):
        c.line(300, wy, 176, wy + tilt, 5, (250, 246, 238))
        c.line(484, wy, 608, wy + tilt, 5, (250, 246, 238))
    c.ellipse(272, 462, 34, 18, (248, 178, 150))
    c.ellipse(512, 462, 34, 18, (248, 178, 150))

    # Halo of innocence, slightly tilted.
    c.arc(392, 150, 104, 30, 0, 360, 15, (246, 198, 84))
    c.arc(392, 150, 104, 30, 0, 360, 6, (252, 224, 140))

    # ---- The mug: on its side, coffee everywhere. ----
    # Spill first, so the mug sits in it.
    c.poly([(660, 862), (760, 828), (900, 836), (972, 876), (930, 922),
            (770, 940), (668, 916)], COFFEE)
    c.ellipse(700, 884, 66, 30, COFFEE)
    c.ellipse(946, 856, 26, 13, COFFEE)
    c.ellipse(636, 928, 20, 10, COFFEE)
    c.ellipse(868, 952, 24, 11, COFFEE)
    c.ellipse(790, 884, 120, 26, COFFEE_DARK)
    # Paw-print trail from the spill back toward the cat.
    for px, py, s in ((612, 902, 1.0), (664, 934, 0.9), (596, 952, 0.85)):
        c.ellipse(px, py, 17 * s, 13 * s, COFFEE)
        for dx in (-20, -7, 7, 20):
            c.ellipse(px + dx * s, py - 20 * s, 7 * s, 9 * s, COFFEE)
    # Mug body lying on its side, mouth facing the cat.
    c.poly([(716, 726), (902, 700), (922, 856), (736, 884)], MUG)
    c.poly([(716, 726), (902, 700), (908, 752), (722, 778)], MUG_DARK)
    c.poly([(730, 812), (916, 786), (922, 856), (736, 884)], MUG_DARK)
    c.ellipse(726, 805, 40, 80, (238, 244, 246))     # rim
    c.ellipse(726, 805, 30, 68, COFFEE_DARK)          # coffee inside
    c.ellipse(718, 776, 12, 26, COFFEE)
    # Handle up in the air, where it landed.
    c.arc(856, 692, 62, 52, 180, 360, 26, MUG)
    c.arc(856, 692, 62, 52, 180, 360, 10, MUG_DARK)
    # A heart on the mug, now sideways.
    c.ellipse(806, 786, 22, 22, (240, 120, 128))
    c.ellipse(806, 830, 22, 22, (240, 120, 128))
    c.poly([(786, 772), (786, 844), (852, 808)], (240, 120, 128))
    # Steam curls rising from the spill.
    for sx in (716, 800, 884):
        c.curve([(sx, 800), (sx - 22, 742), (sx + 22, 690), (sx - 8, 632)],
                11, (252, 250, 244))

    # Sparkles around the halo: nothing to see here.
    for sx, sy in ((196, 168), (592, 140), (640, 300)):
        c.line(sx - 22, sy, sx + 22, sy, 8, (246, 198, 84))
        c.line(sx, sy - 22, sx, sy + 22, 8, (246, 198, 84))

    return c


def main():
    os.makedirs("/output", exist_ok=True)
    save_png(draw(), "/output/entry.png")


if __name__ == "__main__":
    main()
