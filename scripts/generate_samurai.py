#!/usr/bin/env python3
"""
generate_samurai.py - procedural 8-bit samurai banner for a GitHub profile README.

Everything (sky, sun, mountains, pagoda, tree, blossoms, samurai, sword, grass,
petals, light rays) is drawn in code onto a 256x96 pixel grid and written out as
ONE self-contained animated SVG. No images are embedded, no dependencies needed.

GitHub strips CSS/JS from README HTML but plays CSS animations inside an SVG that
is loaded through <img>, which is exactly how the output is meant to be used.

Usage:
  python generate_samurai.py --mode auto --out dist/samurai-banner.svg
  python generate_samurai.py --all dist/                 # sunset/dawn/day/night
  GITHUB_TOKEN=... python generate_samurai.py --user you # petals follow commits
"""
import argparse, datetime, json, math, os, random, urllib.request

W, H = 256, 96
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


# ───────────────────────── colour helpers ─────────────────────────
def hx(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def tohex(t):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in t)


def mix(a, b, t):
    A, B = hx(a), hx(b)
    return tohex([A[i] + (B[i] - A[i]) * t for i in range(3)])


def bay(x, y):
    return (BAYER[y % 4][x % 4] + 0.5) / 16


# ───────────────────────── themes (time of day) ─────────────────────────
THEMES = {
    "sunset": dict(
        sky=["#f4e8d6", "#f6e5cf", "#f8e1c5", "#f7dabc", "#f3d0ae"],
        sun=(187, 61, 10, "#f6c68f", "#f1b682"), glow=(46, 1.9),
        tint="#000000", amt=0.0, dark=0.0, rim="#ffcf94", rays="#ffe2b4", ray_op=0.10,
        mist="#efe5d8", cloud=("#e4d9cb", "#d4c7b8", "#c6b8a9"),
        far="#d2c5b7", far_f="#e4dacd", near="#bcae9f", near_f="#d6cbbd", island="#b3a595",
        stars=False, birds=False, fireflies=False),
    "dawn": dict(
        sky=["#ddd8e8", "#e8dce4", "#f1dcd8", "#f6d8c8", "#f8d0b4"],
        sun=(66, 68, 8, "#fbd3aa", "#f6c29b"), glow=(44, 1.9),
        tint="#b9a8c8", amt=0.14, dark=0.0, rim="#ffd0b8", rays="#ffd9c4", ray_op=0.10,
        mist="#efe3e0", cloud=("#e9dde0", "#d9ccd2", "#c9bcc5"),
        far="#d3c8d0", far_f="#e5dbe0", near="#c0b3bf", near_f="#d6cbd4", island="#b4a8b6",
        stars=False, birds=True, fireflies=False),
    "day": dict(
        sky=["#d3e0e3", "#dde8e3", "#e8edde", "#f1eedb", "#f5ecd2"],
        sun=(176, 26, 7, "#fff2c8", "#fbe7a6"), glow=(40, 1.3),
        tint="#000000", amt=0.0, dark=0.0, rim="#fff0c8", rays="#fff6dc", ray_op=0.08,
        mist="#f1eee0", cloud=("#f4f0e4", "#e3e2d8", "#d2d3cc"),
        far="#cdd2cb", far_f="#dfe3d9", near="#b9bfb4", near_f="#d0d4c6", island="#aeb4a8",
        stars=False, birds=True, fireflies=False),
    "night": dict(
        sky=["#0f1329", "#161b38", "#1f2548", "#2b315d", "#3d4172"],
        sun=(187, 40, 7, "#f1eddc", "#d8d6cc"), glow=(34, 1.3),
        tint="#27316a", amt=0.4, dark=0.14, rim="#a9b8f0", rays=None, ray_op=0.0,
        mist="#4a4f86", cloud=("#4a4f80", "#3b4070", "#2f3461"),
        far="#2c3262", far_f="#3b4175", near="#232853", near_f="#323868", island="#262b58",
        stars=True, birds=False, fireflies=True),
}


def auto_mode(tz=5.5):
    h = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=tz)).hour
    if 5 <= h < 7:
        return "dawn"
    if 7 <= h < 16:
        return "day"
    if 16 <= h < 19:
        return "sunset"
    return "night"


# ───────────────────────── sparse pixel layer ─────────────────────────
class Layer:
    def __init__(self):
        self.g = {}

    def px(self, x, y, c):
        self.g[(int(math.floor(x)), int(math.floor(y)))] = c

    def rect(self, x, y, w, h, c):
        for j in range(int(y), int(y + h)):
            for i in range(int(x), int(x + w)):
                self.px(i, j, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
            yc = y + .5
            xs = []
            for i in range(n):
                (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(math.ceil(xs[k] - .5)), int(math.ceil(xs[k + 1] - .5))):
                    v = c(x, y) if callable(c) else c
                    if v is not None:
                        self.px(x, y, v)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(int(math.floor(cy - ry - 1)), int(math.ceil(cy + ry + 1)) + 1):
            for x in range(int(math.floor(cx - rx - 1)), int(math.ceil(cx + rx + 1)) + 1):
                dx, dy = (x + .5 - cx) / rx, (y + .5 - cy) / ry
                if dx * dx + dy * dy <= 1:
                    v = c(x, y, dx, dy) if callable(c) else c
                    if v is not None:
                        self.px(x, y, v)

    def line(self, x0, y0, x1, y1, c, w=1):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for a in range(w):
                self.px(math.floor(x + .5) + a, math.floor(y + .5), c)


def spline(pts, n=12):
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t +
                                    (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t +
                                    (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def stroke(L, pts, r0, r1, c, off=(0, 0), n=14):
    sp = spline(pts, n)
    N = len(sp)
    for i, (x, y) in enumerate(sp):
        r = max(.55, r0 + (r1 - r0) * i / (N - 1))
        L.ellipse(x + off[0], y + off[1], r, r,
                  (lambda X, Y, dx, dy: c(X, Y)) if callable(c) else c)


# ───────────────────────── SVG emission ─────────────────────────
def emit(L, grade=lambda c: c):
    """Layer -> <path> per colour, merged into the fewest rectangles."""
    rows = {}
    for (x, y), c in L.g.items():
        rows.setdefault(y, {})[x] = grade(c)
    runs = {}
    for y in sorted(rows):
        xs = sorted(rows[y])
        i = 0
        while i < len(xs):
            x, c = xs[i], rows[y][xs[i]]
            j = i
            while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1 and rows[y][xs[j + 1]] == c:
                j += 1
            runs.setdefault(c, []).append((x, xs[j] - x + 1, y))
            i = j + 1
    out = []
    for c, rs in runs.items():
        rs.sort()
        rects, cur = [], None
        for x, w, y in rs:
            if cur and cur[0] == x and cur[1] == w and cur[2] + cur[3] == y:
                cur[3] += 1
            else:
                if cur:
                    rects.append(cur)
                cur = [x, w, y, 1]
        if cur:
            rects.append(cur)
        d = "".join("M%d %dh%dv%dh-%dz" % (x, y, w, h, w) for x, w, y, h in rects)
        out.append('<path fill="%s" d="%s"/>' % (c, d))
    return "".join(out)


def frames(layers, dur, delay, grade):
    n = len(layers)
    return "".join(
        '<g class="f%d%s" style="animation-duration:%.2fs;animation-delay:%.2fs">%s</g>'
        % (n, "abc"[k], dur, delay, emit(Lk, grade)) for k, Lk in enumerate(layers))


# ───────────────────────── scene pieces ─────────────────────────
def gy(x):
    """Height of the grassy hill at column x."""
    return 70 + 15 * ((x + 1) / 256) ** 0.75 + 1.1 * math.sin(x / 15.0)


def paint_sky(L, th):
    ramp, n = th["sky"], len(th["sky"])
    sx, sy = th["sun"][0], th["sun"][1]
    gr, gk = th["glow"]
    for y in range(H):
        for x in range(W):
            t = min(1.0, y / 80.0) * (n - 1) * 0.92
            d = math.hypot((x - sx) * 0.75, (y - sy) * 1.25)
            t = min(n - 1, t + max(0.0, 1 - d / gr) ** 1.6 * gk)
            i = int(t)
            f = t - i
            c = ramp[i + 1] if (i + 1 < n and f > bay(x, y)) else ramp[i]
            L.px(x, y, c)
    sx, sy, r, c1, c2 = th["sun"]
    L.ellipse(sx, sy, r, r, lambda X, Y, dx, dy: c1 if dy < .25 else c2)


def make_cloud(w, h, rng, cols):
    top, body, bot = cols
    ells = []
    for _ in range(max(3, w // 9)):
        rx = rng.uniform(w * .12, w * .25)
        ry = rng.uniform(h * .25, h * .5)
        ells.append((rng.uniform(w * .12, w * .88), h * .62 - ry * rng.uniform(0, .6), rx, ry))
    ells.append((w / 2, h * .78, w * .46, h * .2))
    inside = set()
    for y in range(h):
        for x in range(w):
            for cx, cy, rx, ry in ells:
                if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1:
                    inside.add((x, y))
                    break
    L = Layer()
    for (x, y) in inside:
        if (x, y - 1) not in inside:
            c = top
        elif (x, y + 1) not in inside:
            c = bot
        else:
            c = body
        L.px(x, y, c)
    return L


def paint_mountains(L, th, rng):
    def ridge(peaks, base, ph, x):
        h = sum(a * math.exp(-((x - c) / w) ** 2) for c, a, w in peaks)
        return base - h + 0.7 * math.sin(x * .33 + ph) + 0.5 * math.sin(x * .12 + ph * 2)

    far = [(40, 13, 30), (110, 6, 36), (205, 14, 30)]
    near = [(75, 9, 34), (150, 4, 30), (225, 12, 26)]
    isl = [(244, 12, 12)]
    for peaks, base, col, fade, ph, top_c in ((far, 77, th["far"], th["far_f"], 1.3, None),
                                              (near, 79, th["near"], th["near_f"], 4.1, None)):
        for x in range(W):
            top = int(round(ridge(peaks, base, ph, x)))
            for y in range(top, 90):
                t = (y - top) / max(1, (base + 4 - top))
                L.px(x, y, fade if t + (bay(x, y) - .5) * .5 > .62 else col)
    # island hill with the pagoda
    for x in range(222, W):
        top = int(round(ridge(isl, 80, 2.2, x)))
        for y in range(top, 90):
            t = (y - top) / 14.0
            L.px(x, y, th["near_f"] if t + (bay(x, y) - .5) * .5 > .7 else th["island"])
    px_, py = 244, int(round(ridge(isl, 80, 2.2, 244)))
    pc, pd = th["island"], mix(th["island"], "#000000", .12)
    L.rect(px_ - 3, py - 3, 7, 3, pd)
    for k, (rw, bh) in enumerate(((13, 3), (10, 3), (7, 3))):
        yb = py - 3 - k * 6
        L.rect(px_ - 2, yb - 3, 5 - k // 2 * 0, 3, pc)           # body
        L.poly([(px_ - rw // 2 - 1, yb - 2), (px_ - rw // 2, yb - 3), (px_ + rw // 2 + 1, yb - 3),
                (px_ + rw // 2 + 2, yb - 2), (px_ + rw // 2 - 1, yb - 4), (px_ - rw // 2 + 1, yb - 4)], pd)
    L.rect(px_, py - 22, 1, 4, pd)
    # little stupa / posts in the mist
    for sx, sh in ((233, 3), (238, 4), (216, 3)):
        yy = int(round(ridge(near, 79, 4.1, sx))) + 2
        L.rect(sx, yy - sh, 1, sh, pd)
        L.rect(sx - 1, yy - sh, 3, 1, pd)


def paint_ground(L, th, rng):
    tint = th["mist"]
    for x in range(W):
        g = int(round(gy(x)))
        for y in range(g, H):
            d = y - g
            n = rng.random()
            if d == 0:
                c = "#6b7a3f" if n < .5 else "#5a6a35"
            elif d < 3:
                c = "#566530" if n < .65 else "#4a5829"
            elif d < 9:
                c = "#434f26" if n < .7 else "#39441f"
            else:
                c = "#333d1e" if n < .7 else "#2a3319"
            if n > .985:
                c = "#7a8947"
            elif n < .03:
                c = "#222b16"
            c = mix(c, "#10150b", max(0.0, (90 - x) / 90.0) * .30)
            c = mix(c, tint, max(0.0, (x - 150) / 106.0) * .34 * (1 if d < 8 else .45))
            L.px(x, y, c)


def rock(L, cx, cy, rx, ry, rng, base="#4a4540"):
    pal = [mix(base, "#000000", .35), mix(base, "#000000", .12), base, mix(base, "#8a8378", .35)]

    def col(x, y, dx, dy):
        v = dx * .55 - dy * .8 + rng.uniform(-.12, .12)       # lit from upper right
        return pal[0] if v < -.55 else pal[1] if v < -.05 else pal[2] if v < .5 else pal[3]

    L.ellipse(cx, cy, rx, ry, col)


def paint_tree(trunk, canopy_a, canopy_b, rng):
    D, M, Lt = "#3d3037", "#5a4a50", "#76646a"
    noise = lambda x, y: ((x * 7 + y * 13) % 5) / 5.0
    spine = [(17, 76), (12, 67), (7, 58), (8, 51), (5, 45), (8, 39), (11, 33)]
    stroke(trunk, spine, 7.0, 3.0, D)
    stroke(trunk, spine, 4.2, 1.6, lambda x, y: M if noise(x, y) < .7 else Lt, off=(1.6, -.6))
    stroke(trunk, [(9, 70), (7, 62), (9, 55)], 1.2, .8, D, off=(-2, 0))
    for rp in ([(12, 69), (7, 71), (2, 72.5)], [(19, 70), (25, 71.5), (31, 73)], [(15, 70), (16, 73), (18, 75)]):
        stroke(trunk, rp, 2.2, .7, D)                       # roots gripping the soil
        stroke(trunk, rp, 1.1, .4, M, off=(.4, -.5))
    branches = [
        ([(11, 34), (18, 29), (28, 28), (40, 31), (52, 33), (60, 35)], 2.8, .6),
        ([(9, 42), (16, 38), (27, 38), (38, 41), (49, 44)], 2.3, .6),
        ([(8, 40), (3, 34), (5, 26), (11, 18), (20, 13)], 2.5, .6),
        ([(11, 30), (18, 22), (28, 17), (38, 17), (46, 20)], 2.0, .6),
        ([(12, 33), (14, 25), (20, 19)], 1.2, .5),
        ([(30, 28), (34, 35), (38, 41)], 1.0, .5),
        ([(7, 50), (2, 48), (0, 46)], 1.4, .6),
    ]
    centers = []
    for pts, r0, r1 in branches:
        stroke(trunk, pts, r0, r1, D)
        stroke(trunk, pts, r0 * .5, r1 * .5, M, off=(.5, -.5))
        sp = spline(pts, 3)
        for i in range(0, len(sp), 3):
            centers.append(sp[i])
    pal = [("#8e2236", .2), ("#b8323f", .36), ("#c9444f", .28), ("#de7b82", .16)]

    def pick():
        r, a = rng.random(), 0
        for c, w in pal:
            a += w
            if r <= a:
                return c
        return pal[-1][0]

    def dab(x, y):
        c = pick()
        s = rng.choice([(1, 1), (1, 1), (2, 1), (2, 1), (2, 2), (1, 2)])
        return x, y, s, c

    dabs = []
    for (cx, cy) in centers:
        spread = 4.5 if cx < 40 else 3.4
        for _ in range(rng.randint(12, 20)):
            x = cx + rng.gauss(0, spread * .55)
            y = cy + rng.gauss(0, spread * .45) - 1
            if y > 52:
                continue
            dabs.append(dab(x, y))
    for _ in range(210):                                   # dense crown top-left
        dabs.append(dab(rng.gauss(20, 11), rng.gauss(22, 8)))
    for (x, y, s, c) in dabs:
        flutter = rng.random() < .28 and x > 14
        tgt = canopy_b if flutter else canopy_a
        for i in range(s[0]):
            for j in range(s[1]):
                if flutter:
                    canopy_a.px(x + i, y + j, c)       # frame A (home)
                    canopy_b.px(x + i + 1, y + j, c)   # frame B (nudged by wind)
                else:
                    canopy_a.px(x + i, y + j, c)
                    canopy_b.px(x + i, y + j, c)


def paint_flag(phase, rng):
    L = Layer()
    cols = ["#5d594b", "#4a463b"]
    bottoms = [64, 60, 63, 58, 62, 59, 64, 61, 57]
    for i in range(9):
        top = 50 + int(i * .45)
        for y in range(top, bottoms[i] + 1):
            t = (y - 50) / 15.0
            sway = int(round(math.sin(phase + y * .5 + i * .2) * 1.0 * t))
            c = cols[(i // 2) % 2] if y > top else "#7a7563"
            L.px(27 + i + sway, y, c)
    return L


def paint_samurai(ax, B, rng):
    """Returns dict of layers (static base, breathing upper, sword, anchors)."""
    P = lambda dx, dy: (ax + dx, B + dy)
    C0, C1, C2, C3 = "#1f2539", "#2f3752", "#42506f", "#566690"
    K, K2 = "#15151a", "#2a2a35"
    OB, OB2 = "#7a2430", "#a8303c"
    SK, SKS = "#dba47c", "#b0795a"
    HR, HR2 = "#15121c", "#2f2840"
    RD, RD2 = "#b8323f", "#8a2230"

    base, up, sword = Layer(), Layer(), Layer()
    outline = [P(-13, 1.5), P(-11.5, -2), P(-9.5, -6), P(-8, -10), P(-6.5, -13.5), P(-3.5, -16.2),
               P(1, -17.2), P(5, -16.2), P(8, -13.2), P(9.6, -9), P(11, -4), P(13, 1.5)]

    def cloak(x, y, lo):
        if lo is not None and (y >= B - 9) != lo:
            return None
        if x < ax - 6:
            c = C0
        elif (x + y * 2) % 9 == 0 and x < ax + 3:
            c = C0                                       # fold shadow
        elif y < B - 13 and x > ax + 1:
            c = C3
        elif x > ax + 6 or (y < B - 11 and x > ax):
            c = C2
        else:
            c = C1
        return c

    base.poly(outline, lambda x, y: cloak(x, y, None))   # full static torso under the breathing upper body
    up.poly(outline, lambda x, y: cloak(x, y, False))
    # hakama knee (right) with sheen
    base.poly([P(3, 1.5), P(3, -5), P(6, -9), P(10, -10), P(13, -6.5), P(13.8, 1.5)],
              lambda x, y: K2 if (y < B - 7 and x > ax + 6) else K)
    base.poly([P(-3, 1.5), P(-3, -3), P(2, -4), P(3, 1.5)], K)               # folded shin
    # obi (thin) + knot
    base.rect(ax - 3, B - 8, 11, 1, OB)
    base.rect(ax + 5, B - 8, 3, 2, OB2)
    # sleeve resting on the knee + hand
    base.poly([P(5, -14), P(9, -12), P(12, -8), P(10.5, -6.8), P(7, -9.5)],
              lambda x, y: C3 if y < B - 11 else C2)
    base.ellipse(ax + 11.8, B - 6.2, 1.4, 1.7, SK)
    base.px(ax + 12, B - 4, SKS); base.px(ax + 13, B - 5, SKS)

    # scarf wrap + head
    up.poly([P(0.5, -17.8), P(8.5, -17.2), P(10, -15), P(1.5, -14.4)], RD)
    up.poly([P(1.5, -15.6), P(9.6, -15.7), P(10, -14.8), P(1.8, -14.4)], RD2)
    up.ellipse(ax + 5.2, B - 21, 4.3, 3.7,
               lambda x, y, dx, dy: HR2 if (dy < -.3 and dx < .1) else HR)
    up.poly([P(6, -22.3), P(9.5, -21.8), P(10.6, -19.8), P(11.4, -18.7), P(10.4, -17.8),
             P(9.8, -16.1), P(7.4, -16), P(6, -17.4)],
            lambda x, y: SKS if y >= B - 17.7 else SK)                        # face profile
    up.px(ax + 5, B - 19, SKS)                                                 # ear
    up.px(ax + 6, B - 18, HR); up.px(ax + 6, B - 17, HR)                      # sideburn
    up.rect(ax + 8, B - 19.6, 2, 1, "#2a1c1c")                                 # closed eye
    up.rect(ax + 8, B - 20.9, 3, 1, HR)                                        # brow
    up.rect(ax + 6, B - 22.6, 5, 1, HR); up.rect(ax + 9, B - 21.9, 1, 1, HR)   # fringe
    up.px(ax + 10, B - 17.2, "#8a5545")                                        # mouth
    up.ellipse(ax + 3.2, B - 25.4, 1.7, 1.5, HR)                               # topknot
    up.px(ax + 3, B - 26.6, HR2)
    up.px(ax + 4.4, B - 24.6, "#8a2a35")                                       # tie

    # sword stuck blade-down to the left
    bx, by, tx, ty = ax - 9, B + 2, ax - 12.5, B - 19
    pos = lambda t: (bx + (tx - bx) * t, by + (ty - by) * t)
    for i in range(0, 71):
        x, y = pos(i / 100.0)
        fx, fy = math.floor(x), math.floor(y)
        sword.px(fx, fy, "#7b8590"); sword.px(fx + 1, fy, "#c4ccd4")
    for i in range(70, 75):
        x, y = pos(i / 100.0)
        for k in range(-2, 4):
            sword.px(math.floor(x) + k, math.floor(y), "#b3a97c" if k in (0, 1) else "#7d7658")
    for n, i in enumerate(range(75, 98)):
        x, y = pos(i / 100.0)
        for k in (0, 1):
            sword.px(math.floor(x) + k, math.floor(y), "#7a2633" if (n // 2) % 2 else "#a8404d")
    x, y = pos(1.0)
    sword.rect(math.floor(x), math.floor(y) - 1, 2, 2, "#9a946f")
    return dict(base=base, up=up, sword=sword, pos=pos, guard=pos(.72), knot=P(1, -16.5),
                head=P(2, -25), hand=P(11, -6))


def tail_frames(x0, y0, length, phases, rng, c1="#b8323f", c2="#8a2230", droop=.25):
    out = []
    for ph in phases:
        L = Layer()
        for i in range(length):
            t = i / float(length)
            x = x0 - i
            y = y0 + math.sin(i * .75 + ph) * (.4 + t * 2.0) + i * droop * (.6 - t * .4)
            wd = 2 if i < length * .6 else 1
            for k in range(wd):
                L.px(x, y + k, c1 if k == 0 else c2)
        out.append(L)
    return out


# ───────────────────────── petals / fireflies / birds / stars ─────────────────────────
def petal_css(rng, ntraj=10):
    css, trajs = [], []
    for k in range(ntraj):
        dx, dy = rng.uniform(150, 255), rng.uniform(26, 58)
        sway, cyc, ph = rng.uniform(3, 9), rng.uniform(1.2, 2.6), rng.uniform(0, 6.28)
        kf = []
        for t in (0, .2, .4, .6, .8, 1):
            x = dx * t
            y = dy * t + sway * math.sin(6.283 * (t * cyc) + ph) * (0.4 + t)
            op = 0 if t in (0, 1) else 1
            kf.append("%d%%{transform:translate(%dpx,%dpx);opacity:%d}" % (round(t * 100), round(x), round(y), op))
        kf[1] = kf[1].replace("opacity:1", "opacity:1")
        css.append("@keyframes t%d{%s}.t%d{animation-name:t%d}" % (k, "".join(kf), k, k))
        trajs.append(k)
    return "".join(css), trajs


def petals_svg(count, rng, th, grade):
    cols = ["#b8323f", "#c9444f", "#9e2a38", "#d9666e", "#e58b90"]
    shapes = ["M0 0h2v1h-2zM1 1h1v1h-1z", "M0 0h1v2h-1zM1 1h1v1h-1z", "M0 0h2v2h-2z", "M0 0h3v1h-3z"]
    out = []
    for i in range(count):
        x0, y0 = rng.uniform(2, 50), rng.uniform(14, 44)
        dur = rng.uniform(13, 26)
        delay = -rng.uniform(0, dur)
        c = grade(rng.choice(cols))
        out.append(
            '<g transform="translate(%d %d)"><g class="t%d" style="animation-duration:%.1fs;'
            'animation-delay:%.1fs"><g class="sp" style="animation-duration:%.2fs;animation-delay:%.2fs">'
            '<path fill="%s" d="%s"/></g></g></g>'
            % (x0, y0, i % 10, dur, delay, rng.uniform(.7, 1.3), -rng.uniform(0, 1), c, rng.choice(shapes)))
    return "".join(out)


def fireflies_svg(rng, n=11):
    out = []
    for i in range(n):
        x, y = rng.uniform(10, 245), rng.uniform(52, 90)
        a, b = rng.uniform(5, 14), rng.uniform(3, 7)
        d = rng.uniform(9, 17)
        out.append(
            '<g transform="translate(%d %d)"><g class="ff" style="animation-duration:%.1fs;animation-delay:%.1fs;'
            '--a:%dpx;--b:%dpx"><g class="bl" style="animation-duration:%.1fs;animation-delay:%.1fs">'
            '<rect x="-1" y="-1" width="3" height="3" fill="#d8f27a" opacity=".22"/>'
            '<rect width="1" height="1" fill="#f3ffb0"/></g></g></g>'
            % (x, y, d, -rng.uniform(0, d), a, b, rng.uniform(1.6, 3.6), -rng.uniform(0, 3)))
    return "".join(out)


def stars_svg(rng, n=70):
    groups = [[], [], []]
    for i in range(n):
        x, y = rng.randint(1, 254), rng.randint(1, 48)
        if (x - 187) ** 2 + (y - 40) ** 2 < 120:
            continue
        c = rng.choice(["#dfe3ff", "#f4f1e0", "#aeb8f0"])
        g = groups[i % 3]
        g.append('<rect x="%d" y="%d" width="1" height="1" fill="%s"/>' % (x, y, c))
        if rng.random() < .12:
            g.append('<path fill="%s" opacity=".6" d="M%d %dh1v1h-1zM%d %dh1v1h-1zM%d %dh1v1h-1zM%d %dh1v1h-1z"/>'
                     % (c, x - 1, y, x + 1, y, x, y - 1, x, y + 1))
    out = ""
    for k, g in enumerate(groups):
        out += '<g class="tw" style="animation-delay:%.1fs">%s</g>' % (-k * 1.3, "".join(g))
    return out


def birds_svg(rng, grade, n=3):
    up = Layer()
    for x, y in ((0, 1), (1, 0), (2, 0), (3, 1), (4, 0), (5, 0), (6, 1)):
        up.px(x, y, "#4a4650")
    dn = Layer()
    for x, y in ((0, 0), (1, 1), (2, 1), (3, 0), (4, 1), (5, 1), (6, 0)):
        dn.px(x, y, "#4a4650")
    out = ""
    for i in range(n):
        y = rng.randint(14, 34)
        dur = rng.uniform(46, 70)
        out += ('<g transform="translate(0 %d)"><g class="bd" style="animation-duration:%.0fs;animation-delay:%.0fs">'
                '<g transform="translate(%d %d)">%s</g></g></g>'
                % (y, dur, -rng.uniform(0, dur), 0, (i % 2) * 5, frames([up, dn], .7, -rng.uniform(0, .7), grade)))
    return out


# ───────────────────────── assembly ─────────────────────────
def contributions(user, token):
    """Last-30-days contribution count (optional; fails soft)."""
    q = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{"
         "contributionDays{contributionCount}}}}}}")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": user}}).encode(),
        headers={"Authorization": "bearer " + token, "Content-Type": "application/json",
                 "User-Agent": "samurai-banner"})
    data = json.load(urllib.request.urlopen(req, timeout=20))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d["contributionCount"] for w in weeks for d in w["contributionDays"]]
    return sum(days[-30:])


def build(mode, petals=28, seed=7):
    th = THEMES[mode]
    rng = random.Random(seed)
    tint, amt, dark = th["tint"], th["amt"], th["dark"]
    cache = {}

    def grade(c):
        if c not in cache:
            g = mix(c, tint, amt) if amt else c
            cache[c] = mix(g, "#000000", dark) if dark else g
        return cache[c]

    sky = Layer(); paint_sky(sky, th)
    back = Layer(); paint_mountains(back, th, rng)
    ground = Layer(); paint_ground(ground, th, rng)

    # props on the ground layer
    for cx, cy, rx, ry in ((7, 86, 13, 7), (31, 93, 17, 6), (3, 78, 6, 4), (14, 92, 9, 5)):
        rock(ground, cx, cy, rx, ry, rng, "#4a4540")
    for cx, cy, rx, ry in ((86, 83.5, 5, 2.3), (98, 84, 3, 1.4), (134, 83.5, 6, 2.4), (130, 91, 3, 1.4),
                           (250, 92, 9, 3.6), (226, 94, 7, 2.4), (178, 90, 3, 1.5)):
        rock(ground, cx, cy, rx, ry, rng, "#5a544d")
    for _ in range(14):                                      # red spider lilies
        fx, fy = rng.randint(14, 44), rng.randint(86, 93)
        ground.line(fx, fy, fx + rng.choice([-1, 0, 1]), fy + 3, "#5b3a2c")
        ground.px(fx, fy - 1, "#b8323f"); ground.px(fx + 1, fy - 1, "#d9666e")
        ground.px(fx - 1, fy, "#8e2236")
    for sx, sy, ln, lean in ((195, 87, 6, -2), (214, 88, 8, 2), (232, 87, 8, -2), (241, 89, 9, 3), (55, 76, 6, 1), (39, 77, 5, -1)):
        ground.line(sx, sy, sx + lean, sy - ln, "#2b2428")        # grave-stakes / broken spears
        ground.px(sx + lean, sy - ln - 1, "#3d343a")

    trunk, canopy_a, canopy_b = Layer(), Layer(), Layer()
    paint_tree(trunk, canopy_a, canopy_b, rng)
    for y in range(45, 77):                                   # banner pole + crossbar
        trunk.px(25, y, "#3b3438"); trunk.px(26, y, "#2a2428") if y > 60 else None
    trunk.line(25, 48, 36, 53, "#3b3438")
    trunk.px(25, 44, "#3b3438"); trunk.px(25, 45, "#6b5f60")

    # samurai
    ax = 112
    B = int(round(gy(ax)))
    S = paint_samurai(ax, B, rng)

    def rim(layers):
        warm = th["rim"]
        merged = {}
        for Lr in layers:
            merged.update(Lr.g)
        for Lr in layers:
            for (x, y), c in list(Lr.g.items()):
                if (x + 1, y) not in merged and y < B - 3:
                    Lr.g[(x, y)] = mix(c, warm, .45)
    rim([S["base"], S["up"]])

    # animated bits
    scarf = tail_frames(S["knot"][0], S["knot"][1], 11, (0, 2.1, 4.2), rng)
    ribbon = tail_frames(S["guard"][0], S["guard"][1] + 1, 8, (0, 2.4, 4.8), rng, "#b8323f", "#8a2230", .15)
    hair = tail_frames(S["head"][0], S["head"][1] + 1, 5, (0, 3), rng, "#15121c", "#2d2638", .0)
    glint = []
    for t in (.22, .42, .6):
        g = Layer()
        gx, gyy = S["pos"](t)
        g.px(gx + 1, gyy, "#ffffff")
        glint.append(g)
    flag = [paint_flag(p, rng) for p in (0, 2.1, 4.2)]

    # grass tufts (2 wind poses each, grouped in bands that sway out of phase)
    bands = [[Layer(), Layer()] for _ in range(5)]
    for x in range(0, W, 2):
        if rng.random() < .62:
            base_y = gy(x) + rng.choice([0, 0, 0, 1, 2])
            h = rng.randint(2, 4)
            if 94 <= x <= 128:
                h = 1 if x > 108 else 2
            col = rng.choice(["#34401f", "#46562a", "#4f6030", "#68793c"])
            bnd = bands[(x // 17 + rng.randint(0, 1)) % 5]
            for dx in (0, 1 if rng.random() < .6 else -1):
                hh = h - (1 if dx else 0)
                for k in range(hh):
                    for pose in (0, 1):
                        lean = (1 if (pose and k >= hh - 2) else 0) + (1 if k >= hh - 1 and dx else 0) * 0
                        bnd[pose].px(x + dx + lean, math.floor(base_y) - k - 1, col)
    for _ in range(34):                                      # bigger foreground blades
        x = rng.randint(0, W - 1)
        base_y = gy(x) + rng.randint(4, 12)
        if base_y > 92:
            continue
        h = rng.randint(3, 6)
        if 92 <= x <= 130:
            continue
        col = rng.choice(["#2c351c", "#3b4a24", "#4a5b2c"])
        bnd = bands[rng.randint(0, 4)]
        for k in range(h):
            for pose in (0, 1):
                bnd[pose].px(x + (1 if (pose and k >= h - 2) else 0), math.floor(base_y) - k, col)

    # clouds
    hi_clouds, lo_clouds = [], []
    for (w, h, y, dur) in ((70, 10, 36, 210), (52, 8, 44, 170), (88, 11, 22, 260), (60, 8, 12, 230)):
        hi_clouds.append((make_cloud(w, h, rng, th["cloud"]), y, dur))
    for (w, h, y, dur) in ((46, 6, 64, 120), (60, 7, 58, 150)):
        lo_clouds.append((make_cloud(w, h, rng, th["cloud"]), y, dur))

    def cloud_svg(lst, opacity):
        out = ""
        for i, (Lc, y, dur) in enumerate(lst):
            out += ('<g transform="translate(0 %d)" opacity="%.2f"><g class="cl" style="animation-duration:%ds;'
                    'animation-delay:%ds">%s</g></g>' % (y, opacity, dur, -rng.randint(0, dur), emit(Lc, grade)))
        return out

    # light rays
    rays = ""
    if th["rays"]:
        sx, sy = th["sun"][0], th["sun"][1]
        rl = Layer()
        for ang, wd in ((-.55, 7), (-.30, 5), (-.05, 6), (.22, 4)):
            ex = sx + math.sin(ang) * 140 - 40
            rl.poly([(sx - wd / 3, sy), (sx + wd / 3, sy), (ex + wd * 3, H + 2), (ex - wd * 3, H + 2)], th["rays"])
        rays = '<g class="ray" opacity="%.2f">%s</g>' % (th["ray_op"], emit(rl))

    # sun halo (pulses)
    sx, sy, sr = th["sun"][0], th["sun"][1], th["sun"][2]
    halo = Layer()
    halo.ellipse(sx, sy, sr + 5, sr + 5, th["sun"][3])
    halo2 = Layer()
    halo2.ellipse(sx, sy, sr + 11, sr + 11, th["sun"][3])

    petal_kf, _ = petal_css(rng)
    parts = []
    parts.append(emit(sky))
    if th["stars"]:
        parts.append(stars_svg(rng))
    parts.append('<g class="pulse" opacity="%s">%s</g><g class="pulse2" opacity="%s">%s</g>'
                 % (".1" if mode == "night" else ".22", emit(halo), ".05" if mode == "night" else ".12", emit(halo2)))
    parts.append(cloud_svg(hi_clouds, .95))
    parts.append(emit(back, grade))
    parts.append(cloud_svg(lo_clouds, .5))
    parts.append(emit(trunk, grade))          # behind the soil: its base is buried, not pasted on top
    parts.append(emit(ground, grade))
    parts.append(frames(flag, 2.4, 0, grade))
    parts.append(emit(canopy_a if False else Layer(), grade))
    parts.append(frames([canopy_a, canopy_b], 3.2, 0, grade))
    # samurai
    parts.append(emit(S["base"], grade))
    parts.append('<g class="br">%s%s%s</g>' % (emit(S["up"], grade),
                                              frames(scarf, .9, 0, grade), frames(hair, 1.3, -.4, grade)))
    parts.append(emit(S["sword"], grade))
    parts.append(frames(ribbon, 1.0, -.3, lambda c: grade(c)))
    parts.append('<g class="gl">%s</g>' % frames(glint, 3.6, 0, lambda c: c))
    for i, (a, b) in enumerate(bands):
        parts.append(frames([a, b], 1.6 + i * .37, -i * .5, grade))
    parts.append(rays)
    parts.append(petals_svg(petals, rng, th, grade))
    if th["fireflies"]:
        parts.append(fireflies_svg(rng))
    if th["birds"]:
        parts.append(birds_svg(rng, grade))

    css = """
svg{shape-rendering:crispEdges}
.f2a,.f2b,.f3a,.f3b,.f3c{animation-duration:1s;animation-timing-function:steps(1);animation-iteration-count:infinite}
.f2b,.f3b,.f3c{opacity:0}
.f2a{animation-name:f2a}.f2b{animation-name:f2b}.f3a{animation-name:f3a}.f3b{animation-name:f3b}.f3c{animation-name:f3c}
@keyframes f2a{0%{opacity:1}50%{opacity:0}}
@keyframes f2b{0%{opacity:0}50%{opacity:1}}
@keyframes f3a{0%{opacity:1}33.3%{opacity:0}}
@keyframes f3b{0%{opacity:0}33.3%{opacity:1}66.6%{opacity:0}}
@keyframes f3c{0%{opacity:0}66.6%{opacity:1}}
.br{animation:br 4.2s steps(1) infinite}
@keyframes br{0%{transform:translateY(0)}55%{transform:translateY(-1px)}}
.cl{animation:cl 200s steps(430) infinite}
@keyframes cl{from{transform:translateX(-95px)}to{transform:translateX(335px)}}
.sp{transform-box:fill-box;transform-origin:center;animation:sp 1s steps(1) infinite}
@keyframes sp{0%{transform:rotate(0)}25%{transform:rotate(45deg)}50%{transform:rotate(90deg)}75%{transform:rotate(135deg)}}
[class^=t]:not(.tw){animation-timing-function:steps(26);animation-iteration-count:infinite}
.pulse{animation:pu 5s steps(6) infinite}.pulse2{animation:pu 5s steps(6) -2s infinite}
@keyframes pu{0%,100%{opacity:.1}50%{opacity:.3}}
.ray{animation:ray 7s steps(8) infinite}
@keyframes ray{0%,100%{opacity:.05}50%{opacity:.13}}
.ff{animation:ff 12s steps(48) infinite}
@keyframes ff{0%,100%{transform:translate(0,0)}25%{transform:translate(var(--a),-3px)}50%{transform:translate(0,var(--b))}75%{transform:translate(calc(var(--a) * -1),-2px)}}
.bl{animation:bl 2.6s steps(1) infinite}
@keyframes bl{0%{opacity:1}35%{opacity:.15}60%{opacity:1}80%{opacity:.35}}
.tw{animation:tw 4s steps(1) infinite}
@keyframes tw{0%{opacity:1}50%{opacity:.25}}
.gl{animation:gl 3.6s steps(1) infinite}@keyframes gl{0%,70%{opacity:1}71%,100%{opacity:0}}
.bd{animation:bd 58s steps(300) infinite}
@keyframes bd{from{transform:translateX(-12px)}to{transform:translateX(270px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
""" + petal_kf

    title = "Pixel-art samurai resting on a hill (%s) while cherry blossom petals drift on the wind" % mode
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" '
            'aria-label="%s"><title>%s</title><style>%s</style>%s</svg>'
            % (W, H, W * 4, H * 4, title, title, css, "".join(parts)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="auto", choices=["auto"] + list(THEMES))
    ap.add_argument("--out", default="dist/samurai-banner.svg")
    ap.add_argument("--all", metavar="DIR", help="write samurai-<mode>.svg for every mode into DIR")
    ap.add_argument("--petals", type=int, default=None)
    ap.add_argument("--user", default=os.environ.get("GH_USER"))
    ap.add_argument("--tz", type=float, default=5.5, help="UTC offset used by --mode auto (default IST)")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    petals = a.petals
    if petals is None:
        petals = 28
        tok = os.environ.get("GITHUB_TOKEN")
        if a.user and tok:
            try:
                petals = max(16, min(46, 16 + contributions(a.user, tok) // 3))
                print("petals driven by contributions:", petals)
            except Exception as e:  # never break the workflow over this
                print("contribution lookup failed, using default:", e)

    jobs = []
    if a.all:
        os.makedirs(a.all, exist_ok=True)
        jobs += [(m, os.path.join(a.all, "samurai-%s.svg" % m)) for m in THEMES]
        jobs.append((auto_mode(a.tz), os.path.join(a.all, "samurai-banner.svg")))
    else:
        mode = auto_mode(a.tz) if a.mode == "auto" else a.mode
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        jobs.append((mode, a.out))
    for mode, path in jobs:
        svg = build(mode, petals, a.seed)
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        print("wrote %s (%s, %d KB)" % (path, mode, len(svg) // 1024))


if __name__ == "__main__":
    main()
