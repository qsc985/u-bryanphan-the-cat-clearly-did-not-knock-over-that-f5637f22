#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Pure-stdlib procedural illustration: a big orange tabby sits bolt upright
beside a tipped-over coffee mug, staring sideways with enormous innocent
eyes while one paw still hovers suspiciously over the spill.  Rendered at
2x on an RGB canvas and box-downsampled to 1024x1024 for anti-aliasing.
No Pillow, no system fonts -- just zlib/struct for the PNG.
"""

import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024
CW = CH = W * SS       # canvas size (2048)

# ---------------------------------------------------------------- palette
INK = (74, 44, 32)          # warm dark-brown outline
WALL_TOP = (250, 226, 190)
WALL_BOT = (243, 200, 152)
TABLE_TOP = (176, 116, 72)
TABLE_BOT = (138, 84, 48)
TABLE_LINE = (112, 64, 38)
CAT = (238, 145, 62)        # orange tabby
CAT_DARK = (205, 106, 38)   # stripes / shading
CAT_LIGHT = (252, 196, 128)
CREAM = (255, 240, 214)     # muzzle, chest, paws
PINK = (240, 128, 140)
NOSE = (225, 96, 110)
EYE_GREEN = (86, 168, 96)
MUG = (38, 140, 156)        # teal mug, pops against the orange cat
MUG_DARK = (24, 102, 118)
MUG_LIGHT = (96, 190, 200)
COFFEE = (74, 42, 24)
COFFEE_LIGHT = (122, 76, 42)
COLLAR = (206, 62, 62)
GOLD = (246, 196, 76)
WHITE = (255, 255, 255)
BLACK = (38, 28, 24)


class Canvas:
    """RGB bytearray canvas; all coordinates are in final-image units."""

    def __init__(self):
        self.px = bytearray(CW * CH * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, col):
        """Fill a horizontal run on canvas row y (canvas coordinates)."""
        if y < 0 or y >= CH:
            return
        x0 = max(0, int(x0))
        x1 = min(CW - 1, int(x1))
        if x1 < x0:
            return
        i = (y * CW + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(col) * n

    def span_alpha(self, y, x0, x1, col, a):
        if y < 0 or y >= CH:
            return
        x0 = max(0, int(x0))
        x1 = min(CW - 1, int(x1))
        px = self.px
        for x in range(x0, x1 + 1):
            i = (y * CW + x) * 3
            px[i] = int(px[i] * (1 - a) + col[0] * a)
            px[i + 1] = int(px[i + 1] * (1 - a) + col[1] * a)
            px[i + 2] = int(px[i + 2] * (1 - a) + col[2] * a)

    # -- shapes (image coordinates, scaled by SS internally) -----------
    def rect(self, x0, y0, x1, y1, col):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, x0 * SS, x1 * SS, col)

    def vgrad(self, y0, y1, top, bot):
        ya, yb = int(y0 * SS), int(y1 * SS)
        for y in range(ya, yb):
            t = (y - ya) / max(1, yb - ya - 1)
            col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.span(y, 0, CW - 1, col)

    def ellipse(self, cx, cy, rx, ry, col, alpha=None):
        ya = int((cy - ry) * SS)
        yb = int((cy + ry) * SS)
        for y in range(ya, yb + 1):
            dy = (y / SS - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            if alpha is None:
                self.span(y, (cx - dx) * SS, (cx + dx) * SS, col)
            else:
                self.span_alpha(y, (cx - dx) * SS, (cx + dx) * SS, col, alpha)

    def ellipse_ring(self, cx, cy, rx, ry, thick, col):
        """Ellipse outline of given thickness (image units)."""
        ya = int((cy - ry) * SS)
        yb = int((cy + ry) * SS)
        irx, iry = rx - thick, ry - thick
        for y in range(ya, yb + 1):
            iy = y / SS
            dy = (iy - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            idy = (iy - cy) / iry if iry > 0 else 2
            if abs(idy) < 1:
                idx = irx * math.sqrt(1 - idy * idy)
                self.span(y, (cx - dx) * SS, (cx - idx) * SS, col)
                self.span(y, (cx + idx) * SS, (cx + dx) * SS, col)
            else:
                self.span(y, (cx - dx) * SS, (cx + dx) * SS, col)

    def poly(self, pts, col, alpha=None):
        ys = [p[1] for p in pts]
        ya, yb = int(min(ys) * SS), int(max(ys) * SS)
        n = len(pts)
        for y in range(ya, yb + 1):
            iy = (y + 0.5) / SS
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= iy < y2) or (y2 <= iy < y1):
                    xs.append(x1 + (iy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if alpha is None:
                    self.span(y, xs[i] * SS, xs[i + 1] * SS, col)
                else:
                    self.span_alpha(y, xs[i] * SS, xs[i + 1] * SS, col, alpha)

    def rot_ellipse_pts(self, cx, cy, rx, ry, deg, n=56):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        return [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
                 cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
                for t in (2 * math.pi * i / n for i in range(n))]

    def rot_ellipse(self, cx, cy, rx, ry, deg, col):
        self.poly(self.rot_ellipse_pts(cx, cy, rx, ry, deg), col)

    def capsule(self, x1, y1, x2, y2, r, col):
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln * r, dx / ln * r
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
        self.ellipse(x1, y1, r, r, col)
        self.ellipse(x2, y2, r, r, col)

    def line(self, x1, y1, x2, y2, w, col):
        self.capsule(x1, y1, x2, y2, w / 2, col)

    def arc(self, cx, cy, rx, ry, a0, a1, w, col, steps=40):
        prev = None
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
            if prev:
                self.capsule(prev[0], prev[1], p[0], p[1], w / 2, col)
            prev = p

    def blob(self, cx, cy, rx, ry, wobbles, col, alpha=None):
        """Organic puddle shape: radius modulated by a few sine lobes."""
        pts = []
        for i in range(72):
            t = 2 * math.pi * i / 72
            m = 1.0
            for k, amp, ph in wobbles:
                m += amp * math.sin(k * t + ph)
            pts.append((cx + rx * m * math.cos(t), cy + ry * m * math.sin(t)))
        self.poly(pts, col, alpha=alpha)


def outlined_ellipse(c, cx, cy, rx, ry, col, ow=5):
    c.ellipse(cx, cy, rx + ow, ry + ow, INK)
    c.ellipse(cx, cy, rx, ry, col)


def outlined_poly(c, pts, col, grow=5):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    big = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        ln = math.hypot(dx, dy) or 1
        big.append((x + dx / ln * grow, y + dy / ln * grow))
    c.poly(big, INK)
    c.poly(pts, col)


# ------------------------------------------------------------------- scene
def draw(c):
    # ---- room: warm wall, wooden tabletop ---------------------------
    c.vgrad(0, 640, WALL_TOP, WALL_BOT)
    c.vgrad(640, 1024, TABLE_TOP, TABLE_BOT)
    c.rect(0, 632, 1024, 646, TABLE_LINE)               # table edge
    for i, y in enumerate((724, 816, 912)):             # plank seams
        c.rect(0, y, 1024, y + 5, TABLE_LINE)
    for x, y in ((180, 768), (700, 862), (420, 958), (880, 768)):
        c.ellipse(x, y, 26, 7, TABLE_LINE)              # wood knots

    # crooked picture frame on the wall -- something else got knocked too
    frame = [(742, 96), (948, 138), (922, 318), (716, 276)]
    outlined_poly(c, frame, (150, 96, 58), 4)
    inner = [(762, 124), (922, 158), (902, 292), (742, 258)]
    c.poly(inner, (196, 226, 232))
    c.ellipse(832, 196, 34, 34, GOLD)                   # painted sun
    c.poly([(742, 258), (800, 196), (852, 240), (902, 292)], (110, 168, 110))

    # small wall clock, hands at coffee o'clock
    outlined_ellipse(c, 128, 150, 62, 62, CREAM, 6)
    c.line(128, 150, 128, 104, 8, INK)
    c.line(128, 150, 162, 166, 8, INK)
    c.ellipse(128, 150, 8, 8, COLLAR)

    # soft shadows on the table
    c.ellipse(386, 918, 272, 46, (90, 50, 28), alpha=0.35)
    c.ellipse(800, 912, 220, 40, (90, 50, 28), alpha=0.30)

    # ---- coffee spill (under mug and cat) ----------------------------
    c.blob(812, 884, 238, 74, [(3, 0.10, 0.7), (5, 0.06, 2.1), (2, 0.08, 4.0)],
           COFFEE)
    c.blob(640, 920, 130, 40, [(3, 0.12, 1.9), (4, 0.07, 0.3)], COFFEE)
    c.blob(812, 876, 196, 54, [(3, 0.08, 0.7), (5, 0.05, 2.1)], COFFEE_LIGHT)
    # glossy highlights on the puddle
    c.arc(760, 862, 120, 30, 160, 250, 11, (224, 178, 128), steps=24)
    c.arc(902, 902, 70, 20, 20, 120, 10, (224, 178, 128), steps=20)
    c.arc(680, 916, 64, 16, 150, 260, 8, (224, 178, 128), steps=18)
    # a drip finger of coffee creeping toward the table edge
    c.capsule(868, 922, 884, 962, 12, COFFEE)
    c.ellipse(886, 966, 18, 12, COFFEE)
    # splash droplets
    for x, y, r in ((560, 884, 10), (596, 940, 13), (1002, 820, 11),
                    (972, 946, 14), (700, 972, 10), (1030, 900, 9),
                    (540, 930, 8), (918, 786, 9)):
        c.ellipse(x, y, r, r * 0.72, COFFEE)

    # coffee paw-print trail leading from the puddle to the cat
    def pawprint(x, y, s, deg):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        def rot(dx, dy):
            return x + dx * ca - dy * sa, y + dx * sa + dy * ca
        px, py = rot(0, 6 * s)
        c.rot_ellipse(px, py, 15 * s, 12 * s, deg, COFFEE)
        for dx, dy in ((-16, -8), (-6, -14), (6, -14), (16, -8)):
            px, py = rot(dx * s, dy * s)
            c.ellipse(px, py, 6.5 * s, 8 * s, COFFEE)
    # prints march across the foreground, from the puddle toward the viewer
    pawprint(606, 988, 1.15, -24)
    pawprint(726, 996, 1.05, 14)

    # ---- tail: curled around the front, tip pointing at the mug -----
    tail_pts = [(196, 780), (168, 862), (238, 922), (356, 946),
                (486, 932), (566, 892)]
    for i in range(len(tail_pts) - 1):
        x1, y1 = tail_pts[i]
        x2, y2 = tail_pts[i + 1]
        c.capsule(x1, y1, x2, y2, 40, INK)
    for i in range(len(tail_pts) - 1):
        x1, y1 = tail_pts[i]
        x2, y2 = tail_pts[i + 1]
        c.capsule(x1, y1, x2, y2, 33, CAT)
    for x, y in ((196, 852), (268, 912), (386, 940), (500, 920)):  # tail stripes
        c.ellipse(x, y, 15, 30, CAT_DARK)
    c.ellipse(566, 892, 34, 30, CREAM)                  # cream tail tip

    # ---- body ---------------------------------------------------------
    outlined_ellipse(c, 214, 796, 104, 128, CAT, 6)     # left haunch
    outlined_ellipse(c, 556, 796, 104, 128, CAT, 6)     # right haunch
    for x, y, d in ((196, 736, -24), (178, 800, -10), (576, 736, 24),
                    (592, 800, 10)):                    # haunch stripes
        c.rot_ellipse(x, y, 44, 13, d, CAT_DARK)
    outlined_ellipse(c, 386, 656, 206, 262, CAT, 6)     # torso
    c.ellipse(386, 700, 126, 196, CREAM)                # chest / belly
    for x, y, d in ((232, 560, -32), (220, 640, -18), (540, 560, 32),
                    (552, 640, 18)):                    # side stripes
        c.rot_ellipse(x, y, 48, 14, d, CAT_DARK)

    # tail wrapped neatly around the front -- butter wouldn't melt
    wrap = [(150, 856), (210, 926), (330, 956), (462, 944), (548, 902)]
    for i in range(len(wrap) - 1):
        c.capsule(wrap[i][0], wrap[i][1], wrap[i + 1][0], wrap[i + 1][1],
                  34, INK)
    for i in range(len(wrap) - 1):
        c.capsule(wrap[i][0], wrap[i][1], wrap[i + 1][0], wrap[i + 1][1],
                  27, CAT)
    for x, y in ((248, 938), (368, 954), (482, 934)):
        c.ellipse(x, y, 13, 24, CAT_DARK)
    c.ellipse(548, 902, 29, 26, CREAM)                  # cream tail tip

    # planted left front leg + paw
    c.capsule(322, 700, 316, 884, 44, INK)
    c.capsule(322, 700, 316, 884, 37, CAT)
    c.rot_ellipse(306, 772, 34, 11, -8, CAT_DARK)
    outlined_ellipse(c, 312, 902, 56, 34, CREAM, 5)
    for dx in (-20, 0, 20):
        c.line(312 + dx, 884, 312 + dx, 906, 5, INK)

    # ---- raised right paw, frozen mid-"I wasn't touching it" ---------
    c.capsule(486, 606, 636, 700, 46, INK)
    c.capsule(486, 606, 636, 700, 39, CAT)
    c.rot_ellipse(540, 636, 36, 12, 32, CAT_DARK)
    outlined_ellipse(c, 664, 716, 58, 50, CREAM, 5)     # the guilty paw
    for dx, dy in ((-30, -26), (0, -36), (30, -26)):    # toe beans
        c.ellipse(664 + dx, 716 + dy, 13, 16, PINK)
    c.ellipse(664, 726, 24, 18, PINK)                   # main pad
    # a coffee drop falls from the paw -- caught red-handed
    c.poly([(620, 778), (638, 778), (629, 808)], COFFEE)
    c.ellipse(629, 780, 10, 12, COFFEE)
    c.ellipse(629, 826, 7, 9, COFFEE)

    # ---- collar + bell -------------------------------------------------
    c.arc(386, 512, 150, 92, 18, 162, 30, COLLAR, steps=36)
    outlined_ellipse(c, 386, 606, 27, 27, GOLD, 4)
    c.line(366, 614, 406, 614, 6, INK)
    c.ellipse(386, 626, 6, 6, INK)

    # ---- head ----------------------------------------------------------
    # ears (behind head)
    outlined_poly(c, [(238, 262), (196, 92), (356, 168)], CAT, 6)
    outlined_poly(c, [(534, 262), (576, 92), (416, 168)], CAT, 6)
    c.poly([(252, 232), (228, 132), (326, 182)], PINK)
    c.poly([(520, 232), (544, 132), (446, 182)], PINK)
    outlined_ellipse(c, 386, 368, 196, 182, CAT, 6)
    # forehead tabby stripes
    for dx, ln in ((-72, 52), (-26, 66), (26, 66), (72, 52)):
        c.capsule(386 + dx, 202, 386 + dx * 0.82, 202 + ln, 10, CAT_DARK)
    # cheek stripes
    for s in (-1, 1):
        c.rot_ellipse(386 + s * 168, 408, 40, 11, s * 14, CAT_DARK)
        c.rot_ellipse(386 + s * 160, 452, 34, 10, s * 22, CAT_DARK)
    # muzzle
    c.ellipse(386, 466, 108, 72, CREAM)
    # nose + flat deadpan mouth
    outlined_poly(c, [(362, 438), (410, 438), (386, 466)], NOSE, 3)
    c.line(386, 466, 386, 486, 6, INK)
    c.line(352, 494, 420, 494, 7, INK)                  # perfectly flat mouth
    # freckle dots
    for dx in (-58, -40, 40, 58):
        c.ellipse(386 + dx, 462, 4, 4, CAT_DARK)

    # huge innocent eyes, pupils sliding sideways AWAY from the mug
    for ex in (306, 466):
        outlined_ellipse(c, ex, 356, 52, 60, WHITE, 5)
        c.ellipse(ex - 24, 340, 33, 41, EYE_GREEN)      # iris slid up-left,
        c.ellipse(ex - 28, 336, 18, 26, BLACK)          # far from the mug
        c.ellipse(ex - 38, 318, 10, 12, WHITE)          # highlights
        c.ellipse(ex - 14, 352, 5, 6, WHITE)
    # raised innocent brows
    c.arc(306, 282, 56, 30, 195, 345, 10, CAT_DARK, steps=24)
    c.arc(466, 282, 56, 30, 195, 345, 10, CAT_DARK, steps=24)

    # whiskers
    for s in (-1, 1):
        for dy, tilt in ((-16, -26), (2, -4), (20, 18)):
            x0 = 386 + s * 78
            c.line(x0, 452 + dy, x0 + s * 168, 452 + dy + tilt, 5, WHITE)
            c.line(x0, 452 + dy, x0 + s * 168, 452 + dy + tilt, 2, INK)

    # coffee speckles on the chest -- more evidence
    for x, y, r in ((452, 660, 7), (478, 706, 5), (430, 724, 4)):
        c.ellipse(x, y, r, r, COFFEE)

    # ---- the knocked-over mug (right foreground) ----------------------
    # handle loop sticking up behind the body
    c.ellipse_ring(748, 680, 62, 56, 25, INK)
    c.ellipse_ring(748, 680, 56, 50, 19, MUG)
    # body: a tapered cylinder lying on its side, mouth to the right
    body = [(664, 742), (872, 688), (896, 852), (688, 900)]
    outlined_poly(c, body, MUG, 6)
    # shading band + highlight stripe along the body
    c.poly([(688, 900), (896, 852), (888, 812), (680, 858)], MUG_DARK)
    c.poly([(676, 764), (876, 712), (880, 736), (680, 788)], MUG_LIGHT)
    # paw-print logo on the mug, of course
    c.rot_ellipse(778, 796, 26, 21, -14, CREAM)
    for dx, dy in ((-30, -22), (-10, -30), (12, -30), (32, -20)):
        c.ellipse(778 + dx, 796 + dy, 10, 13, CREAM)
    # base of the mug (left end)
    c.rot_ellipse(676, 821, 30, 82, 14, MUG_DARK)
    c.rot_ellipse(676, 821, 30, 82, 14, INK)
    c.rot_ellipse(680, 821, 22, 72, 14, MUG_DARK)
    # rim / mouth (right end): ellipse of coffee about to pour out
    c.rot_ellipse(884, 770, 52, 88, 14, INK)
    c.rot_ellipse(884, 770, 45, 81, 14, CREAM)
    c.rot_ellipse(888, 776, 36, 70, 14, COFFEE)
    c.rot_ellipse(876, 742, 14, 30, 14, COFFEE_LIGHT)
    # coffee pouring out of the rim, continuous with the coffee inside it,
    # narrowing as it falls the way a real pour does
    stream = [(880, 772), (918, 796), (936, 842), (940, 884), (934, 906),
              (900, 906), (896, 862), (888, 816)]
    c.poly(stream, COFFEE)
    c.poly([(898, 800), (914, 814), (922, 852), (922, 896), (908, 896),
            (904, 848)], COFFEE_LIGHT)
    # splash crown where the stream lands
    for dx, dy, r in ((-40, -12, 8), (38, -14, 8), (58, -2, 7)):
        c.ellipse(930 + dx, 902 + dy, r, r * 1.25, COFFEE)
    # steam curls: it was fresh, and now it is on the table
    for x0 in (856, 916):
        pts = [(x0 + 13 * math.sin(i * 0.95), 648 - i * 22) for i in range(7)]
        for i in range(len(pts) - 1):
            c.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      7, (255, 250, 240))


# ------------------------------------------------------------------- output
def downsample(c):
    """Box-downsample the 2x canvas to 1024x1024 RGB bytes."""
    src = c.px
    out = bytearray(W * H * 3)
    stride = CW * 3
    for y in range(H):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * W * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3] + 2) >> 2
            out[o + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] +
                          src[i1 + 4] + 2) >> 2
            out[o + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] +
                          src[i1 + 5] + 2) >> 2
            o += 3
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    row = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * row:(y + 1) * row]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    canvas = Canvas()
    draw(canvas)
    rgb = downsample(canvas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), rgb)


if __name__ == "__main__":
    main()
