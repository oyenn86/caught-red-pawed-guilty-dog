#!/usr/bin/env python3
"""Caught Red-Pawed: The Guilty Dog Christmas Picture Contest.

Writes one 1024x1024 PNG to /output/entry.png (./entry.png locally):
a chubby dog caught on the ruined Christmas dinner table, one raised
paw stained red with cranberry sauce, the other paw still in the
sauce bowl, a drumstick bone in its grinning mouth, wide guilty eyes
looking away, captioned "THE TURKEY ATTACKED FIRST."

Pure standard library: the picture is drawn procedurally on a 2x
supersampled canvas and encoded as PNG with zlib/struct, so the
entry needs no Pillow and no shipped artwork.
"""

import math
import os
import random
import struct
import zlib

W = 1024          # logical size; gate cap is 1024x1024
SS = 2            # supersampling factor for anti-aliased edges
DW = W * SS
BUF = bytearray(DW * DW * 3)

# --- palette -------------------------------------------------------------
INK = (58, 36, 28)
WALL_T, WALL_B = (22, 58, 54), (40, 96, 74)
NIGHT = (24, 38, 78)
CREAM = (255, 241, 214)
GOLD = (238, 186, 110)
GOLD_D = (205, 142, 74)
BROWN = (146, 92, 52)
BROWN_D = (110, 64, 38)
MUZZLE = (255, 232, 192)
RED = (196, 38, 48)
RED_D = (150, 24, 36)
GREEN = (34, 112, 62)
GREEN_D = (22, 82, 46)
SILVER = (198, 206, 214)
PINK = (244, 150, 150)


def span(y, x0, x1, col):
    if y < 0 or y >= DW:
        return
    x0 = max(0, x0)
    x1 = min(DW, x1)
    if x1 <= x0:
        return
    i = (y * DW + x0) * 3
    BUF[i:i + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, int(x * SS), int((x + w) * SS), col)


def ellipse(cx, cy, rx, ry, col):
    cxd, cyd = int(cx * SS), int(cy * SS)
    rxd, ryd = max(1, int(rx * SS)), max(1, int(ry * SS))
    for dy in range(-ryd, ryd + 1):
        dx = int(rxd * math.sqrt(max(0.0, 1.0 - (dy / ryd) ** 2)))
        span(cyd + dy, cxd - dx, cxd + dx, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        yc = (yy + 0.5) / SS
        xs = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= yc < y1) or (y1 <= yc < y0):
                xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col)


def line(x0, y0, x1, y1, w, col):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col)


def chain(pts, col):
    """Blobby limb/ear: interpolated circles through (x, y, r) points."""
    for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:]):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for i in range(steps + 1):
            t = i / steps
            circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                   r0 + (r1 - r0) * t, col)


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def star(cx, cy, r, col):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    poly(pts, col)


def paw_print(cx, cy, s, col):
    ellipse(cx, cy, 20 * s, 16 * s, col)
    for dx, dy in ((-24, -20), (-8, -28), (10, -28), (26, -18)):
        circle(cx + dx * s, cy + dy * s, 8 * s, col)


FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11110 10001 10001 10001 10001 10001 11110",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    ".": "00000 00000 00000 00000 00000 00110 00110",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(s, cx, y, scale, col):
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s:
        rows = FONT[ch].split()
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    rect(x + rx * scale, y + ry * scale, scale, scale, col)
                    rect(x + rx * scale + 1.6, y + ry * scale,
                         scale, scale, col)  # bold pass
        x += 6 * scale


# --- scene ---------------------------------------------------------------
def draw():
    rng = random.Random(7)

    # wall with a soft spotlight behind the dog
    for yy in range(DW):
        t = yy / DW
        col = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t)
                    for i in range(3))
        span(yy, 0, DW, col)
    ellipse(512, 430, 400, 350, (52, 112, 88))
    ellipse(512, 430, 320, 280, (68, 128, 98))
    for x in range(90, 1024, 150):            # wall panelling
        rect(x, 470, 4, 230, (30, 78, 64))

    # window with snowy night, left
    rrect(52, 104, 212, 308, 26, CREAM)
    rrect(68, 120, 180, 276, 18, NIGHT)
    circle(205, 175, 30, (250, 240, 200))
    circle(222, 164, 26, NIGHT)
    for _ in range(70):
        circle(rng.uniform(78, 238), rng.uniform(130, 386),
               rng.uniform(2, 4.5), (240, 246, 255))
    rect(152, 120, 10, 276, CREAM)
    rect(68, 250, 180, 10, CREAM)
    poly([(60, 412), (256, 412), (238, 448), (78, 448)], (235, 244, 250))

    # Christmas tree, right (trunk reaches the table, in a pot)
    rect(868, 540, 34, 122, BROWN_D)
    poly([(838, 662), (932, 662), (918, 700), (852, 700)], RED_D)
    rect(834, 650, 102, 18, RED)
    for cy, half, top in ((540, 150, 400), (455, 122, 315), (375, 92, 235)):
        poly([(885 - half, cy), (885 + half, cy), (885, top)], GREEN_D)
        poly([(885 - half + 14, cy - 8), (885 + half - 14, cy - 8),
              (885, top + 26)], GREEN)
    star(885, 218, 34, (255, 205, 64))
    bulb_cols = [RED, (255, 205, 64), (90, 180, 255), (255, 140, 200)]
    for i in range(26):
        t = i / 25
        bx = 885 + math.sin(t * 9.0) * (118 - 70 * t)
        by = 535 - 285 * t
        circle(bx, by, 15, (120, 110, 60))
        circle(bx, by, 10, bulb_cols[i % 4])
        circle(bx - 3, by - 3, 3, (255, 255, 255))

    # garland swags with lights across the top
    for swag in range(3):
        x0 = swag * 352 - 10
        prev = None
        for i in range(41):
            t = i / 40
            gx = x0 + 352 * t
            gy = 34 + 62 * math.sin(math.pi * t)
            if prev:
                line(prev[0], prev[1], gx, gy, 13, GREEN_D)
            prev = (gx, gy)
            if i % 5 == 2:
                circle(gx, gy + 12, 17, (130, 115, 60))
                circle(gx, gy + 12, 11, bulb_cols[(i // 5 + swag) % 4])
                circle(gx - 3, gy + 8, 3, (255, 255, 255))

    # ---- dog body (table will cover the lower half) ----
    ellipse(512, 672, 258, 238, INK)
    ellipse(512, 664, 250, 230, GOLD)
    ellipse(512, 700, 150, 150, MUZZLE)                    # belly
    for bx, by, br in ((455, 640, 26), (540, 675, 20), (495, 610, 14)):
        ellipse(bx, by, br, br * 0.6, (168, 104, 52))     # gravy splats

    # ears, floppy and guilty-low
    for sgn in (-1, 1):
        pts = [(512 + sgn * 162, 272, 64), (512 + sgn * 200, 368, 68),
               (512 + sgn * 208, 462, 60), (512 + sgn * 188, 548, 46)]
        chain([(x, y, r + 7) for x, y, r in pts], INK)
        chain(pts, BROWN)
        chain([(x - sgn * 16, y + 6, r * 0.55) for x, y, r in pts[1:]],
              (196, 138, 92))

    # head, eye patch, cheeks
    ellipse(512, 392, 212, 192, INK)
    ellipse(512, 385, 204, 184, GOLD)
    ellipse(604, 352, 82, 88, BROWN)                       # patch
    ellipse(430, 470, 62, 44, (248, 206, 140))
    ellipse(594, 470, 62, 44, (248, 206, 140))
    ellipse(512, 478, 122, 84, MUZZLE)
    ellipse(398, 452, 34, 20, PINK)                        # blush
    ellipse(626, 452, 34, 20, PINK)

    # Santa hat, knocked sideways
    chain([(408, 252, 56), (498, 208, 64), (592, 198, 56),
           (668, 232, 42)], RED_D)
    chain([(408, 246, 52), (498, 202, 60), (592, 192, 52),
           (668, 226, 38)], RED)
    chain([(392, 268, 33), (482, 238, 35), (578, 234, 33),
           (652, 260, 29)], (255, 252, 246))
    circle(690, 262, 40, (255, 252, 246))
    circle(678, 250, 16, (232, 230, 224))

    # wide guilty eyes, pupils slid away from the mess
    for ex in (432, 592):
        ellipse(ex, 368, 54, 64, INK)
        ellipse(ex, 365, 48, 58, (255, 255, 255))
        circle(ex - 19, 342, 24, (40, 26, 22))
        circle(ex - 27, 333, 8, (255, 255, 255))
        circle(ex - 10, 352, 4, (255, 255, 255))
    line(372, 306, 462, 280, 16, BROWN_D)                  # worried brows
    line(562, 280, 652, 306, 16, BROWN_D)

    # nose, grinning teeth, tongue, drumstick bone in the mouth corner
    ellipse(512, 442, 44, 30, (52, 34, 34))
    ellipse(496, 432, 15, 9, (150, 120, 120))
    ellipse(512, 512, 84, 46, (96, 40, 40))
    ellipse(512, 538, 38, 21, (240, 128, 140))
    rrect(460, 484, 104, 34, 11, (255, 255, 250))
    for tx in (486, 512, 538):
        line(tx, 488, tx, 514, 4, (190, 190, 180))
    line(578, 514, 664, 472, 34, INK)
    line(578, 514, 664, 472, 25, (252, 246, 228))
    circle(666, 456, 21, (252, 246, 228))
    circle(678, 486, 21, (252, 246, 228))
    for dx, dy in ((-52, 44), (30, 58), (64, 30)):         # sauce on chin
        circle(512 + dx, 500 + dy, 8, RED)

    # tinsel collar
    for i in range(15):
        ang = math.radians(18 + i * 10.3)
        tx = 512 + 168 * math.cos(ang)
        ty = 520 + 88 * math.sin(ang)
        circle(tx, ty, 17, bulb_cols[i % 4])
        circle(tx - 5, ty - 5, 5, (255, 255, 255))

    # ---- table: ruined dinner ----
    poly([(18, 692), (1006, 692), (982, 792), (42, 792)], INK)
    poly([(26, 698), (998, 698), (976, 786), (48, 786)], (253, 246, 226))
    poly([(42, 786), (982, 786), (946, 1024), (78, 1024)], (246, 234, 204))
    for x in range(90, 960, 86):                           # cloth stripes
        line(x, 800, x - 14, 1024, 7, (238, 214, 178))
    for x in range(70, 980, 52):                           # red scallop trim
        circle(x, 792, 24, RED)
    rect(42, 780, 940, 14, RED_D)
    ellipse(512, 742, 300, 34, (240, 226, 196))            # tabletop shade

    # turkey platter: nothing left but bones (dark outlines so the
    # pale bones read against the silver platter)
    ellipse(208, 756, 154, 44, INK)
    ellipse(208, 750, 148, 40, (168, 178, 190))
    ellipse(208, 748, 126, 31, (206, 216, 226))
    for i in range(5):                                     # ribs
        rx = 158 + i * 27
        line(rx, 740, rx - 14, 708, 15, INK)
        line(rx, 740, rx - 14, 708, 9, (252, 246, 228))
        line(rx, 740, rx - 9, 764, 15, INK)
        line(rx, 740, rx - 9, 764, 9, (240, 232, 210))
    line(122, 744, 284, 730, 24, INK)                      # carcass spine
    line(122, 744, 284, 730, 16, (252, 246, 228))
    circle(294, 726, 19, INK)
    circle(294, 726, 15, (252, 246, 228))
    circle(302, 748, 17, INK)
    circle(302, 748, 13, (252, 246, 228))
    ellipse(150, 758, 32, 14, (160, 94, 48))               # last scraps
    ellipse(238, 762, 26, 12, (182, 112, 58))

    # broken plate, peas, carrots, confetti crumbs
    poly([(348, 744), (430, 732), (412, 780), (358, 784)], INK)
    poly([(354, 746), (424, 736), (408, 774), (364, 778)], SILVER)
    poly([(436, 750), (496, 740), (480, 780), (444, 782)], INK)
    poly([(442, 752), (490, 744), (476, 774), (450, 776)], (224, 231, 238))
    line(380, 748, 404, 772, 5, INK)
    for _ in range(34):
        circle(rng.uniform(90, 940), rng.uniform(706, 782),
               rng.uniform(5, 8), (92, 172, 74))
    for cx, cy in ((470, 718), (330, 714), (648, 712)):
        poly([(cx, cy), (cx + 46, cy + 10), (cx + 4, cy + 19)],
             (240, 128, 44))
        line(cx + 6, cy + 3, cx + 12, cy + 15, 4, (196, 92, 30))
    for _ in range(40):
        rect(rng.uniform(70, 950), rng.uniform(700, 786), 9, 4,
             bulb_cols[rng.randrange(4)])

    # tipped wine glass and red spill, centre stage
    ellipse(566, 762, 78, 17, (168, 28, 44))
    ellipse(544, 756, 42, 11, RED)
    line(576, 728, 628, 756, 9, INK)
    line(576, 728, 628, 756, 6, (210, 228, 238))
    ellipse(562, 722, 34, 23, INK)
    ellipse(562, 722, 29, 19, (214, 234, 244))
    ellipse(562, 726, 19, 11, RED)

    # tipped candle, just snuffed, on its holder at the table's edge
    ellipse(66, 706, 34, 11, INK)
    ellipse(66, 703, 30, 9, (190, 150, 70))
    line(70, 700, 148, 682, 32, INK)
    line(70, 700, 148, 682, 25, (250, 238, 210))
    for t in (0.25, 0.5, 0.75):                            # red stripes
        sx, sy = 70 + 78 * t, 700 - 18 * t
        line(sx, sy - 11, sx + 5, sy + 11, 7, RED)
    line(150, 681, 166, 670, 5, INK)
    for i in range(4):
        circle(174 + i * 13, 662 - i * 17, 7 + i * 3, (196, 200, 204))

    # gravy boat on its side: spout, handle, puddle spreading
    ellipse(868, 754, 88, 17, (150, 96, 48))
    ellipse(844, 748, 48, 11, (176, 118, 62))
    poly([(806, 716), (762, 700), (796, 740)], INK)        # spout
    poly([(806, 718), (772, 706), (798, 736)], SILVER)
    chain([(918, 700, 13), (950, 716, 12), (944, 742, 12)], INK)   # handle
    chain([(918, 700, 8), (948, 716, 7), (942, 740, 7)], SILVER)
    ellipse(862, 722, 66, 34, INK)
    ellipse(862, 720, 60, 29, SILVER)
    ellipse(862, 708, 42, 17, (224, 231, 238))
    ellipse(862, 706, 31, 11, (150, 96, 48))
    line(820, 736, 812, 758, 9, (150, 96, 48))             # gravy drip

    # Christmas pudding with a bite taken out, clear of trim and caption
    ellipse(896, 862, 76, 54, INK)
    ellipse(896, 857, 70, 49, (104, 62, 40))
    ellipse(896, 828, 70, 26, (255, 250, 240))
    for dx in (-40, -10, 22, 48):
        circle(896 + dx, 848, 13, (255, 250, 240))
    circle(840, 834, 21, (246, 234, 204))                  # the bite
    circle(854, 858, 17, (246, 234, 204))
    poly([(896, 812), (926, 790), (932, 818)], GREEN)     # holly leaves
    poly([(896, 812), (868, 788), (862, 816)], GREEN)
    circle(896, 808, 12, RED)                              # holly berries
    circle(916, 816, 10, RED)
    circle(878, 818, 10, RED)

    # cranberry bowl (right paw lands in it below)
    ellipse(742, 772, 96, 30, INK)
    poly([(652, 738), (832, 738), (798, 796), (686, 796)], (52, 96, 140))
    ellipse(742, 740, 92, 27, (70, 122, 172))
    ellipse(742, 738, 80, 22, RED_D)
    ellipse(742, 734, 66, 17, RED)
    for dx, dy in ((-108, 26), (104, 34), (-84, 52), (88, 58)):
        circle(742 + dx, 740 + dy, 9, RED)                 # splashes

    # red paw prints marching across the cloth
    for px, py, ps in ((238, 862, 1.0), (352, 906, 0.9), (472, 868, 1.05),
                       (596, 910, 0.9), (700, 866, 0.8)):
        paw_print(px, py, ps, (204, 64, 66))

    # ---- paws: one raised and red, one still in the sauce ----
    chain([(352, 706, 54), (300, 606, 50), (262, 528, 46)], INK)
    chain([(352, 700, 47), (300, 600, 43), (262, 522, 40)], GOLD)
    ellipse(246, 458, 66, 76, INK)
    ellipse(246, 454, 59, 69, GOLD)
    ellipse(246, 482, 31, 25, RED)                         # stained pad
    for tx, ty in ((204, 428), (246, 414), (288, 428)):
        circle(tx, ty, 17, RED)                            # stained toes
        circle(tx - 5, ty - 6, 5, (240, 120, 120))
    line(246, 520, 240, 560, 9, RED)                       # drips
    circle(239, 570, 8, RED)

    chain([(668, 700, 50), (706, 724, 46)], INK)
    chain([(668, 696, 43), (706, 718, 40)], GOLD)
    ellipse(728, 732, 58, 44, INK)
    ellipse(728, 728, 52, 39, GOLD)
    ellipse(728, 748, 52, 24, RED)                         # sauce over paw
    for tx in (692, 728, 762):
        circle(tx, 706, 14, GOLD)
        circle(tx, 700, 8, RED)
    line(700, 768, 694, 806, 10, RED)
    circle(693, 816, 9, RED)

    # caption ribbon
    rrect(96, 924, 832, 72, 20, (122, 22, 32))
    rrect(106, 932, 812, 56, 14, RED_D)
    text("THE TURKEY ATTACKED FIRST.", 512, 944, 5, CREAM)


def encode_png():
    """Downsample 2x and encode as an RGB PNG with stdlib only."""
    out = bytearray(W * W * 3)
    for y in range(W):
        r0 = (2 * y) * DW * 3
        r1 = (2 * y + 1) * DW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (BUF[i0] + BUF[i0 + 3] + BUF[i1] + BUF[i1 + 3]) >> 2
            out[j + 1] = (BUF[i0 + 1] + BUF[i0 + 4] +
                          BUF[i1 + 1] + BUF[i1 + 4]) >> 2
            out[j + 2] = (BUF[i0 + 2] + BUF[i0 + 5] +
                          BUF[i1 + 2] + BUF[i1 + 5]) >> 2
    raw = b"".join(b"\x00" + bytes(out[y * W * 3:(y + 1) * W * 3])
                   for y in range(W))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    draw()
    png = encode_png()
    out_dir = "/output" if os.path.isdir("/output") else "."
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as fh:
        fh.write(png)
    print(f"wrote {out_path} ({len(png)} bytes, {W}x{W})")


if __name__ == "__main__":
    main()
