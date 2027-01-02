#!/usr/bin/env python3
"""Writes the Blades theme: hud/layouts/blades.json and its pictures. Two rev blades traced from close photos of the real cluster (there 0 to 8, here 0 to 6),
brackets for fuel and oil, a pane of glass beside each blade, outlined in dark grey: the map fills the left pane, the song's cover the right one. Without a map
the left pane shows coolant and boost. Needs Pillow and numpy. Run tools/make_blade_font.py first, then tools/bake_fonts.py my_cluster, tools/shrink_pictures.js 0."""
import json, math, os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from gen_map_themes import Widgets, layout, save
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
HUD = os.path.join(ROOT, 'apps', 'my_cluster', 'hud'); FS = os.path.join(ROOT, 'tools', 'fonts-src')
K = 4                                                     # drawn 4 times the size
WHITE, GREY, FAINT = (226, 227, 242), (128, 130, 142), (74, 75, 84)
RED, BLUE, DEEP = (240, 44, 36), (40, 140, 255), (150, 26, 26)
CX, Y0, Y8 = 960, 586, 88                                 # middle; 0 and 8 on the blades

def px(c):      # a point of the photo's left enlargement -> target px
    return CX + (20 + c[0] / 4.4 - 510) * 1.78, 84 + (80 + c[1] / 4.4 - 113) * 1.98
def smooth(pts, n=24):                                    # Catmull-Rom through the points
    P = [pts[0]] + list(pts) + [pts[-1]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    return out + [pts[-1]]
def xat(line, y):
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        if min(y0, y1) <= y <= max(y0, y1) and y0 != y1: return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
    return min(line, key=lambda p: abs(p[1] - y))[0]
def offset(line, d):
    out = []
    for i, p in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]; l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
        out.append((p[0] - (b[1] - a[1]) / l * d, p[1] + (b[0] - a[0]) / l * d))
    return out

class Pic:
    """A picture over the target box, drawn big; clear() cuts a see-through shape."""
    def __init__(s, box, alpha=255):
        s.b = box; s.size = ((box[2] - box[0]) * K, (box[3] - box[1]) * K)
        s.im = Image.new('RGB', s.size); s.a = Image.new('L', s.size, alpha)
    def p(s, pts): return [((x - s.b[0]) * K, (y - s.b[1]) * K) for x, y in pts]
    def line(s, pts, w, col, taper=None):
        d, m = ImageDraw.Draw(s.im), ImageDraw.Draw(s.a); q = s.p(pts)
        for dr, c in ((d, col), (m, 255)):
            dr.line(q, fill=c, width=round(w * K), joint='curve')
    def poly(s, pts, col):
        ImageDraw.Draw(s.im).polygon(s.p(pts), fill=col); ImageDraw.Draw(s.a).polygon(s.p(pts), fill=255)
    def clear(s, pts): ImageDraw.Draw(s.a).polygon(s.p(pts), fill=0)
    def text(s, x, y, t, f, size, col, anchor='mm', cap=None):
        """Centred on y by the height of its capitals."""
        fo = ImageFont.truetype(os.path.join(FS, f), size * K); q = s.p([(x, y)])[0]; bb = fo.getbbox('0', anchor='ls')
        for im, c in ((s.im, col), (s.a, 255)): ImageDraw.Draw(im).text((q[0], q[1] - (bb[1] + bb[3]) / 2), t, font=fo, fill=c, anchor=anchor[0] + 's')
    def done(s):
        size = (s.size[0] // K, s.size[1] // K)
        if s.a.getextrema() == (255, 255): return s.im.resize(size, Image.BOX)
        pre = Image.composite(s.im, Image.new('RGB', s.size), s.a).resize(size, Image.BOX); a = s.a.resize(size, Image.BOX)
        rgb, al = pre.tobytes(), a.tobytes()
        return Image.frombytes('RGBA', size, b''.join(bytes([min(255, round(c * 255 / v)) for c in rgb[3 * i:3 * i + 3]] + [v]) if v else bytes(4) for i, v in enumerate(al)))

TOP = 6                                                   # the scale: 0 to 6 (x1000), red from 5 (the photos: 0 to 8)
yr = lambda n: Y0 + (Y8 - Y0) * n / TOP
def cut(line, y1, y0): return [p for p in line if y1 <= p[1] <= y0]
# ---- the fuel bracket, top to bottom; the oil one is its mirror. Angles from C: 0 at the lower end, 1 at the top
C = px((330, 1060)); A0, SW = 76, 144
PATH = smooth([px(c) for c in [(112, 905), (76, 950), (56, 1005), (63, 1055), (95, 1115), (140, 1190), (182, 1254), (226, 1308), (268, 1334), (320, 1345), (420, 1346)]])
ang = lambda p: math.degrees(math.atan2(p[1] - C[1], p[0] - C[0])) % 360
frac = lambda p: (ang(p) - A0) / SW
at = lambda f, line=None: min(line or PATH, key=lambda p: abs(frac(p) - f))
def toward(p, d):
    l = math.hypot(C[0] - p[0], C[1] - p[1]); return p[0] + (C[0] - p[0]) / l * d, p[1] + (C[1] - p[1]) / l * d
FB = (84, 418, 262, 638)
def crescent():                                           # over the lit part: shows it inside the inner line, fading inwards
    b = Pic(FB); m = Image.new('L', b.size, 0); d = ImageDraw.Draw(m); n = 44
    for i in range(n):
        inn = offset(PATH, -13 - i); v = 255 if i < 2 else round(150 * (1 - i / n) ** 1.6)
        d.line(b.p(inn), fill=v, width=round(1.7 * K), joint='curve')
    b.a = ImageChops.invert(m); return b
def bracket(oil, acc):
    b = Pic(FB, 0)
    # hide the pointer outside the bracket and past its length
    big = [(FB[0] - 5, FB[1] - 5), (FB[2] + 5, FB[1] - 5), (FB[2] + 5, FB[3] + 5), (FB[0] - 5, FB[3] + 5)]
    ImageDraw.Draw(b.a).polygon(b.p(big), fill=255); b.clear(offset(PATH, -4) + list(reversed(offset(PATH, -42))))
    ends = [p for p in PATH if frac(p) < 0]
    b.line(offset(PATH, 7), 1.6, (58, 59, 68))
    zone = (lambda f: DEEP if f > .84 else BLUE if f < .13 else None) if oil else (lambda f: DEEP if f < .13 else None)
    for p, q in zip(PATH, PATH[1:]):
        f = frac(p); c = zone(f) or tuple(round(v * (.95 - .35 * abs(f - .5))) for v in WHITE); b.line([p, q], 3.6 if zone(f) else 3, c)
    for f in (.25, .75): b.line([at(f), toward(at(f), 7)], 3, WHITE)
    b.line([at(.5), toward(at(.5), 13)], 4.5, WHITE)
    e = at(1); b.line([e, (e[0] + 20, e[1] + 3)], 3, DEEP if oil else (170, 171, 184))
    return b
LAB = [(1.0, (188, 449)), (.5, (214, 503)), (0, (222, 560))]        # clear of the pointer at each mark
def dial(oil, acc):
    b = bracket(oil, acc)
    if oil:                                               # mirrored afterwards, so its texts go on later
        return b
    ic_pump(b, 108, 584, (96, 97, 108)); b.poly([(125, 579), (131, 584), (125, 589)], (96, 97, 108))
    for (f, c), t in zip(LAB, ('1', '1/2', '0')): b.text(*c, t, 'BladeSmall.ttf', 33, WHITE)
    return b

def bar(b, x0, x1, y, unit, labels, parts, red=None, icon=None):
    for a, z in zip([0] + parts, parts + [1]):
        l, r = x0 + (x1 - x0) * a, x0 + (x1 - x0) * z; c = DEEP if red is not None and a >= red else (92, 93, 104)
        b.poly([(l + 1, y - 3), (r - 4, y - 3), (r - 1, y + 3), (l + 4, y + 3)], c)
    for i, t in enumerate(labels): b.text(x0 + (x1 - x0) * i / (len(labels) - 1) + 3, y + 28, t, 'BarlowSemiCondensed-SemiBold.ttf', 25, WHITE)
    b.text(x1 - 2, y - 36, unit, 'Barlow-Medium.ttf', 30, GREY, 'rm')
    if icon: icon(b, x0 + 14, y - 35)
def ic_coolant(b, x, y):
    b.line([(x, y - 17), (x, y + 4)], 5, WHITE); b.line([(x, y - 14), (x + 8, y - 14)], 2.4, WHITE); b.line([(x, y - 7), (x + 8, y - 7)], 2.4, WHITE)
    r = 5; ImageDraw.Draw(b.im).ellipse([v for p in b.p([(x - r, y - 1), (x + r, y + 9)]) for v in p], fill=WHITE)
    for dy, xs in ((5, ((-19, -8), (8, 19))), (13, ((-19, 19),))):
        for l, r in xs: b.line([(x + t, y + dy + 1.6 * math.sin((t + 19) * .66)) for t in [l + (r - l) * i / 20 for i in range(21)]], 2.6, WHITE)
def ic_turbo(b, x, y):
    d = ImageDraw.Draw(b.im); e = lambda r, c, w=None: d.ellipse([v for p in b.p([(x - r, y - r), (x + r, y + r)]) for v in p], fill=None if w else c, outline=c if w else None, width=round((w or 0) * K))
    b.poly([(x, y - 14), (x + 19, y - 17), (x + 19, y - 5), (x + 12, y - 1)], WHITE); e(15, (0, 0, 0)); e(14.5, WHITE, 3)
    for i in range(6):
        t = i * math.pi / 3; b.line([(x + 4 * math.cos(t), y + 4 * math.sin(t)), (x + 9 * math.cos(t + .5), y + 9 * math.sin(t + .5))], 2.4, WHITE)
    e(4, WHITE)
def ic_pump(b, x, y, c):
    b.poly([(x - 9, y - 12), (x + 5, y - 12), (x + 5, y + 12), (x - 9, y + 12)], c); b.poly([(x - 6, y - 9), (x + 2, y - 9), (x + 2, y - 2), (x - 6, y - 2)], (0, 0, 0))
    b.line([(x - 12, y + 12), (x + 8, y + 12)], 2.4, c); b.line([(x + 5, y - 6), (x + 11, y - 1), (x + 11, y + 9), (x + 7, y + 9)], 2.2, c)

def flip(im): return im.transpose(Image.FLIP_LEFT_RIGHT)
def mbox(b): return (2 * CX - b[2], b[1], 2 * CX - b[0], b[3])

# ---- coolant and boost, the divider
BARS = [('coolant', 266, 452, 271, '°C', ['70', '100', '130'], [.5, .75], .75, ic_coolant, 'coolant', 70, 130, 'lit'),
        ('boost', 266, 452, 384, 'bar', ['0.0', '1.0', '2.0'], [.5], None, ic_turbo, 'boost', 0, 2, 'lit')]
def bars(two):
    b = Pic((two[0][1] - 22, 209, two[0][2] + 30, 430))
    for n, x0, x1, y, u, lab, parts, red, ic, *_ in two: bar(b, x0, x1, y, u, lab, parts, red, ic)
    return b
DB = (720, 374, 1200, 492)
def middle():
    b = Pic(DB); y = 388; b.line([(794, y), (1124, y)], 2.2, (104, 105, 116))
    for s in (1, -1):
        X = lambda x: x if s > 0 else 2 * CX - x
        b.poly([(X(742), y - 4), (X(780), y - 4), (X(787), y + 3.5), (X(748), y + 3.5)], WHITE); b.poly([(X(726), y - 3), (X(738), y - 3), (X(743), y + 2), (X(732), y + 1)], (150, 151, 164))
    for i, y in enumerate((440, 459, 476)): b.poly([(1062, y - 5 + i), (1092 + 3 * i, y - 5 + i), (1110, y + 5), (1110, y + 9 - i), (1090 + 3 * i, y + 3 - i / 2), (1062, y + 3 - i / 2)], (168, 169, 192))
    return b.done()

# ---- the blades and the panes
AMBER, RIM = (255, 200, 40), (84, 86, 94)
# the blade's outer and inner line, read off a close photo of the right one (there 0 to 8), bottom to top; mirrored to the left here
pt = lambda x, y: (528 + (757 - x) * .4607, Y0 - (1573 - y) * .4607)
def bow(pts):
    """One even bend between two straight arms (a hyperbola, as the shader draws it), the closest to the points: no corners between them."""
    Q, best = np.array([pt(x, y) for x, y in pts]), None
    for y0 in range(260, 420, 2):
        for w in range(5, 240, 5):
            A = np.stack([np.ones(len(Q)), Q[:, 1] - y0, np.hypot(Q[:, 1] - y0, w)], 1); c = np.linalg.lstsq(A, Q[:, 0], rcond=None)[0]; e = ((A @ c - Q[:, 0]) ** 2).mean() ** .5
            if best is None or e < best[0]: best = e, c, y0, w, abs(A @ c - Q[:, 0]).max()
    e, c, y0, w, m = best; print('bow: %.1f px off the photo on average, %.1f at most, roundness %d at %d' % (e, m, w, y0))
    return [(float(c[0] + c[1] * (y - y0) + c[2] * np.hypot(y - y0, w)), y) for y in np.linspace(Y0, Y8, 400).tolist()]
OUT = bow([(444, 500), (478, 540), (515, 580), (548, 620), (578, 660), (611, 700), (640, 740), (666, 780), (694, 820), (736, 900), (745, 940), (749, 980), (753, 1020), (749, 1060), (737, 1100), (724, 1140), (712, 1180), (699, 1220), (687, 1260), (674, 1300), (658, 1340), (641, 1380), (624, 1420), (611, 1460), (590, 1500), (574, 1540)])
IN = bow([(355, 492), (403, 575), (450, 655), (499, 740), (542, 820), (561, 860), (578, 900), (586, 940), (590, 980), (592, 1020), (590, 1060), (582, 1100), (574, 1140), (561, 1180), (553, 1220), (528, 1300), (495, 1400), (462, 1500), (438, 1573)])
SECOND = offset(OUT, 11.5)
# the left pane, from the blade's top round to its foot, as the photo has it
PANE = smooth([(x + 75, 72 + (y - 45) * 1.05) for x, y in [(640, 59), (604, 59.5), (520, 61), (430, 68), (350, 80), (290, 96), (240, 122), (190, 162), (145, 207), (120, 241), (113, 268), (120, 298), (140, 337),
               (170, 387), (200, 437), (222, 472), (240, 490), (264, 498), (340, 502), (450, 507), (556, 512), (590, 513.5)]])
GB, MB, HOLE = (176, 56, 690, 612), (500, 60, 768, 612), (184, 76, 684, 572)      # the boxes of the pane's picture, of the blade's marks, of the map
side = lambda l: [(xat(l, Y0), Y0)] + cut(l, Y8, Y0) + [(xat(l, Y8), Y8)]

def pane():
    """Black round the glass, the glass see-through, its edge line; nothing from the blade on (that has its own pictures)."""
    b = Pic(GB); b.clear(PANE); b.line(PANE, 2.4, RIM)
    x = xat(OUT, Y8); b.clear([(xat(OUT, Y0), GB[3])] + side(OUT) + [(GB[2] + 9, Y8), (GB[2] + 9, GB[3])])
    b.poly([(x, Y8), (x, GB[1]), (GB[2] + 9, GB[1]), (GB[2] + 9, Y8)], (0, 0, 0)); return b
TILES = {'a': (176, 56, 372, 612), 'b': (372, 56, 690, 124), 'c': (372, 536, 690, 612)}       # only where it has something to draw: the rest costs memory
def dark():
    """The blade's inside, half size: its edges lie under the lines."""
    b = Pic(MB, 0); b.poly([(x + 1, y) for x, y in side(OUT)] + [(MB[2], Y8), (MB[2], Y0)], (19, 18, 25)); return b.done().resize(((MB[2] - MB[0]) // 2, (MB[3] - MB[1]) // 2), Image.BOX)
# the blade's edge, carried on past both ends of the scale: straight on at first, then round a corner inwards
CURL = (18, 16)
def curl(p, before, rise, run):
    """From p on in the line's own direction until `rise` px higher or lower, there level."""
    dx, dy = p[0] - before[0], p[1] - before[1]; m = (p[0] + dx * rise / dy, p[1] + rise); z = (m[0] + run, m[1])
    return [tuple((1 - t) ** 2 * p[k] + 2 * t * (1 - t) * m[k] + t * t * z[k] for k in (0, 1)) for t in (v / 30 for v in range(1, 31))]
MID = [(xat(OUT, Y0), Y0)] + cut(OUT, Y8 + .5, Y0 - .5) + [(xat(OUT, Y8), Y8)]
EDGE = curl(MID[0], MID[6], CURL[1], 12)[::-1] + MID + curl(MID[-1], MID[-7], -CURL[0], 12)
def reach(n):
    """A mark: where the edge is, how long and how high."""
    return xat(OUT, yr(n)), 24 if n in (0, TOP) else 20 if n % 2 else 38, 4 if n % 2 else 5
def arm(n, side, x):
    """Height of a mark's upper (-1) or lower (1) side at x."""
    x0, l, h = reach(n); a = xat(offset(EDGE, -2.2), yr(n) + side * h); return yr(n) + side * (1.1 + (h - 1.1) * max(0, (x0 + l - x) / (x0 + l - a)))
def line(b, pts, w, bright):
    """A line whose brightness changes along it: bright(y) from 0 to 1."""
    for i in range(len(pts) - 1): b.line(pts[i:i + 3], w, tuple(round(c * bright(pts[i][1])) for c in WHITE))
def marks(right):
    """Over the filling. Black where nothing may show through, the white outer line folding into each mark, the thin line beside it (yellow, then red,
    at the top), the grey inner line, both ends curling inwards until they are gone."""
    b = Pic(MB, 0); R, top, foot = MB[2], xat(OUT, Y8), xat(OUT, Y0)
    b.poly(side(OUT) + side(SECOND)[::-1], (0, 0, 0)); b.poly(side(IN) + [(R, Y8), (R, Y0)], (0, 0, 0))
    b.poly([(top, Y8), (top, MB[1]), (R, MB[1]), (R, Y8)], (0, 0, 0)); b.poly([(foot, Y0), (foot, MB[3]), (R, MB[3]), (R, Y0)], (0, 0, 0))
    b.poly([p for p in EDGE if p[1] >= Y0] + [(xat(IN, Y0), Y0), (xat(IN, Y0) + 5, Y0 + 15)], (20, 13, 17))
    t = Pic(MB, 0); u = lambda y: (Y0 - y) / (Y0 - Y8)     # the two thin lines let a little of the filling through: brighter where it is lit
    line(t, cut(IN, Y8, Y0), 2.6, lambda y: max(.12, min(1, (1.06 - u(y)) / .42)))
    def strip(pic, d, w, n0, n1, c):
        """A line d px beside the edge from n0 to n1, its ends slanted like the marks there, the same gap everywhere."""
        a, z = ([(xat(q, y / 8), y / 8) for y in range(round(yr(n1) * 8), round(yr(n0) * 8))] for q in (offset(EDGE, d + k * w / 2) for k in (-1, 1)))
        for q in (a, z): q[:] = [p for p in q if (n1 % 1 or p[1] > arm(n1, 1, p[0]) + 2.2) and (n0 % 1 or p[1] < arm(n0, -1, p[0]) - 2.2) and yr(n1) + 2 * (n1 % 1) <= p[1] <= yr(n0) - 2 * (n0 % 1)]
        pic.poly(a + z[::-1], c)
    for n in range(TOP - 1): strip(t, 11.5, 2.6, n, n + 1 if n < TOP - 2 else TOP - 1.5, WHITE)
    t.line([(xat(SECOND, Y0) - 1, Y0), (xat(IN, Y0) + 1, Y0)], 2.6, WHITE)
    strip(b, 11, 5.5, TOP - 1.5, TOP - 1, AMBER); strip(b, 11, 5.5, TOP - 1, TOP, RED)
    o, q = offset(EDGE, -2.2), offset(EDGE, 2.2)          # the edge in one piece; past the scale's ends it gets thinner and dimmer
    for k in range(len(EDGE) - 1):
        y = EDGE[k][1]; f = max(0, 1 - (Y8 - y) / CURL[0]) if y < Y8 else max(0, 1 - max(y - Y0, 0) / CURL[1]); w = .25 + .75 * f
        m = lambda a, c: (c[0] + (a[0] - c[0]) * w, c[1] + (a[1] - c[1]) * w); k2 = min(k + 2, len(EDGE) - 1)
        b.poly([m(o[k], EDGE[k]), m(o[k2], EDGE[k2]), m(q[k2], EDGE[k2]), m(q[k], EDGE[k])], tuple(round(c * f ** .6) for c in WHITE))
    for n in range(TOP + 1):                              # the marks: the edge folds in to a point and out again, a slit between that ends at the edge
        y = yr(n); x, l, h = reach(n); e = lambda v: (xat(o, v), v)
        b.poly([e(y - h), (x + l, y - 1.1), (x + l, y + 1.1), e(y + h)], WHITE)
        b.poly([e(y - 1.5), (x + l * .42, y - .2), (x + l * .42, y + .2), e(y + 1.5)], (0, 0, 0))
    im, l = b.done().convert('RGBA'), t.done().convert('RGBA'); l.putalpha(l.getchannel('A').point(lambda v: round(v * .72))); im.alpha_composite(l)
    return texts(flip(im), MR, lambda b: nums(b, True)) if right else texts(im, MB, lambda b: nums(b, False))
GAP = 15                                                  # from every number to the blade, px
def nums(b, mirrored):
    """Each number as far from the inner line as the others: measured from its own outline, at its closest point."""
    edge = np.array([(IN[0][0] + t * 5, Y0 + t * 15) for t in np.linspace(1, .05, 12)] + IN)      # with the dark foot under 0
    if mirrored: edge[:, 0] = 1920 - edge[:, 0]
    for n in range(TOP + 1):
        g = Pic((0, 0, 100, 100), 0); g.text(50, 50, str(n), 'BladeWide.ttf', 42, WHITE); v, u = np.nonzero(np.asarray(g.done().convert('RGBA'))[:, :, 3] > 127)
        if n == 1: v, u = (q.ravel() for q in np.mgrid[v.min():v.max() + 1, u.min():u.max() + 1])      # as a full block: by its thin stem it would stand too close
        v = v + .5 - 50 + yr(n); u = u + .5 - 50
        gap = lambda x: np.hypot(u[:, None] + x - edge[None, :, 0], v[:, None] - edge[None, :, 1]).min()
        m = float(np.interp(yr(n), edge[::-1, 1], edge[::-1, 0]))
        for x in np.arange(m, m + (-90 if mirrored else 90), -.25 if mirrored else .25):      # from the line outwards, to the first place with room
            side_ok = ((u + x < np.interp(v, edge[::-1, 1], edge[::-1, 0])) if mirrored else (u + x > np.interp(v, edge[::-1, 1], edge[::-1, 0]))).all()
            if side_ok and gap(x) >= GAP: break
        b.text(x, yr(n), str(n), 'BladeWide.ttf', 42, WHITE)
def keep(im, box, mirrored):
    """A bracket's picture, see-through where the pane stands over its box."""
    m = Image.new('L', ((box[2] - box[0]) * K, (box[3] - box[1]) * K)); P = [(1920 - x, y) for x, y in PANE] if mirrored else PANE
    ImageDraw.Draw(m).polygon([((x - box[0]) * K, (y - box[1]) * K) for x, y in P], fill=255)
    m = m.filter(ImageFilter.MaxFilter(13)).resize((box[2] - box[0], box[3] - box[1]), Image.BOX); im = im.convert('RGBA'); im.putalpha(ImageChops.multiply(im.getchannel('A'), ImageChops.invert(m))); return im
def texts(im, box, draw):
    b = Pic(box, 0); draw(b); im = im.convert('RGBA'); im.alpha_composite(b.done().convert('RGBA')); return im

GR, MR, OB = mbox(GB), mbox(MB), mbox(FB); CB = mbox(HOLE)
g = pane().done().convert('RGBA'); d = dark(); save('blades_dark_l', d); save('blades_dark_r', flip(d))
for n, t in TILES.items():
    c = g.crop((t[0] - GB[0], t[1] - GB[1], t[2] - GB[0], t[3] - GB[1])); save('blades_pane_l' + n, c); save('blades_pane_r' + n, flip(c))
for n, right in (('l', False), ('r', True)): save('blades_marks_' + n, marks(right))
lit = crescent().done().convert('RGBA'); lit.putalpha(lit.getchannel('A').point([round(255 * (a / 255) ** 2.2) for a in range(256)]))      # the pointer stays bright through it
def framed(im, mirrored):
    im, l = im.convert('RGBA'), (flip(lit) if mirrored else lit).convert('RGBA'); l.alpha_composite(im); l = keep(l, OB if mirrored else FB, mirrored); return l.crop((0, 0, 162, 220) if mirrored else (16, 0, 178, 220))
FP, OP = (100, 418, 262, 638), (1658, 418, 1820, 638); save('blades_fuel', framed(dial(False, None).done(), False))
def oil(b):
    for (f, c), t, dx in zip(LAB, ('150', '100', '50'), (6, 6, 2)): b.text(1920 - c[0] - dx, c[1], t, 'BladeSmall.ttf', 33, WHITE)
save('blades_oil', framed(texts(flip(dial(True, None).done()), OB, oil), True))
mid = middle().convert('RGB'); ML, MI = (720, 380, 1200, 396), (1061, 432, 1113, 484)      # the divider and the lines by the gear
for n, b in (('middle', ML), ('lines', MI)): save('blades_' + n, mid.crop((b[0] - 720, b[1] - 374, b[2] - 720, b[3] - 374)))
a = np.asarray(bars(BARS).done().convert('RGB')).astype(int); lum = a.max(2, keepdims=True); BX = 26        # coolant and boost, see-through between, moved into the pane
save('blades_bars', Image.fromarray(np.dstack([a * 255 / np.maximum(lum, 1), lum]).clip(0, 255).round().astype('uint8'), 'RGBA'))

# the glass without a map: grey, lighter towards the top and the blade
q = 4; Y, X = np.mgrid[0:(HOLE[3] - HOLE[1]) // q, 0:(HOLE[2] - HOLE[0]) // q].astype(float); Y /= Y.max(); X /= X.max()
v = (1 - Y) ** 1.3 * (.55 + .45 * X); save('blades_glass', Image.fromarray(np.dstack([15 + 47 * v, 14 + 44 * v, 18 + 51 * v, v * 0 + 255]).round().astype('uint8'), 'RGBA'))
# the cover, half size: dimmed behind the small cover, more so under the song's name; without a cover the same glass
Y, X = np.mgrid[0:(CB[3] - CB[1]) // 2, 0:(CB[2] - CB[0]) // 2].astype(float); t = np.clip((Y * 2 + CB[1] - 348) / 44, 0, 1); t = t * t * (3 - 2 * t); Y /= Y.max(); X /= X.max()
b = Pic(HOLE); b.clear([(x + 1, y) for x, y in side(OUT)] + [(HOLE[2] + 9, Y8), (HOLE[2] + 9, Y0)]); m = np.asarray(flip(b.a.resize((X.shape[1], X.shape[0]), Image.BOX)))      # not inside the blade
v = (1 - Y) ** 1.3 * (1 - .45 * X); save('blades_cover', Image.fromarray(np.dstack([(.45 - .27 * t) * 255, (15 + 47 * v) / 128 * 255, v * 0, m]).round().astype('uint8'), 'RGBA'))

# the filling follows the thin line: a hyperbola, as the shader draws it
Q = np.array([p for p in SECOND if Y8 <= p[1] <= Y0]); CV = None
for y0 in range(260, 420, 4):
    for s in range(5, 160, 5):
        A = np.stack([np.ones(len(Q)), Q[:, 1] - y0, np.hypot(Q[:, 1] - y0, s)], 1); c = np.linalg.lstsq(A, Q[:, 0], rcond=None)[0]; e = abs(A @ c - Q[:, 0]).max()
        if CV is None or e < best: best, CV = e, [round(float(v), 4) for v in c] + [y0, s]
print('filling off the line by at most %.1f px' % best)
# ---- the small gauges, the numbers and their units
PARTS = []
def w(id, type, x, y, ww, h, z, conn=0, **k): PARTS.append(dict(id=id, type=type, z=z, x=round(x), y=round(y), w=round(ww), h=round(h), **({'conn': conn} if conn else {}), **k))
MC = (2 * CX - C[0], C[1])
def G(sig, mn, mx, c, st, sw, **k): return dict(signal=sig, min=mn, max=mx, center=[round(c[0], 1), round(c[1], 1)], start=st, sweep=sw, **k)
fu, oi = ('fuel', 0, 1, C, A0, SW), ('oil', 50, 150, MC, 180 - A0, -SW)
for n, b, g in (('fuel', FB, fu), ('oil', OB, oi)):
    w('lit_' + n, 'gauge', b[0], b[1], b[2] - b[0], b[3] - b[1], 1, **G(*g, band=[20, 190, 0], colors=['dial', 'dial']))
for n, x0, x1, y, *r in BARS:
    sg, mn, mx, col = r[5:]
    w('live_' + n, 'level', x0 - 14, y - 14, x1 - x0 + 22, 24, 6, 1, signal=sg, min=mn, max=mx, **{'from': x0, 'to': x1 - 2}, lying=True, track=[y - 6, y + 6] if col == 'lit' else [y - 3, y + 4], lean=.75, mark=4.5 if col == 'lit' else 5, markColor=col, fillColor='lit' if col == 'lit' else 'dial')
def t(id, s, f, col, x, y, ww, h, al='left', **k): w(id, 'text', x, y, ww, h, 5, 3, text=s, font=f, color=col, align=al, **k)
t('gear', '{{gear}}', 'k_gear', 'fg', 850, 423, 220, 68, 'center', hotWhen='now'); t('speed', '{{speed}}', 'k_speed', 'fg', 760, 266, 400, 100, 'center')
t('speed_u', '{{u:speedLc}}', 'k_unit', 'dim', 1150, 335, 80, 36)
t('rpm_u', '1/min x1000', 'i_m25', 'dim', 1334, 566, 170, 36)
t('oil_u', '{{u:temp}}', 'k_unit', 'dim', 1822, 552, 50, 36); w('oilcan', 'icon', 1822, 592, 38, 22, 5, 3, icon='oilcan', color='dim')
w('pump2', 'icon', 220, 672, 30, 32, 5, 3, icon='fuel', color='dim', stripRow='l')
t('range', '{{range}} ', 'k_val', 'fg', 256, 670, 84, 36, 'right', stripRow='l'); t('range_u', '{{u:distLc}}', 'k_unit', 'dim', 342, 670, 50, 36, stripRow='l')
t('time', '{{time}}', 'k_val', 'fg', 440, 670, 110, 36, stripRow='l')
t('out', '{{ambient}}', 'k_val', 'fg', 1480, 670, 96, 36, 'right', stripRow='r'); t('out_u', '{{u:temp}}', 'k_unit', 'dim', 1584, 670, 50, 36, stripRow='r')
# each text box as tall as its baked font, centred where the photo has it
def fit(name):
    m = json.load(open(os.path.join(HUD, 'fonts', name + '.json'))); return m
for q in PARTS:
    if q['type'] == 'text':
        try: m = fit(q['font']); q['y'] = round(q['y'] + q['h'] / 2 - m['cellHeight'] / 2 + (0)); q['h'] = m['cellHeight']
        except FileNotFoundError: pass
by = {q['id']: q for q in PARTS}                               # the small units stand on their numbers' line
for u, n in (('range_u', 'range'), ('out_u', 'out')):
    try: by[u]['y'] = by[n]['y'] + fit(by[n]['font'])['baseline'] - fit(by[u]['font'])['baseline']
    except FileNotFoundError: pass

# ---- the layout
W = Widgets(); box = lambda b: (b[0], b[1], b[2] - b[0], b[3] - b[1])
W.back(list(box(HOLE)), 'blades')
W.add('glass', 'picture', *box(HOLE), 1, 1, picture='blades_glass', own=True, toggle='!mapUp')
W.add('cover_big', 'cover', *box(CB), 1, 1, mask='blades_cover', own=True, tile='dim')
for s, g, b in (('l', GB, MB), ('r', GR, MR)):
    L = s == 'l'; cv = CV
    for n, t in TILES.items(): W.add('pane_' + s + n, 'picture', *box(t if L else mbox(t)), 2 + 'abc'.index(n), 2, picture='blades_pane_' + s + n)
    W.add('dark_' + s, 'picture', *box(b), 5, 0 if L else 2, picture='blades_dark_' + s, own=True)
    W.add('live_' + s, 'level', b[0], Y8, b[2] - b[0], Y0 - Y8, 6, 0, signal='rpm', min=0, max=TOP * 1000, **{'from': Y0, 'to': Y8}, mark=10, glow=[70, -.62], heat=[4500, 5000], fillColor='dim', curve=cv if L else [1920 - cv[0], -cv[1], -cv[2]] + cv[3:], reach=[0, 84, 1 if L else -1])
    W.add('marks_' + s, 'picture', *box(b), 7, 2, picture='blades_marks_' + s)
for p in PARTS:
    if p['id'] in ('lit_fuel', 'lit_oil'): W.append(dict(p, z=8, conn=1, x=(FP if p['id'] == 'lit_fuel' else OP)[0], w=162, needle=[14, 190, 3.2, 3.2], needleColor='needle'))
    elif p['id'] in ('live_coolant', 'live_boost'): W.append({**p, **{k: p[k] + BX for k in ('x', 'from', 'to')}, 'z': 10, 'conn': 1, 'toggle': '!mapUp'})
    elif p['id'] == 'gear': W.append(dict(p, x=860, w=200, z=9, conn=3))
    elif p['id'] == 'oilcan': W.append(dict(p, x=1822, y=586, w=46, h=42, z=9, conn=3))
    elif p['type'] in ('text', 'icon'): W.append(dict(p, z=9, **({} if 'stripRow' in p else dict(conn=3))))
W.add('middle', 'picture', *box(ML), 9, 3, picture='blades_middle'); W.add('lines', 'picture', *box(MI), 9, 3, picture='blades_lines')
W.add('bars', 'picture', 244 + BX, 209, 238, 221, 9, 2, picture='blades_bars', toggle='!mapUp')
W.add('pic_fuel', 'picture', *box(FP), 9, 3, picture='blades_fuel'); W.add('pic_oil', 'picture', *box(OP), 9, 3, picture='blades_oil')
c = 1516; N = dict(showWhen='media')
W.add('cover', 'cover', c - 80, 184, 160, 160, 9, 1, radius=6, tile='track', color='dim')
W.add('song_title', 'text', c - 136, 372, 272, 35, 9, 3, text='{{mediaTitle}}', font='bx_title', color='fg', align='center', ellipsis=True, **N)
W.add('song_artist', 'text', c - 120, 410, 240, 27, 9, 3, text='{{mediaArtist}}', font='bx_artist', color='fg', align='center', ellipsis=True, **N)
W.add('song_bar', 'meter', c - 90, 456, 180, 5, 9, 1, signal='mediaPct', min=0, max=100, segments=45, gap=0, colors=['needle'] * 3, **N)
W.add('song_none', 'text', c - 125, 380, 250, 28, 9, 3, text='Nothing playing', font='h_label', color='dim', align='center', showWhen='!media')
layout('blades', 'Blades', 'blades', W)
P = Image.new('L', (1920, 720)); d = ImageDraw.Draw(P); d.polygon(PANE, fill=255); d.polygon(side(OUT) + [(900, Y8), (900, Y0)], fill=0); ys, xs = np.nonzero(np.asarray(P)); print('seen of the map: x %d to %d, y %d to %d, middle %.1f %.1f' % (xs.min(), xs.max(), ys.min(), ys.max(), xs.mean(), ys.mean()))
