#!/usr/bin/env python3
"""Writes the Blades theme: hud/layouts/blades.json and its pictures. Traced from a photo of the real cluster (there 0 to 8, here 0 to 6, on two
blades, bracket gauges for fuel and oil, slim lines for coolant, boost, torque and power). Needs Pillow.
Run tools/make_blade_font.py first, tools/bake_fonts.py my_cluster after."""
import json, math, os
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
from dial_png import png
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

# ---- the left blade, bottom to top (the right one is its mirror)
OUT = smooth([(669, 618)] and [(px(c)[0], Y0 + (Y8 - Y0) * v / 8) for v, c in enumerate([(1312, 0), (1245, 0), (1185, 0), (1128, 0), (1088, 0), (1130, 0), (1225, 0), (1322, 0), (1430, 0)])])
IN = smooth([(px((x, 0))[0], Y0 + (Y8 - Y0) * v / 8) for v, x in ((0, 1425), (1, 1382), (2, 1340), (3, 1294), (4, 1262), (5, 1290), (6, 1368), (7, 1432), (8, 1490))])
yv = lambda v: Y0 + (Y8 - Y0) * v / 8
TOP, REDLINE = 6, 5                                       # the scale: 0 to 6 (x1000), red from 5 (the photo: 0 to 8)
yr = lambda n: Y0 + (Y8 - Y0) * n / TOP
def scale():                                              # the numbers: (text, x, y), beside the inner line as in the photo
    gaps = (65, 77, 106, 82, 72)
    for n in range(TOP + 1):
        u = n / TOP * 4; i = min(3, int(u)); gap = gaps[i] + (gaps[i + 1] - gaps[i]) * (u - i)
        yield str(n), xat(IN, yr(n)) + px((gap, 0))[0] - px((0, 0))[0] + 2, yr(n) - (4 if n == 0 else 0)
def cut(line, y1, y0): return [p for p in line if y1 <= p[1] <= y0]
def blade(acc):
    b = Pic((500, 60, 760, 612))
    q = offset(OUT, 8)
    b.clear([(xat(q, Y0) - 3, Y0)] + cut(q, Y8, Y0) + [(xat(q, Y8), Y8)] + list(reversed(cut(IN, Y8, Y0))))
    # the inner line, faint at both ends
    pts = cut(IN, Y8, Y0)
    for i in range(len(pts) - 1):
        f = max(.16, 1 - abs((pts[i][1] - yv(4)) / (Y0 - Y8) * 1.9)); b.line(pts[i:i + 2], 2.2, tuple(round(c * f * .8) for c in WHITE))
    b.line([(xat(IN, Y0), Y0), (xat(OUT, Y0) + 14, Y0)], 2.5, (150, 151, 164))
    # the coloured band: unbroken, snug against the white edge; the marks are drawn over it
    lo, hi = OUT[0], OUT[-1]; long = [(lo[0] + 12 * (lo[0] - OUT[4][0]) / 10, lo[1] + 12 * (lo[1] - OUT[4][1]) / 10)] + OUT + [(hi[0] + 12 * (hi[0] - OUT[-5][0]) / 10, hi[1] + 12 * (hi[1] - OUT[-5][1]) / 10)]
    inner = offset(long, 9.1); side = lambda l: [(xat(l, Y0), Y0)] + cut(l, Y8, Y0) + [(xat(l, Y8), Y8)]
    b.poly(side(long) + side(inner)[::-1], acc)
    # the white edge: one line that runs on past both ends, red from the red line, thinner and dimmer until it is gone
    edge = cut(OUT, Y8, Y0); (x0, y0), (x1, y1) = edge[0], edge[4]; (x8, y8), (x7, y7) = edge[-1], edge[-5]
    low, high = math.hypot(x0 - x1, y0 - y1), math.hypot(x8 - x7, y8 - y7); N = 30
    tail = [(x0 + (x0 - x1) / low * 19 * i / N + 2.5 * (i / N) ** 2, y0 + (y0 - y1) / low * 19 * i / N) for i in range(N, 0, -1)]
    tip = [(x8 + (x8 - x7) / high * 19 * i / N + 2.5 * (i / N) ** 2, y8 + (y8 - y7) / high * 19 * i / N) for i in range(1, N + 1)]
    run = tail + edge + tip
    for i in range(len(run) - 1):
        y = run[i][1]; f = 1 - .4 * min(1, max(0, abs((y - yv(4)) / (Y0 - yv(4))) - .7) / .3)
        t = max(0, 1 - (N - i) / N if i < N else 1 - (i - N - len(edge)) / N if i >= N + len(edge) else 1)
        b.line(run[i:min(len(run), i + 3)], 1.2 + 3.8 * t ** .7, tuple(round(c * (1 if y < yr(REDLINE) else f) * t) for c in (RED if y < yr(REDLINE) else WHITE)))
    for h in range(2 * TOP + 1):                          # the marks grow out of the edge: long at the numbers, short at the halves
        n = h / 2; y = yr(n); x = xat(OUT, y)
        if h in (0, 2 * TOP): b.line([(x, y), (x + 16, y)], 2.5, (136, 136, 145) if h == 0 else RED); continue
        l = 21 if h % 2 else 38; c = RED if n > REDLINE else WHITE
        if n == REDLINE:                                  # the edge changes colour on a level line
            l0, l1 = offset(OUT, -2.5), offset(OUT, 2.5)
            b.poly([(xat(l0, y - 12), y - 12), (xat(l1, y - 12), y - 12), (xat(l1, y - 1.6), y - 1.6), (xat(l0, y - 1.6), y - 1.6)], RED)
        top = [(xat(offset(OUT, -2.5), y - 1.6), y - 1.6)] if n == REDLINE else [(xat(OUT, y - 9), y - 9), (x + 8, y - 2.6)]     # flat where the red begins
        b.poly(top + [(x + l, y - 1.6), (x + l, y + 1.6), (x + 8, y + 2.6), (xat(OUT, y + 9), y + 9)], c)
    for t, x, y in scale(): b.text(x, y, t, 'BladeWide.ttf', 42, WHITE)
    return b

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

pics = {}
def flip(im): return im.transpose(Image.FLIP_LEFT_RIGHT)
def mbox(b): return (2 * CX - b[2], b[1], 2 * CX - b[0], b[3])
def text_on(im, box, items):                              # texts over a mirrored picture
    b = Pic(box, 0)
    for f in items: f(b)
    t = b.done(); im = im.convert('RGBA'); im.alpha_composite(t); return im
def add(name, box, make, eco=True):
    for suf, acc in (('', RED), ('_blades_eco', BLUE)) if eco else (('', RED),): pics[name + suf] = make(acc)
    pics.setdefault('box', {})[name] = box
def right_blade(acc):
    b = blade(acc); im = flip(Pic.done(b)); return im
def nums(b):
    for t, x, y in scale(): b.text(2 * CX - x, y, t, 'BladeWide.ttf', 42, WHITE)
_text = Pic.text
def bare(f, *a):                                          # the same artwork without its texts
    Pic.text = lambda *x, **k: None
    try: return f(*a)
    finally: Pic.text = _text
LB = (500, 60, 760, 612); RB = mbox(LB); OB = mbox(FB)
add('left', LB, lambda a: blade(a).done())
add('right', RB, lambda a: text_on(flip(bare(blade, a).done()), RB, [nums]))
add('fuel_lit', FB, lambda a: crescent().done(), False); add('oil_lit', OB, lambda a: flip(crescent().done()), False)
add('fuel', FB, lambda a: dial(False, a).done(), False)
def oil_text(b):
    for (f, c), t, dx in zip(LAB, ('150', '100', '50'), (6, 6, 2)): b.text(2 * CX - c[0] - dx, c[1], t, 'BladeSmall.ttf', 33, WHITE)
add('oil', OB, lambda a: text_on(flip(dial(True, a).done()), OB, [oil_text]), False)
BARS = [('coolant', 266, 452, 271, '°C', ['70', '100', '130'], [.5, .75], .75, ic_coolant, 'coolant', 70, 130, 'lit'),
        ('boost', 266, 452, 384, 'bar', ['0.0', '1.0', '2.0'], [.5], None, ic_turbo, 'boost', 0, 2, 'lit'),
        ('torque', 1446, 1672, 271, 'Nm', ['0', '200', '400'], [.25, .5, .75], None, None, 'torquePct', 0, 100, 'needle'),
        ('power', 1446, 1672, 384, 'kW', ['0', '80', '160'], [.25, .5, .75], None, None, 'powerPct', 0, 160 / 1.4, 'needle')]
def bars(two):
    b = Pic((two[0][1] - 22, 209, two[0][2] + 30, 430))
    for n, x0, x1, y, u, lab, parts, red, ic, *_ in two: bar(b, x0, x1, y, u, lab, parts, red, ic)
    return b
for n, two in (('bars_l', BARS[:2]), ('bars_r', BARS[2:])): add(n, bars(two).b, lambda a: bars(two).done(), False)
MB = (720, 374, 1200, 492)
def middle(a):
    b = Pic(MB); y = 388; b.line([(794, y), (1124, y)], 2.2, (104, 105, 116))
    for s in (1, -1):
        X = lambda x: x if s > 0 else 2 * CX - x
        b.poly([(X(742), y - 4), (X(780), y - 4), (X(787), y + 3.5), (X(748), y + 3.5)], WHITE); b.poly([(X(726), y - 3), (X(738), y - 3), (X(743), y + 2), (X(732), y + 1)], (150, 151, 164))
    for i, y in enumerate((440, 459, 476)): b.poly([(1062, y - 5 + i), (1092 + 3 * i, y - 5 + i), (1110, y + 5), (1110, y + 9 - i), (1090 + 3 * i, y + 3 - i / 2), (1062, y + 3 - i / 2)], (168, 169, 192))
    return b.done()
add('middle', MB, middle, False)

W = []
def w(id, type, x, y, ww, h, z, conn=0, **k): W.append(dict(id=id, type=type, z=z, x=round(x), y=round(y), w=round(ww), h=round(h), **({'conn': conn} if conn else {}), **k))
w('back', 'grad', 0, 0, 1920, 660, 0, colors=['bg', 'bg'], span=[0, 720])
for s, x, n in (('l', 0, 1380), ('r', 1460, 460)): w('strip_' + s, 'grad', x, 660, n, 60, 0, colors=['bg', 'bg'], span=[0, 720], stripRow=s)
for n, b in (('left', LB), ('right', RB)): w('live_' + n, 'level', b[0], Y8, b[2] - b[0], Y0 - Y8, 1, signal='rpm', min=0, max=TOP * 1000, **{'from': Y0, 'to': Y8}, mark=10, glow=[60, .5], heat=[1500, 4500])
MC = (2 * CX - C[0], C[1])
def G(sig, mn, mx, c, st, sw, **k): return dict(signal=sig, min=mn, max=mx, center=[round(c[0], 1), round(c[1], 1)], start=st, sweep=sw, **k)
fu, oi = ('fuel', 0, 1, C, A0, SW), ('oil', 50, 150, MC, 180 - A0, -SW)
for n, b, g in (('fuel', FB, fu), ('oil', OB, oi)):
    w('lit_' + n, 'gauge', b[0], b[1], b[2] - b[0], b[3] - b[1], 1, **G(*g, band=[20, 190, 0], colors=['dial', 'dial']))
    w('pointer_' + n, 'gauge', b[0], b[1], b[2] - b[0], b[3] - b[1], 3, 1, **G(*g, needle=[30, 190, 3.2, 3.2], needleColor='needle'))
for n, x0, x1, y, *r in BARS:
    sg, mn, mx, col = r[5:]
    w('live_' + n, 'level', x0 - 14, y - 14, x1 - x0 + 22, 24, 6, 1, signal=sg, min=mn, max=mx, **{'from': x0, 'to': x1 - 2}, lying=True, track=[y - 6, y + 6] if col == 'lit' else [y - 3, y + 4], lean=.75, mark=4.5 if col == 'lit' else 5, markColor=col, fillColor='lit' if col == 'lit' else 'dial')
Z = dict(fuel=4, oil=4, bars_l=5, bars_r=5)
for n, b in pics.pop('box').items(): w('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], Z.get(n, 2), 1 if n.endswith('_lit') else 2, picture='blades_' + n)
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
for q in W:
    if q['type'] == 'text':
        try: m = fit(q['font']); q['y'] = round(q['y'] + q['h'] / 2 - m['cellHeight'] / 2 + (0)); q['h'] = m['cellHeight']
        except FileNotFoundError: pass
by = {q['id']: q for q in W}                               # the small units stand on their numbers' line
for u, n in (('range_u', 'range'), ('out_u', 'out')):
    try: by[u]['y'] = by[n]['y'] + fit(by[n]['font'])['baseline'] - fit(by[u]['font'])['baseline']
    except FileNotFoundError: pass
json.dump(dict(schemaVersion=2, name='Blades', theme='blades', packWaste=2, _about='Made by tools/gen_blades.py (edit that and run it again).', widgets=W), open(os.path.join(HUD, 'layouts', 'blades.json'), 'w'), indent=1, ensure_ascii=False)
for n, im in pics.items(): json.dump(png(im), open(os.path.join(HUD, 'pictures', 'blades_%s.json' % n), 'w'), separators=(',', ':'))
print(len(W), 'widgets', len(pics), 'pictures')
