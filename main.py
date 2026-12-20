#!/usr/bin/env python3
"""Wordless flat illustration: Santa's reindeer caught napping on Christmas Eve.

Pure standard library. Draws a 1024x1024 PNG to /output/entry.png.
Set VARIANT=B to render the alternate candidate (used while choosing).
"""
import math
import os
import random
import struct
import zlib

W = 1024
H = 1024

buf = bytearray(W * H * 3)


def blend(x, y, color, a=1.0):
    if x < 0 or y < 0 or x >= W or y >= H:
        return
    i = (y * W + x) * 3
    if a >= 1.0:
        buf[i], buf[i + 1], buf[i + 2] = color
    else:
        buf[i] = int(buf[i] * (1 - a) + color[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + color[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + color[2] * a)


def fill_rect(x0, y0, x1, y1, color, a=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            blend(x, y, color, a)


def ellipse(cx, cy, rx, ry, color, a=1.0, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    R = int(max(rx, ry)) + 2
    for y in range(int(cy) - R, int(cy) + R + 1):
        for x in range(int(cx) - R, int(cx) + R + 1):
            dx, dy = x - cx, y - cy
            u = dx * cr + dy * sr
            v = -dx * sr + dy * cr
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                blend(x, y, color, a)


def circle(cx, cy, r, color, a=1.0):
    ellipse(cx, cy, r, r, color, a)


def ring(cx, cy, r, wdt, color, a=1.0):
    R = int(r + wdt) + 2
    for y in range(int(cy) - R, int(cy) + R + 1):
        for x in range(int(cx) - R, int(cx) + R + 1):
            d = math.hypot(x - cx, y - cy)
            if abs(d - r) <= wdt / 2:
                blend(x, y, color, a)


def line(x0, y0, x1, y1, wdt, color, a=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    r = wdt / 2
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color, a)


def polyline(pts, wdt, color, a=1.0):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], wdt, color, a)


def polygon(pts, color, a=1.0):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(max(0, y0), min(H, y1 + 1)):
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                blend(x, y, color, a)


def arc(cx, cy, r, a0, a1, wdt, color, a=1.0):
    steps = max(8, int(abs(a1 - a0) * r))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(t), cy + r * math.sin(t), wdt / 2, color, a)


def bezier(p0, p1, p2, p3, wdt, color, a=1.0):
    steps = 90
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        line(prev[0], prev[1], x, y, wdt, color, a)
        prev = (x, y)


def glow(cx, cy, r, color, peak=0.55):
    R = int(r)
    for y in range(int(cy) - R, int(cy) + R + 1):
        for x in range(int(cx) - R, int(cx) + R + 1):
            d = math.hypot(x - cx, y - cy)
            if d < r:
                blend(x, y, color, peak * (1 - d / r) ** 2)


# ---- palette ----
SKY_TOP = (16, 28, 66)
SKY_BOT = (54, 88, 146)
SNOW = (233, 241, 251)
SNOW_SH = (196, 214, 238)
PINE = (24, 66, 58)
PINE_D = (16, 48, 44)
BROWN = (146, 96, 58)
BROWN_D = (110, 68, 38)
CREAM = (238, 214, 178)
RED = (196, 44, 44)
RED_D = (150, 30, 34)
GOLD = (238, 186, 72)
GREEN = (52, 140, 84)
NOSE = (224, 52, 52)
INK = (38, 28, 24)
WHITE = (250, 250, 252)
SKIN = (246, 196, 158)
WARM = (255, 196, 96)


def background():
    for y in range(H):
        t = y / 640.0
        if t > 1:
            t = 1
        c = tuple(int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * t) for i in range(3))
        fill_rect(0, y, W, y + 1, c)
    rng = random.Random(42)
    for _ in range(150):
        x = rng.randrange(0, W)
        y = rng.randrange(0, 560)
        r = rng.choice([1.6, 2.2, 2.8, 3.4])
        circle(x, y, r, (240, 244, 255), 0.85)
    # moon + glow
    glow(838, 148, 210, (255, 240, 200), 0.35)
    circle(838, 148, 72, (250, 238, 196))
    circle(812, 128, 12, (238, 222, 172))
    circle(862, 170, 9, (238, 222, 172))
    circle(845, 118, 7, (238, 222, 172))
    # distant hills
    ellipse(240, 700, 520, 130, (120, 152, 196))
    ellipse(820, 710, 520, 140, (108, 142, 188))
    # snow ground with a soft top edge
    for y in range(600, H):
        edge = 600 + int(26 * math.sin(y * 0.0))
        fill_rect(0, y, W, y + 1, SNOW)
    ellipse(512, 640, 640, 90, SNOW)
    ellipse(200, 900, 420, 90, SNOW_SH, 0.5)
    ellipse(850, 930, 380, 80, SNOW_SH, 0.45)
    # pines at the edges
    for (x, s) in [(46, 1.0), (110, 0.7), (960, 1.05), (905, 0.65)]:
        pine(x, 640, s)


def pine(x, base, s):
    fill_rect(int(x - 7 * s), int(base - 30 * s), int(x + 7 * s), base, BROWN_D)
    for i, (wdt, yb) in enumerate([(86, 0), (66, 62), (46, 118)]):
        top = base - (150 + i * 52) * s
        bot = base - yb * s
        polygon([(x - wdt * s, bot), (x + wdt * s, bot), (x, top)], PINE if i % 2 == 0 else PINE_D)
        polygon([(x - wdt * 0.45 * s, top + 26 * s), (x + wdt * 0.45 * s, top + 26 * s), (x, top)], SNOW, 0.85)


def gift(x, y, wdt, hgt, body, ribbon):
    fill_rect(x, y, x + wdt, y + hgt, body)
    fill_rect(x, y, x + wdt, y + 8, tuple(min(255, c + 30) for c in body))
    fill_rect(x + wdt // 2 - 5, y, x + wdt // 2 + 5, y + hgt, ribbon)
    fill_rect(x, y + hgt // 2 - 5, x + wdt, y + hgt // 2 + 5, ribbon)
    circle(x + wdt // 2 - 11, y - 6, 9, ribbon)
    circle(x + wdt // 2 + 11, y - 6, 9, ribbon)


def sleigh(x, y):
    """Loaded sleigh waiting, front pointing left. (x,y) = runner baseline left."""
    # runners
    arc(x + 40, y - 6, 42, math.pi * 0.55, math.pi * 1.25, 9, GOLD)
    line(x + 30, y, x + 330, y, 9, GOLD)
    line(x + 70, y - 26, x + 80, y - 2, 8, GOLD)
    line(x + 280, y - 26, x + 285, y - 2, 8, GOLD)
    # body
    polygon([(x + 30, y - 30), (x + 340, y - 30), (x + 318, y - 118), (x + 62, y - 118)], RED)
    polygon([(x + 30, y - 30), (x + 340, y - 30), (x + 330, y - 62), (x + 44, y - 62)], RED_D)
    fill_rect(x + 52, y - 132, x + 330, y - 116, GOLD)
    # empty seat (waiting!)
    fill_rect(x + 250, y - 168, x + 326, y - 128, (120, 30, 36))
    fill_rect(x + 242, y - 196, x + 262, y - 128, (120, 30, 36))
    # gift sack
    ellipse(x + 150, y - 150, 78, 58, (120, 84, 48))
    ellipse(x + 150, y - 196, 30, 20, (120, 84, 48))
    line(x + 126, y - 200, x + 174, y - 200, 8, RED_D)
    # gifts poking out
    gift(x + 66, y - 196, 62, 52, GREEN, GOLD)
    gift(x + 168, y - 210, 56, 48, (70, 110, 200), RED)
    gift(x + 118, y - 172, 50, 42, (196, 90, 160), WHITE)
    # lantern hanging at the front
    glow(x + 44, y - 150, 90, WARM, 0.5)
    fill_rect(x + 32, y - 172, x + 56, y - 130, GOLD)
    fill_rect(x + 37, y - 166, x + 51, y - 136, (255, 230, 150))
    line(x + 44, y - 186, x + 44, y - 172, 5, INK)


def antler(x, y, flip=1):
    c = (196, 164, 116)
    polyline([(x, y), (x + 6 * flip, y - 44), (x + 20 * flip, y - 86), (x + 44 * flip, y - 118)], 11, c)
    line(x + 8 * flip, y - 52, x - 22 * flip, y - 78, 9, c)
    line(x + 22 * flip, y - 90, x + 2 * flip, y - 122, 9, c)
    line(x + 36 * flip, y - 108, x + 66 * flip, y - 128, 9, c)


def santa(x, y, s=1.0):
    """Small Santa tiptoeing with a lantern and an alarm clock. (x,y)=feet."""
    # tiptoe boots: one flat, one raised
    ellipse(x - 14 * s, y - 4 * s, 18 * s, 8 * s, INK)
    ellipse(x + 20 * s, y - 16 * s, 17 * s, 8 * s, INK)
    # legs
    line(x - 10 * s, y - 6 * s, x - 8 * s, y - 44 * s, 15 * s, RED_D)
    line(x + 16 * s, y - 18 * s, x + 10 * s, y - 44 * s, 15 * s, RED_D)
    # round belly body
    ellipse(x, y - 78 * s, 40 * s, 42 * s, RED)
    fill_rect(int(x - 40 * s), int(y - 74 * s), int(x + 40 * s), int(y - 62 * s), INK)
    fill_rect(int(x - 9 * s), int(y - 74 * s), int(x + 9 * s), int(y - 62 * s), GOLD)
    ellipse(x, y - 44 * s, 40 * s, 10 * s, WHITE)
    # head, beard, hat
    circle(x, y - 132 * s, 26 * s, SKIN)
    ellipse(x, y - 112 * s, 26 * s, 20 * s, WHITE)
    circle(x - 8 * s, y - 136 * s, 3.4 * s, INK)
    circle(x + 9 * s, y - 136 * s, 3.4 * s, INK)
    circle(x, y - 128 * s, 5 * s, (238, 140, 120))
    polygon([(x - 28 * s, y - 148 * s), (x + 28 * s, y - 148 * s), (x + 6 * s, y - 188 * s)], RED)
    ellipse(x, y - 148 * s, 30 * s, 8 * s, WHITE)
    circle(x + 8 * s, y - 190 * s, 9 * s, WHITE)
    # arm raised: finger up ("shh / look at this")
    line(x + 34 * s, y - 96 * s, x + 58 * s, y - 120 * s, 14 * s, RED)
    circle(x + 60 * s, y - 124 * s, 8 * s, SKIN)
    line(x + 60 * s, y - 128 * s, x + 60 * s, y - 146 * s, 6 * s, SKIN)
    # other arm holding alarm clock out toward the reindeer
    line(x - 34 * s, y - 96 * s, x - 60 * s, y - 84 * s, 14 * s, RED)
    cx, cy = x - 76 * s, y - 84 * s
    circle(cx, cy, 21 * s, GOLD)
    circle(cx, cy, 16 * s, WHITE)
    for ang in (0.5, 2.1, 3.6, 5.2):
        circle(cx + 12 * s * math.cos(ang), cy + 12 * s * math.sin(ang), 2.2 * s, INK)
    line(cx, cy, cx + 8 * s, cy - 9 * s, 3.4 * s, INK)
    line(cx, cy, cx - 3 * s, cy - 12 * s, 3.4 * s, RED_D)
    circle(cx - 13 * s, cy - 19 * s, 6 * s, GOLD)
    circle(cx + 13 * s, cy - 19 * s, 6 * s, GOLD)
    # the clock is RINGING (motion arcs) — and the reindeer sleeps through it
    for rr in (30 * s, 40 * s):
        arc(cx, cy, rr, math.pi * 1.15, math.pi * 1.55, 4.5 * s, GOLD)
        arc(cx, cy, rr, math.pi * 1.85, math.pi * 2.25, 4.5 * s, GOLD)


def bells_on_strap(pts):
    for (x, y) in pts:
        circle(x, y, 13, GOLD)
        circle(x - 4, y - 4, 4, (255, 230, 160))
        line(x - 6, y + 7, x + 6, y + 7, 3, (160, 110, 30))


def candidate_a():
    background()
    sleigh(640, 726)
    # Santa tiptoes in BEHIND the reindeer (drawn first, body overlaps his feet)
    santa(528, 602, 1.06)
    glow(528, 470, 160, WARM, 0.16)
    # Santa's tiptoe footprints in the snow, from the sleigh to the sleeper
    for (fx, fy) in [(640, 742), (606, 758), (572, 742), (538, 760), (504, 746)]:
        ellipse(fx, fy, 17, 7, SNOW_SH, 0.85, rot=0.25)
    # ---- reindeer sprawled asleep on its side, center-left ----
    ellipse(370, 752, 250, 46, SNOW_SH, 0.8)  # body shadow
    # tucked legs (folded, hooves up = deeply asleep)
    ellipse(268, 726, 66, 26, BROWN_D, rot=0.25)
    ellipse(486, 720, 70, 26, BROWN_D, rot=-0.2)
    ellipse(300, 700, 20, 13, INK, rot=0.3)
    ellipse(452, 694, 20, 13, INK, rot=-0.25)
    # big body
    ellipse(378, 662, 224, 104, BROWN, rot=-0.06)
    ellipse(392, 700, 170, 62, CREAM, rot=-0.05)  # pale belly
    ellipse(592, 626, 22, 17, WHITE)  # tail puff
    # neck + head resting on the snow, facing left
    ellipse(196, 640, 84, 62, BROWN, rot=0.35)
    ellipse(150, 664, 66, 46, BROWN, rot=0.25)
    ellipse(104, 688, 40, 28, CREAM, rot=0.2)  # muzzle
    circle(72, 676, 17, NOSE)  # big red nose
    circle(66, 670, 6, (255, 150, 140))
    # closed eye: a happy curved line; relaxed brow
    arc(152, 636, 20, math.pi * 1.08, math.pi * 1.92, 7, INK)
    arc(150, 620, 22, math.pi * 1.15, math.pi * 1.8, 5, BROWN_D)
    # ear flopped
    ellipse(206, 592, 30, 13, BROWN_D, rot=-0.7)
    ellipse(204, 594, 18, 7, (232, 170, 150), rot=-0.7)
    # antlers resting back
    antler(190, 590, 1)
    antler(226, 596, 1)
    # flopped legs over the belly: hooves up, deeply asleep
    ellipse(318, 736, 62, 24, BROWN_D, rot=0.35)
    ellipse(282, 758, 20, 12, INK, rot=0.4)
    ellipse(512, 742, 64, 24, BROWN_D, rot=-0.3)
    ellipse(552, 758, 20, 12, INK, rot=-0.3)
    # an untouched carrot by the nose: too asleep to eat his Christmas Eve snack
    polygon([(128, 738), (196, 756), (132, 764)], (238, 122, 42))
    polygon([(128, 738), (196, 756), (140, 750)], (248, 150, 72))
    line(130, 744, 108, 728, 7, GREEN)
    line(132, 750, 106, 744, 7, GREEN)
    line(134, 756, 112, 762, 7, GREEN)
    line(158, 750, 166, 760, 4, (200, 92, 30))
    line(176, 755, 182, 762, 4, (200, 92, 30))
    # drool puddle + drip
    ellipse(96, 724, 34, 9, (168, 206, 240), 0.9)
    bezier((88, 700), (84, 712), (86, 718), (92, 722), 5, (168, 206, 240))
    # snore bubbles rising from the nose (no letters)
    for (bx, by, br) in [(78, 630, 10), (68, 598, 15), (66, 558, 21), (74, 508, 27)]:
        ring(bx, by, br, 5, (210, 230, 252), 0.95)
        circle(bx - br * 0.35, by - br * 0.35, br * 0.22, (240, 248, 255), 0.9)
    # ---- harness HALF ON: one strap buckled, the rest loose ----
    # buckled chest strap
    bezier((238, 588), (262, 660), (262, 712), (246, 762), 20, RED)
    fill_rect(240, 660, 272, 688, GOLD)
    fill_rect(248, 668, 264, 680, RED_D)
    bells_on_strap([(252, 716), (250, 744)])
    # second strap unbuckled, trailing loose across the snow with bells
    bezier((330, 748), (410, 800), (510, 800), (586, 764), 15, RED)
    fill_rect(572, 746, 604, 772, GOLD)
    fill_rect(580, 754, 596, 764, SNOW)
    bells_on_strap([(392, 786), (464, 796), (534, 784)])
    # collar strap half-slipped off the neck
    bezier((206, 580), (232, 626), (230, 676), (208, 714), 13, RED_D)
    # reins from the buckled strap to the sleigh, sagging to the snow (nobody pulls)
    bezier((264, 692), (420, 790), (560, 786), (664, 652), 7, RED_D)
    bezier((268, 706), (430, 806), (572, 802), (668, 668), 7, RED_D)
    # falling snow sparkle
    rng = random.Random(7)
    for _ in range(90):
        circle(rng.randrange(0, W), rng.randrange(0, H), rng.choice([2.0, 2.8, 3.6]), WHITE, 0.75)


def candidate_b():
    background()
    sleigh(596, 740)
    # ---- reindeer asleep standing, head drooped onto the gift sack ----
    ellipse(360, 800, 240, 34, SNOW_SH, 0.8)
    # legs (knees slightly buckled)
    for lx in (252, 300, 452, 500):
        line(lx, 640, lx - 6, 720, 26, BROWN_D)
        line(lx - 6, 720, lx + 4, 788, 22, BROWN_D)
        ellipse(lx + 8, 792, 18, 10, INK)
    # body
    ellipse(386, 580, 216, 98, BROWN, rot=0.03)
    ellipse(392, 622, 160, 56, CREAM, rot=0.02)
    ellipse(584, 522, 26, 20, WHITE)
    # neck drooping down-right onto the sack
    bezier((520, 540), (600, 560), (640, 590), (668, 600), 62, BROWN)
    ellipse(700, 612, 66, 46, BROWN, rot=0.5)
    ellipse(742, 644, 38, 26, CREAM, rot=0.5)
    circle(772, 656, 16, NOSE)
    circle(766, 650, 5, (255, 150, 140))
    arc(700, 596, 19, math.pi * 1.05, math.pi * 1.9, 7, INK)
    ellipse(664, 566, 28, 12, BROWN_D, rot=-0.9)
    antler(676, 556, 1)
    antler(706, 564, 1)
    # drool onto the sack + snore bubbles
    ellipse(756, 682, 26, 8, (168, 206, 240), 0.9)
    for (bx, by, br) in [(792, 626, 10), (812, 596, 15), (822, 558, 21)]:
        ring(bx, by, br, 5, (210, 230, 252), 0.95)
        circle(bx - br * 0.35, by - br * 0.35, br * 0.22, (240, 248, 255), 0.9)
    # harness half-buckled: chest strap on, belly strap hanging open
    bezier((478, 496), (500, 580), (500, 640), (486, 700), 19, RED)
    fill_rect(472, 576, 504, 604, GOLD)
    fill_rect(480, 584, 496, 596, RED_D)
    bezier((330, 648), (380, 716), (440, 730), (492, 700), 14, RED)
    fill_rect(478, 684, 508, 708, GOLD)
    bells_on_strap([(372, 712), (430, 722)])
    # reins slack to the sleigh
    bezier((668, 630), (620, 690), (600, 680), (640, 650), 7, RED_D)
    # Santa holding the reins, checking his clock
    santa(150, 792, 1.05)
    bezier((212, 700), (330, 640), (470, 600), (560, 560), 7, RED_D)
    rng = random.Random(7)
    for _ in range(90):
        circle(rng.randrange(0, W), rng.randrange(0, H), rng.choice([2.0, 2.8, 3.6]), WHITE, 0.75)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    variant = os.environ.get("VARIANT", "A").upper()
    if variant == "B":
        candidate_b()
    else:
        candidate_a()
    out = os.environ.get("OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    write_png(out)


if __name__ == "__main__":
    main()
