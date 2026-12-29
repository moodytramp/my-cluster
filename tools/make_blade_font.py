#!/usr/bin/env python3
"""Draws the wide square numerals of the Blades theme as two TrueType files (thick uprights, thin bars, softly rounded):
tools/fonts-src/BladeWide.ttf (scales, gear, speed) and BladeSmall.ttf (the small dials). Needs fonttools and shapely.
The shapes are this project's own (MIT)."""
import os
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts-src')
H = 700

def glyphs(W, S, B, r):
    """W width, S upright, B bar, r corner radius; y up, 0 = baseline."""
    m0, m1 = H / 2 - B / 2, H / 2 + B / 2
    top, bot, mid = box(0, H - B, W, H), box(0, 0, W, B), box(0, m0, W, m1)
    L, R = box(0, 0, S, H), box(W - S, 0, W, H)
    Lu, Ld, Ru, Rd = box(0, m0, S, H), box(0, 0, S, m1), box(W - S, m0, W, H), box(W - S, 0, W, m1)
    U = lambda *a: unary_union(a)
    n = S * 0.98
    g = {
        '0': U(L, R, top, bot), '8': U(L, R, top, mid, bot),
        '2': U(top, Ru, mid, Ld, bot), '3': U(top, box(W * .16, m0, W, m1), bot, R), '5': U(top, Lu, mid, Rd, bot),
        '6': U(top, L, mid, Rd, bot), '9': U(top, Lu, mid, R, bot),
        '7': U(top, Polygon([(W - S, H), (W, H), (W, H - B * 1.3), (W * .52 + S * .05, 0), (W * .52 - S, 0), (W - S * 1.05, H - B)])),
        '4': U(Polygon([(W * .44, H), (W * .44 + S * 1.05, H), (S * .95, B * 1.95), (0, B * 1.95), (0, B * 2.3)]),
               box(0, B * 1.05, W, B * 2.1), box(W * .58, 0, W * .58 + S, H * .62)),
        'P': U(L, top, Ru, mid), 'S': U(top, Lu, mid, Rd, bot), 'D': U(L, R, top, bot),
        'R': U(L, top, Ru, mid, Polygon([(W * .42, m0 + 5), (W * .42 + S * 1.15, m0 + 5), (W, 0), (W - S * 1.15, 0)])),
        'N': U(L, R, Polygon([(0, H), (S * 1.05, H), (W, 0), (W - S * 1.05, 0)])),
    }
    w = {k: W for k in g}
    one = S + W * .30
    g['1'] = U(box(one - S, 0, one, H), box(0, H - B, one, H)); w['1'] = one
    MW = W * 1.22
    g['M'] = U(box(0, 0, S * .9, H), box(MW - S * .9, 0, MW, H), Polygon([(0, H), (S, H), (MW / 2 + S * .45, H * .22), (MW / 2 - S * .45, H * .22)]),
               Polygon([(MW, H), (MW - S, H), (MW / 2 - S * .45, H * .22), (MW / 2 + S * .45, H * .22)])); w['M'] = MW
    g['-'] = box(0, m0, W * .6, m1); w['-'] = W * .6
    g['/'] = Polygon([(0, 0), (S * .62, 0), (W * .5, H), (W * .5 - S * .62, H)]); w['/'] = W * .5
    out = {}
    square = {'D': box(0, 0, S, H), 'P': box(0, 0, S, H), 'R': box(0, 0, S, H), 'N': box(0, 0, W, H), 'M': box(0, 0, MW, H), '4': None, '/': None, '-': None, '7': None}
    for k, p in g.items():
        q = p.buffer(-r / 3).buffer(r / 3) if k in square else p.buffer(-B * .47).buffer(B * .47 + .5)
        if k not in square:      # big soft outside corners, nearly square holes
            hull = box(*p.bounds).buffer(-r).buffer(r, quad_segs=6)
            q = p.buffer(-4).buffer(4).intersection(hull)
        elif k in 'PR':
            bowl = box(0, m0, W, H).buffer(-r * .9).buffer(r * .9, quad_segs=6).union(box(0, 0, S, H)).difference(box(S, m1, W - S, H - B))
            q = bowl if k == 'P' else bowl.union(p.intersection(box(0, 0, W, m1 - B * .5)))
        elif k == 'D':
            hull = unary_union([box(*p.bounds).buffer(-r).buffer(r, quad_segs=6), box(0, 0, S, H)])
            q = p.buffer(-4).buffer(4).intersection(hull)
        if k == '8':             # the waist
            for x in (0, W): q = q.difference(Polygon([(x, H / 2 - B * .55), (x + (S * .16 if x == 0 else -S * .16), H / 2), (x, H / 2 + B * .55)]))
        out[k] = (q, w[k])
    return out

def build(name, W, S, B, r, gap):
    gl = glyphs(W, S, B, r); order = ['.notdef', 'space']; cmap = {32: 'space'}; tt = {}; adv = {}
    for n in order: tt[n] = TTGlyphPen(None).glyph(); adv[n] = (int(W * .5), 0)
    for ch, (p, w) in gl.items():
        n = 'u%04X' % ord(ch); order.append(n); cmap[ord(ch)] = n; pen = TTGlyphPen(None); x0 = gap / 2
        for poly in (p.geoms if hasattr(p, 'geoms') else [p]):
            for ring, cw in [(poly.exterior, True)] + [(i, False) for i in poly.interiors]:
                pts = list(ring.coords)[:-1]
                if ring.is_ccw == cw: pts.reverse()
                pts = [(round(x + x0), round(y)) for x, y in pts]
                pen.moveTo(pts[0]); [pen.lineTo(q) for q in pts[1:]]; pen.closePath()
        tt[n] = pen.glyph(); adv[n] = (round(w + gap), round(gap / 2))
    fb = FontBuilder(1000, isTTF=True); fb.setupGlyphOrder(order); fb.setupCharacterMap(cmap); fb.setupGlyf(tt); fb.setupHorizontalMetrics(adv)
    fb.setupHorizontalHeader(ascent=800, descent=-200); fb.setupNameTable(dict(familyName=name, styleName='Regular', copyright='MIT, made by tools/make_blade_font.py'))
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200); fb.setupPost(); fb.save(os.path.join(OUT, name + '.ttf'))

build('BladeWide', 850, 245, 135, 105, 95)
build('BladeSmall', 590, 165, 112, 80, 80)
