#!/usr/bin/env python3
"""Writes Facet: two open hexagons, a cool one for the speed and a red one for the revs, dark facets inside them, small
slanted gauges for fuel and oil. The two big pictures are see-through where something moves beneath them: the bands,
the small gauges and the numbers, which light up as the marker passes. Needs Pillow and numpy. Run tools/bake_fonts.py my_cluster after."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from gen_map_themes import FS, Widgets, layout, save
K = 4
B = (84, 40, 1836, 660)                                   # both pictures together; they meet in the middle
Y0, Y1 = 84, 612
X = lambda x: 960 + (x - 1051) * 1.05                     # from the reference photo's pixels to the panel's
Y = lambda y: 84 + (y - 148) * 1.12
TOP, BEND, FOOT = (303, Y0), (190, 288), (363, Y1)        # the speed's edge; the revs mirror it
BAND = 82                                                 # px from the edge to the band's inner line, along x
KMH = [0, 30, 60, 90, 120, 150, 180, 220, 260]            # evenly spaced, so the last two steps are 40
YA, YB = 597, 114                                         # where 0 and the top value stand
ky = lambda i, n: YA + (YB - YA) * i / n
WHITE, WARN, RED = (244, 246, 250), (255, 222, 120), (255, 32, 58)
BLUE = dict(rim=(168, 208, 255), band=(0, 44, 190), num=(120, 185, 255))
REDS = dict(rim=RED, band=(96, 8, 30), num=(255, 140, 190))
MODES = {'': (BLUE, REDS, (10, 32, 196)), '_sport': (dict(rim=(255, 178, 170), band=(120, 10, 24), num=(255, 170, 160)), REDS, (132, 8, 26)),
         '_eco': (dict(rim=(170, 236, 255), band=(0, 74, 150), num=(130, 215, 255)), dict(rim=(58, 150, 255), band=(0, 40, 120), num=(130, 185, 255)), (0, 62, 138))}

def ex(y): return TOP[0] + (BEND[0] - TOP[0]) * (y - TOP[1]) / (BEND[1] - TOP[1]) if y < BEND[1] else BEND[0] + (FOOT[0] - BEND[0]) * (y - BEND[1]) / (FOOT[1] - BEND[1])
def rounded(pts, closed=False):
    """[(x, y, how far from the corner it starts to turn)] as a dense path."""
    out, n = [], len(pts)
    for i, (x, y, r) in enumerate(pts):
        if not r or (not closed and i in (0, n - 1)): out.append((x, y)); continue
        (ax, ay, _), (bx, by, _) = pts[i - 1], pts[(i + 1) % n]; da, db = math.hypot(ax - x, ay - y), math.hypot(bx - x, by - y)
        p, q = (x + (ax - x) * r / da, y + (ay - y) * r / da), (x + (bx - x) * r / db, y + (by - y) * r / db)
        for k in range(13):
            t = k / 12; out.append(((1 - t) ** 2 * p[0] + 2 * t * (1 - t) * x + t * t * q[0], (1 - t) ** 2 * p[1] + 2 * t * (1 - t) * y + t * t * q[1]))
    return out

class Canvas:
    def __init__(s, box):
        s.box = box; s.w, s.h = box[2] - box[0], box[3] - box[1]
        s.im = Image.new('RGB', (s.w * K, s.h * K)); s.al = Image.new('L', s.im.size, 255); s.flip = False
    def P(s, pts): return [(((1920 - x if s.flip else x) - s.box[0]) * K, (y - s.box[1]) * K) for x, y in pts]
    def poly(s, pts, col, a=255): ImageDraw.Draw(s.im).polygon(s.P(pts), fill=col); ImageDraw.Draw(s.al).polygon(s.P(pts), fill=a)
    def line(s, pts, w, col, a=255):
        """w: px, or a function of how far along (0..1)."""
        d, m = ImageDraw.Draw(s.im), ImageDraw.Draw(s.al); f = w if callable(w) else lambda t: w; c = col if callable(col) else lambda t: col
        L = [math.dist(p, q) for p, q in zip(pts, pts[1:])]; tot, run = sum(L), 0
        for (p, q), l in zip(zip(pts, pts[1:]), L):
            n = max(1, int(l * 2))
            for i in range(n + 1):
                t = (run + l * i / n) / tot; (x, y), = s.P([(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)]); r = f(t) * K / 2
                d.ellipse([x - r, y - r, x + r, y + r], fill=c(t)); m.ellipse([x - r, y - r, x + r, y + r], fill=a)
            run += l
    def text(s, x, y, t, size, col, anchor, a=255):
        fo = ImageFont.truetype(os.path.join(FS, 'BladeWide.ttf'), size * K); bb = fo.getbbox('0', anchor='ls'); (X_, Y_), = s.P([(x, y)]); Y_ -= (bb[1] + bb[3]) / 2
        if s.flip: anchor = {'l': 'r', 'r': 'l'}[anchor]
        ImageDraw.Draw(s.im).text((X_, Y_), t, font=fo, fill=col, anchor=anchor + 's')
        m = Image.new('L', s.al.size); ImageDraw.Draw(m).text((X_, Y_), t, font=fo, fill=255, anchor=anchor + 's'); s.al.paste(a, (0, 0), m)
    def shaded(s, pts, col, k0, k1):
        """A facet: from k0 at its upper left to k1 at its lower right."""
        m = Image.new('L', s.im.size); ImageDraw.Draw(m).polygon(s.P(pts), fill=255); bx = m.getbbox(); m = m.crop(bx); w, h = m.size
        yy, xx = np.mgrid[0:h, 0:w]; t = (yy / h * .7 + (1 - xx / w if s.flip else xx / w) * .3)[..., None]
        s.im.paste(Image.fromarray((np.array(col) * (k0 + (k1 - k0) * t)).clip(0, 255).astype('uint8')), bx[:2], m)
    def done(s): im = s.im.resize((s.w, s.h), Image.BOX).convert('RGBA'); im.putalpha(s.al.resize((s.w, s.h), Image.BOX)); return im

def ph(*pts): return [(X(p[0]), Y(p[1])) + tuple(p[2:]) for p in pts]
def side(c, right, col, blue):
    c.flip = right; rim = col['rim']; dark = tuple(round(v * .55) for v in rim)
    # the light on the ground under the foot
    g = Image.new('RGB', (c.w * K, c.h * K)); x0, x1 = 362, 760
    for i in range(80):
        a, b = x0 + (x1 - x0) * i / 80, x0 + (x1 - x0) * (i + 1) / 80
        ImageDraw.Draw(g).polygon(c.P([(a, 630), (b + .5, 630), (b - 13.5, 656), (a - 14, 656)]), fill=tuple(round(v * (1 - i / 80) ** 1.6 * .85) for v in (col['band'] if not right else rim)))
    a = np.asarray(g).astype(float) * np.clip(1 - (np.arange(c.h * K) / K + c.box[1] - 630) / 26, 0, 1)[:, None, None]
    c.im = Image.fromarray(np.maximum(np.asarray(c.im), a.astype('uint8')))
    # the band, see-through: black by the edge, tinted further in
    outer = rounded([TOP + (0,), BEND + (26,), FOOT + (0,)]); E = rounded([TOP + (0,), BEND + (26,), FOOT + (22,), (FOOT[0] + 200, Y1, 0)])
    I = rounded([(TOP[0] + BAND + 60, Y0, 0), (TOP[0] + BAND, Y0, 20), (BEND[0] + BAND, BEND[1], 26), (FOOT[0] + BAND, Y1, 20), (FOOT[0] + BAND + 60, Y1, 0)])
    c.poly([(x + 3, y) for x, y in E[:-1]] + [(FOOT[0] + BAND + 20, Y1)] + I[-2:0:-1], (0, 0, 0), 40)
    g0 = [(x + 34, y) for x, y in outer]; g0[-1] = (FOOT[0] + 30, Y1)
    c.poly(g0 + I[-2:0:-1], col['band'], 118)
    # marks and numbers
    vals = [str(v) for v in (range(7) if right else KMH)]; n = len(vals) - 1
    for i, v in enumerate(vals):
        y = ky(i, n); x = ex(y)
        if i: c.line([(x + 14, y), (x + 25, y)], 2.6, rim)
        c.text(x - 20, y, v, 36, col['num'], 'r', 165)
    if right:                                             # the red line's warning marks, 5 to 6
        for i in range(6):
            a, b = ky(5 + i / 6 + .025, 6), ky(5 + (i + 1) / 6 - .025, 6); c.line([(ex(a) + 19, a), (ex(b) + 19, b)], 3.6, WARN if i < 3 else (255, 150, 60))
    # the frame: the inner line, then the thick edge that thins out towards the foot and runs on
    c.line(I, 2.6, rim)
    path = [(x + 6, y) for x, y in rounded([TOP + (0,), BEND + (26,), (ex(570), 570, 0)])]
    c.line(path, lambda t: 14 - 7 * t, rim)
    if right and rim != RED: a, b = ky(5, 6), Y0; c.line([(ex(a) + 6, a), (ex(b) + 6, b)], 13, RED)
    foot = rounded([(ex(560) + 6, 560, 0), (FOOT[0] + 4, Y1 - 2, 22), (FOOT[0] + 200, Y1 - 2, 0)])
    c.line(foot, 7, rim)
    c.line([(TOP[0] + 2, Y0), ph((776, 148))[0]], lambda t: 5 - 2 * t, rim if not (right and rim != RED) else RED)
    if right: tail = [(FOOT[0] + 190, Y1 - 2)] + [(1920 - x, y) for x, y in ph((1150, 0), (1018, 390))]; tail[1] = (tail[1][0], Y1 - 2)
    else: tail = [(FOOT[0] + 190, Y1 - 2), (X(1060), Y1 - 2)] + ph((1083, 577), (880, 230))
    c.line(tail, lambda t: 7 - 4.4 * min(1, t * 1.6), rim)
    ImageDraw.Draw(c.im).rectangle([0, 0, c.w * K, (Y0 - 3 - c.box[1]) * K], fill=0)
    # the facets and their fine lines
    F = [((527, 185, 26), (632, 185, 0), (536, 356, 0), (436, 356, 0)), ((640, 185, 0), (696, 185, 26), (765, 313, 0), (569, 313, 0))]
    F += [((778, 317, 0), (890, 317, 24), (1040, 580, 0), (930, 580, 0)), ((565, 398, 0), (818, 398, 0), (920, 580, 0), (672, 580, 24))] if not right else \
         [((777, 317, 0), (882, 317, 24), (980, 492, 14), (930, 580, 0)), ((557, 398, 0), (812, 398, 0), (914, 580, 0), (662, 580, 24))]
    for i, f in enumerate(F): c.shaded(rounded(ph(*f), True), blue, *((.45, .72), (.55, .85), (.6, .95), (.6, 1))[i])
    fine = tuple(round(v + (150 - v) * .28) if j < 2 else min(255, v + 40) for j, v in enumerate(blue))
    for a, b in (((710, 222), (660, 312)), ((906, 350), (776, 579)), ((607, 400), (586, 436)), ((716, 400), (793, 545))): c.line(ph(a, b), 1.4, fine)
    # the small gauge: see-through too, a thin line along it
    bar = lambda t, x: ph((475 + 95 * t + x, 435 + 167 * t))[0]
    c.poly([bar(0, 7), bar(0, 24), bar(1, 24), bar(1, 7)], (150, 165, 210), 90)
    for t in (.25, .5, .75): c.line([bar(t, 5), bar(t, 26)], 2, (0, 0, 0))
    c.line([bar(0, 2), bar(1, 2)], 2, WHITE)
    if right: c.line([bar(0, 2), bar(.12, 2)], 3, RED)
    for t, v in ((0.05, '150' if right else '1'), (.5, '100' if right else '1/2'), (.95, '50' if right else '0')): q = bar(t, 33); c.text(q[0], q[1], v, 27, WHITE, 'l')

def facet():
    M = (770, 649, 1150, 705)
    for mode, (l, r, blue) in MODES.items():
        c = Canvas(B); side(c, False, l, blue); side(c, True, r, blue); im = c.done(); mid = 960 - B[0]
        save('facet_left_facet' + mode, im.crop((0, 0, mid, c.h))); save('facet_right_facet' + mode, im.crop((mid, 0, c.w, c.h)))
        c = Canvas(M); q = [(796, 852, 838, 770), (858, 958, 932, 844), (964, 1068, 1036, 938), (1074, 1148, 1122, 1042)]
        for a, b, d, e in q: c.shaded([(a, 650), (b, 650), (d, 704), (e, 704)], blue, .5, .85)
        save('facet_mode_facet' + mode, c.done())
    W = Widgets(); W.back([0, 0, 0, 0], ''); W[0] = {k: v for k, v in W[0].items() if not k.startswith('hole') and k != 'mapLayout'}
    f = lambda y: round((Y1 - y) / (Y1 - Y0), 5)
    for right in (False, True):
        s = 'right' if right else 'left'; m = (lambda x: 1920 - x) if right else (lambda x: x); sg = -1 if right else 1
        box = lambda x0, x1: (m(x1) if right else x0, Y0, x1 - x0, Y1 - Y0)
        n = 6 if right else 8; sc = [[(i * 1000 if right else KMH[i]), f(ky(i, n))] for i in range(n + 1)]
        k = {'signal': 'rpm' if right else 'speed', 'min': 0, 'max': 6000 if right else 260, 'scale': sc, 'from': Y1, 'to': Y0, 'bend': [m(TOP[0]), m(BEND[0]), m(FOOT[0]), BEND[1]]}
        W.add('num_' + s, 'level', *box(88, 350), 1, fillColor='fg', markColor='fg', mark=1, reach=[8, 130, -sg], **k)
        W.add('band_' + s, 'level', *box(188, 450), 1, fillColor='trail_' + s, markColor='fg', mark=1, reach=[5, BAND + 6, sg], glow=[70, .35], **k)
        W.add('mark_' + s, 'level', *box(188, 450), 3, 1, fillColor='clear', markColor='fg', mark=6, reach=[0, BAND + 2, sg], **k)
        a, b = ph((475, 435), (570, 602)); x0, x1 = int(a[0]) - 2, int(b[0]) + 40; y0, y1 = round(a[1]), round(b[1]); mx = lambda x: m(round(x, 1))
        W.add('bar_' + s, 'level', m(x1) if right else x0, y0, x1 - x0, y1 - y0, 1, signal='oil' if right else 'fuel', min=50 if right else 0, max=150 if right else 1,
              **{'from': y1, 'to': y0}, fillColor='fg', markColor='fg', mark=2, reach=[0, 40, sg], bend=[mx(a[0]), mx((a[0] + b[0]) / 2), mx(b[0]), round((y0 + y1) / 2, 1)])
        W.add('pic_' + s, 'picture', 960 if right else B[0], B[1], 960 - B[0], B[3] - B[1], 2, 1, picture='facet_' + s)
    W.add('pic_mode', 'picture', M[0], M[1], M[2] - M[0], M[3] - M[1], 3, 1, picture='facet_mode', stripRow='l')
    W.text('unit_l', '{{u:speedLc}}', 'i_m24', 322, 48, 90, 27, 'dim', 'left'); W.text('unit_r', 'rpm x1000', 'i_m24', 1468, 48, 130, 27, 'dim', 'right')
    W.text('speed', '{{speed}}', 'x_num', 445, 288, 260, 62); W.text('speed_u', '{{u:speedLc}}', 'i_m24', 515, 364, 120, 27)
    W.text('gear', '{{gear}}', 'x_num', 1235, 288, 220, 62)
    W.add('pump', 'icon', 482, 536, 27, 29, 5, 2, icon='fuel', color='fg'); W.add('oilcan', 'icon', 1392, 538, 42, 24, 5, 2, icon='oilcan', color='fg')
    W.text('oil_u', '{{u:temp}}', 'i_m24', 1440, 446, 60, 27, 'fg', 'center')
    L, R = dict(stripRow='l'), dict(stripRow='r')
    W.text('time', '{{time}}', 'k_val', 100, 672, 110, 32, align='left', **L)
    W.add('pump2', 'icon', 330, 672, 30, 32, 5, 2, icon='fuel', color='dim', **L); W.text('range', '{{range}} ', 'k_val', 366, 672, 84, 32, align='right', **L); W.text('range_u', '{{u:distLc}}', 'k_unit', 452, 679, 50, 31, 'dim', 'left', **L)
    W.text('mode', '{{modeShort}}', 'i_m27', 860, 665, 200, 28, **L)
    W.text('out', '{{ambient}}', 'k_val', 1676, 672, 96, 32, align='right', **R); W.text('out_u', '{{u:temp}}', 'k_unit', 1780, 679, 50, 31, 'dim', 'left', **R)
    layout('facet', 'Facet', 'facet', W)
if __name__ == '__main__': facet()
