#!/usr/bin/env python3
"""Writes Nova: one wide lit frame round a big speed, the speed's band down its left side and the revs' down its right, two
slanted glass gauges outside it (fuel, oil temperature), shift lights above the speed, a tunnel of light behind it all; and Nova V2, the
map inside the frame, the speed and the gear beside their bands (the tunnel shows while there is no map). The scene
is one SVG; the pictures cut from it are see-through where a live part shines from below. Needs Pillow, numpy and node with
Playwright. Run tools/bake_fonts.py my_cluster after."""
import colorsys, math, os, random, subprocess, tempfile
import numpy as np
from PIL import Image
from gen_map_themes import Widgets, layout, save
from gen_facet import rounded
MODES = {'': 260, '_sport': 348, '_eco': 222}             # the hue
H = 660
# the frame: its outer and inner outline (x, y, how far from the corner it starts to turn), the band inside it
OUT = [(960, 82, 0), (394, 82, 22), (283, 232, 34), (461, 560, 24), (960, 560, 0)]
IN = [(960, 85, 0), (402, 92, 18), (306, 232, 30), (474, 541, 20), (960, 556, 0)]
BAND, Y0, Y1 = 46, 94, 543                                # px wide; the top and bottom of the scale
YF = 551                                                  # where the band ends, under the frame's foot
EDGE = (401, 306, 479.4, 232)                               # the band's edge: x at the top, at the bend, at the foot; the bend's y
# its outer top side runs on from the frame's, its long side is parallel to the frame, its foot to the shelf
GLASS = [(240, 290, 12), (140, 425, 40), (240, 622, 34), (394, 575, 24)]
GY0, GY1 = 336, 610
TUNNEL = (('tunnel_l', (350, 84, 960, 558)), ('tunnel_r', (960, 84, 1570, 558)))      # Nova V2, no map
OPEN = [(724, 140), (656, 252), (776, 530)]              # Nova V3: the left half of the window with the map, the tunnel's end; its sides lean as the bands do
END = (650, 134, 1270, 536)
BOX = (116, 74, 552, 656)                                 # the left block; the right one mirrors it
HIGH, MID, SHELF, TOP = (536, 118, 1384, 392), (536, 392, 1384, 570), (536, 570, 1384, 656), (528, 74, 1392, 94)

d = lambda pts: 'M' + 'L'.join('%.2f %.2f' % p for p in pts)
def ring(a, b): return d(rounded(a) + rounded(b)[::-1]) + 'Z'
def scene(hue, deep_in=True, opening=None):
    def c(l, s=.8, dh=0): r, g, b = colorsys.hls_to_rgb(((hue + dh) % 360) / 360, l, s); return '#%02x%02x%02x' % tuple(round(v * 255) for v in (r, g, b))
    G = []                                                # gradients
    def lin(id, stops, x1=0, y1=0, x2=0, y2=1, user=True):
        G.append('<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s"%s>%s</linearGradient>' % (id, x1, y1, x2, y2, ' gradientUnits="userSpaceOnUse"' if user else '', ''.join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % st for st in stops))); return 'url(#%s)' % id
    blur = lambda n: 'filter="url(#b%d)"' % n
    for n in (2, 5, 10, 22, 40): G.append('<filter id="b%d" x="-600" y="-300" width="3200" height="1400" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="%d"/></filter>' % (n, n))
    both = lambda s: s + '<g transform="translate(1920 0) scale(-1 1)">%s</g>' % s
    navy, deep = c(.10, .62, -14), c(.035, .7, -14)
    o = ['<rect width="1920" height="720" fill="%s"/>' % lin('bg', [(0, deep, 1), (.35, c(.055, .68, -14), 1), (.8, navy, 1), (1, c(.075, .65, -8), 1)], 0, 0, 0, H)]
    # the light behind the frame, and over the top edge
    o.append(both('<ellipse cx="420" cy="330" rx="230" ry="250" fill="%s" opacity=".30" %s/>' % (c(.42, .75), blur(40))))
    o.append('<ellipse cx="960" cy="14" rx="420" ry="16" fill="%s" opacity=".55" %s/>' % (c(.45, .7), blur(22)))
    o.append('<ellipse cx="960" cy="320" rx="520" ry="210" fill="%s" opacity=".42" %s/>' % (c(.34, .75), blur(40)))      # a glow behind the speed
    if deep_in: o.append(tunnel(c, G, blur, opening))
    if opening:                                           # the window's lit rim
        w = d(rounded([(x, y, 20) for x, y in opening + [(1920 - x, y) for x, y in opening[::-1]]], True)) + 'Z'
        o.append('<path d="%s" fill="%s"/><path d="%s" fill="none" stroke="%s" stroke-width="7" opacity=".75" %s/>' % (w, c(.05, .7, -8), w, c(.55, .95), blur(10)))
        o.append('<path d="%s" fill="none" stroke="%s" stroke-width="5"/>' % (w, lin('wr', [(0, c(.66, .85, -6), 1), (.35, c(.74, .8, 6), 1), (1, c(.92, .9), 1)], 0, 140, 0, 530)))
    # the frame: its glow, the band's glass, the lit rim
    fade = lin('fo', [(0, '#fff', 1), (.33, '#fff', 1), (1, '#fff', 0)], 440, 0, 870, 0); foot = lin('fo2', [(0, '#fff', 1), (.33, '#fff', 1), (1, '#fff', 0)], 470, 0, 890, 0)
    G.append('<mask id="fm" maskUnits="userSpaceOnUse" x="0" y="0" width="960" height="720"><rect width="960" height="320" fill="%s"/><rect y="320" width="960" height="400" fill="%s"/></mask>' % (fade, foot))
    rim = ring(OUT, IN); e = EDGE
    band = d(rounded([(e[0] + 90, 90, 0), (e[0] + 4, 90, 0), (e[1], e[3], 26), (e[2], YF, 0), (e[2] + BAND, YF, 0), (e[1] + BAND, e[3], 24), (e[0] + BAND, 91, 0)])) + 'Z'
    s = '<g mask="url(#fm)"><path d="%s" fill="%s" opacity=".9" %s/><path d="%s" fill="%s" opacity=".7" %s/></g>' % (rim, c(.45, .9), blur(22), rim, c(.55, .95), blur(5))
    s += '<path d="%s" fill="%s"/>' % (band, lin('bd', [(0, c(.62, .5, 30), .34), (.3, c(.6, .45, 30), .30), (.55, c(.45, .7), .30), (1, c(.42, .8), .55)], 0, 90, 0, 553))
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="1.4"/>' % (d(rounded([(e[0] + BAND, 92, 0), (e[1] + BAND, e[3], 24), (e[2] + BAND, YF, 0)])), lin('bl', [(0, c(.8), .15), (.4, c(.8), .35), (1, c(.75), .5)], 0, 90, 0, 553))
    s += '<g mask="url(#fm)"><path d="%s" fill="%s"/>' % (rim, lin('rm', [(0, c(.70, .85, -8), 1), (.16, c(.66, .85, -6), 1), (.36, c(.74, .8, 6), 1), (.52, c(.68, .8), 1), (.74, c(.84, .85), 1), (.93, c(.955, .9), 1), (1, c(.82, .85), 1)], 0, 82, 0, 560))
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="1.6"/></g>' % (d([(x + 1, y) for x, y in rounded(OUT)]), lin('re', [(0, c(.92), .9), (.3, c(.88), .7), (.5, c(.8), .3), (1, '#ffffff', .9)], 0, 82, 0, 560))
    o.append(both(s))
    yr = Y1 + (Y0 - Y1) * 5 / 6; xe = lambda y: 1920 - (e[0] + (e[1] - e[0]) * (y - 92) / (e[3] - 92))       # the red line, 5000 up
    o.append('<path d="%sZ" fill="%s"/><path d="M%.1f %.1fh-%d" stroke="#ff5a50" stroke-width="2.4"/>' % (d([(xe(93), 93), (xe(yr), yr), (xe(yr) - BAND, yr), (xe(93) - BAND, 93)]), lin('rz', [(0, '#ff2a2a', .62), (1, '#ff2a2a', .34)], 0, 93, 0, yr), xe(yr), yr, BAND))
    # the glass gauges
    g = d(rounded(GLASS, True)) + 'Z'
    s = '<path d="%s" fill="%s" opacity=".5" %s/>' % (g, c(.4, .8), blur(22))
    s += '<path d="%s" fill="%s"/><path d="%s" fill="%s"/>' % (g, c(.075, .65, -8), g, lin('gl', [(0, c(.50, .6, 6), .9), (.3, c(.34, .6, 4), .8), (.62, c(.20, .7), .75), (1, c(.27, .75), .9)], 225, 294, 275, 624))
    s += '<path d="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (g, lin('go', [(0, c(.7), .5), (.4, c(.72), .75), (.75, c(.8), .8), (1, c(.93), 1)], 0, 290, 0, 622))
    for i in range(1, 8):
        y = GY1 + (GY0 - GY1) * i / 8; x = gx(y); w = 44 if i % 2 == 0 else 32
        s += '<path d="M%.1f %.1fh%d" stroke="%s" stroke-width="1.6"/>' % (x + 13, y, w, lin('tk%d' % i, [(0, c(.92), .85), (1, c(.85), .1)], x + 13, 0, x + 13 + w, 0))
    o.append(both(s))
    # the bar at the foot: a glass shelf, the drive mode's tab in its middle
    o.append('<path d="M452 574H784Q800 574 806 584L826 622Q834 636 850 636H1070Q1086 636 1094 622L1114 584Q1120 574 1136 574H1468L1716 652H204Z" fill="%s"/>' % lin('br', [(0, c(.30, .7), .75), (1, c(.34, .75), .95)], 0, 574, 0, 652))
    o.append('<path d="M204 652L452 574H784Q800 574 806 584L826 622Q834 636 850 636H1070Q1086 636 1094 622L1114 584Q1120 574 1136 574H1468L1716 652" fill="none" stroke="%s" stroke-width="1.6"/>' % lin('bs', [(0, c(.7), 0), (.2, c(.75), .55), (.5, c(.75), .5), (.8, c(.75), .55), (1, c(.7), 0)], 204, 0, 1716, 0))
    o.append('<path d="M812 574H1108L1085 619Q1080 628 1068 628H852Q840 628 835 619Z" fill="%s" stroke="%s" stroke-width="1.6"/>' % (lin('mt', [(0, c(.2, .7), .6), (1, c(.48, .75), .95)], 0, 574, 0, 628), lin('ms', [(0, c(.8), .25), (1, c(.85), .9)], 0, 574, 0, 628)))
    o.append('<rect y="560" width="1920" height="100" fill="%s"/>' % lin('low', [(0, '#000', 0), (.90, '#000', 0), (1, '#000', 1)], 0, 560, 0, H))
    return ''.join(o), ''.join(G)
def gx(y): (a, b, c) = GLASS[:3]; return a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) if y < b[1] else b[0] + (c[0] - b[0]) * (y - b[1]) / (c[1] - b[1])

def free(pts, near=70):
    """Whether bright marks may stand here (the left half): clear of the band and its flag, the glass, the shift lights and the figures."""
    a, b, f, m = EDGE
    for x, y in pts:
        x = min(x, 1920 - x); e = a + (b - a) * (y - 92) / (m - 92) if y < m else b + (f - b) * (y - m) / (Y1 - m)
        if not (e + BAND + near < x or (x < e - 40 and y < 236)) or not 104 < y < 546: return False
        if (140 < y < 176 and x > 630) or (222 < y < 460 and x > 740): return False
    return True
def masked(G, body, mid=.25, rx=300, ry=140):
    """A pattern, quieter behind the speed and the gear, gone at the panel's edges."""
    G.append('<radialGradient id="pm" cx="960" cy="330" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(960 330) scale(%d %d) translate(-960 -330)"><stop offset="0" stop-color="#000" stop-opacity="%.2f"/><stop offset=".55" stop-color="#000" stop-opacity="%.2f"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>' % (rx, ry, 1 - mid, 1 - mid))
    G.append('<linearGradient id="pe" x1="0" x2="1920" y1="0" y2="0" gradientUnits="userSpaceOnUse"><stop offset=".03" stop-color="#fff" stop-opacity="0"/><stop offset=".16" stop-color="#fff"/><stop offset=".84" stop-color="#fff"/><stop offset=".97" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    G.append('<linearGradient id="pv" x1="0" x2="0" y1="0" y2="660" gradientUnits="userSpaceOnUse"><stop offset=".05" stop-color="#000"/><stop offset=".2" stop-color="#000" stop-opacity="0"/><stop offset=".78" stop-color="#000" stop-opacity="0"/><stop offset=".88" stop-color="#000"/></linearGradient>')
    G.append('<mask id="pk" maskUnits="userSpaceOnUse" x="0" y="0" width="1920" height="720"><rect width="1920" height="720" fill="url(#pe)"/><rect width="1920" height="720" fill="url(#pm)"/><rect width="1920" height="720" fill="url(#pv)"/></mask>')
    return '<g mask="url(#pk)">%s</g>' % body

def tunnel(c, G, blur, opening=None):
    """The frame's own outline again and again, running away to an opening round the speed and the gear, where every line ends."""
    R = random.Random(5); o = []; whole = lambda l: l + [(1920 - x, y) for x, y in l[::-1]]
    far, near = whole(opening or [(782, 218), (748, 326), (808, 466)]), whole([(472, 104), (384, 240), (543, 540)] if opening else [(507, 132), (418, 252), (561, 520)])        # the opening; the ring by the frame
    at = lambda p, k: (p[0][0] + (p[1][0] - p[0][0]) * k, p[0][1] + (p[1][1] - p[0][1]) * k)      # p: a point of the opening and the same one out by the frame
    ks = [1, .62, .39, .22, .09, 0]; pts = list(zip(far, near))
    for k in ks: o.append('<path d="%sZ" fill="none" stroke="%s" stroke-width="%.1f" opacity="%.2f"/>' % (d(rounded([at(p, k) + (14 + 8 * k,) for p in pts], True)), c(.62, .85), 1.3 + .5 * k, .62 if k else .8))
    rays = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        n = max(2, round(math.dist(a[1], b[1]) / 88)); mix = lambda u, v, t: (u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t)
        rays += [(mix(a[0], b[0], i / n), mix(a[1], b[1], i / n)) for i in range(n)]
    o.append('<path d="%s" stroke="%s" stroke-width="1" opacity=".36"/>' % (''.join(d([at(p, .01), at(p, 1)]) for p in rays if p not in pts), c(.6, .8)))
    o.append('<path d="%s" stroke="%s" stroke-width="1" opacity=".36"/>' % (''.join(d([at(p, .03), at(p, .97)]) for p in pts), c(.6, .8)))
    same = {}; luck = lambda *key: same.setdefault(key, R.random())        # both halves alike
    for n, k in enumerate(ks[:-1]):                        # panes lit between two rings
        for p, q in zip(rays, rays[1:] + rays[:1]):
            l = luck(n, round(abs(p[1][0] + q[1][0] - 1920)), round(p[1][1] + q[1][1]))
            corner = (p in pts or q in pts) and k == 1     # the ring's round corner would show the pane's sharp one
            if l < .27 and not corner: o.append('<path d="%sZ" fill="%s" opacity="%.2f"/>' % (d([at(p, k), at(q, k), at(q, ks[n + 1]), at(p, ks[n + 1])]), c(.55, .85), .14 + 1.1 * l))
    st = ''
    for p in rays:
        for n in range(2):
            l = luck('s', n, round(abs(p[1][0] - 960)), round(p[1][1])); k = .15 + .6 * l; t = [at(p, k), at(p, k + .10 + .12 * k)]
            if (l * 7) % 1 < .6 and free(t, 58) and abs(p[1][0] - 960) > 200 and p[1][1] < 516 and not (n and same.get(p)) and not (opening and any(215 < y < 350 for x, y in t)):      # none through the numbers
                st += d(t); same[p] = 1
    o.append('<path d="%s" stroke="%s" stroke-width="5" opacity=".8" %s/><path d="%s" stroke="%s" stroke-width="2" stroke-linecap="round"/>' % (st, c(.6, .95), blur(5), st, c(.88, .9)))
    return masked(G, ''.join(o), 1)

def holes():
    """How much of the scene is seen over the live parts, 0..1 (white: all): the left half's bands and glass."""
    e = EDGE; n = (.88, -.474); P = lambda t: (276 + n[0] * t, 447 + n[1] * t)      # fades out towards the glass's long side
    G = '<linearGradient id="h" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#202020"/><stop offset=".35" stop-color="#303030"/><stop offset="1" stop-color="#fff"/></linearGradient>' % (P(-78) + P(-8))
    band = [(x, y) for x, y in rounded([(e[0], Y0 - 3, 0), (e[1], e[3], 26), (e[2], YF, 0), (e[2] + BAND, YF, 0), (e[1] + BAND, e[3], 24), (e[0] + BAND, Y0 - 3, 0)])]
    return '<defs>%s</defs><rect width="1920" height="720" fill="#fff"/><path d="%sZ" fill="#1c1c1c"/><path d="%s" fill="#fff"/><path d="%sZ" fill="url(#h)"/>' % (G, d(band), ring(OUT, IN), d(rounded([(241, 295, 12), (143, 426, 38), (242, 618, 32), (390, 573, 22)], True)))

def window(v):
    """Where the map is seen: all of the frame's inside, up to the bands' inner edges (V2), or the tunnel's end inside its rim (V3)."""
    if v == 3:
        mid = [(x + 2, y + (2 if n == 0 else -2 if n == 2 else 0), 18) for n, (x, y) in enumerate(OPEN)]
        return '<rect width="1920" height="720" fill="#000"/><path d="%sZ" fill="#fff"/>' % d(rounded(mid + [(1920 - x, y, q) for x, y, q in mid[::-1]], True))
    e = EDGE; half = rounded([(960, 87, 0), (e[0] + BAND + 1, 93, 0), (e[1] + BAND + 1, e[3], 3), (e[2] + BAND + 1, YF - 8, 0), (960, 555, 0)])
    return '<rect width="1920" height="720" fill="#000"/><path d="%sZ" fill="#fff"/>' % d(half + [(1920 - x, y) for x, y in half[::-1]])

def nova(v=1):
    v2, v3 = v == 2, v == 3; id, z = ('nova%d' % v, 1) if v > 1 else ('nova', 0)
    svg = lambda body, w=1920, h=H, box=None: '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (w, h, *(box or (w, h)), body)
    with tempfile.TemporaryDirectory() as t:
        F = {'holes': svg(holes()), **({'win': svg(window(v))} if v > 1 else {})}
        for m, hue in MODES.items():
            for n in ('s', 't') if v2 else ('s',): body, g = scene(hue, not v2 or n == 't', OPEN if v3 else None); F[n + m] = svg('<defs>%s</defs>%s' % (g, body))
        for n, s in F.items(): open(os.path.join(t, n + '.svg'), 'w').write(s)
        subprocess.check_call(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'svg_png.js')] + [os.path.join(t, n + '.svg') for n in F])
        I = {n: Image.open(os.path.join(t, n + '.png')).convert('RGB') for n in F}
    X = np.arange(1920)[None, :].repeat(H, 0)
    def edge(b, l, r): return (np.clip(np.minimum((X - b[0]) / l, (b[2] - 1 - X) / r), 0, 1) * 255).round().astype('uint8')      # a piece's sides melt into the softer scene below
    al = Image.fromarray(np.minimum(np.asarray(I['holes'].convert('L')), edge(BOX, 8, 24)))
    see = 1 - np.asarray(I['win'].convert('L')) / 255 if v > 1 else np.ones((H, 1920)); shut = lambda a: Image.fromarray((np.asarray(a) * see).round().astype('uint8'))
    across = (('foot', (536, 538, 1384, 570)),) if v2 else (('high', HIGH), ('mid', MID)); across += (('shelf', SHELF), ('top', TOP))
    for m in MODES:
        im = I['s' + m]; b = im
        if v > 1: b = im.convert('RGBA'); b.putalpha(shut(np.full((H, 1920), 255)))
        save('%s_back_%s%s' % (id, id, m), b.resize((960, 330), Image.BOX))
        a = im.convert('RGBA'); a.putalpha(shut(al)); b = im.transpose(Image.FLIP_LEFT_RIGHT).convert('RGBA'); b.putalpha(shut(al))
        save('%s_left_%s%s' % (id, id, m), a.crop(BOX)); save('%s_right_%s%s' % (id, id, m), b.crop(BOX).transpose(Image.FLIP_LEFT_RIGHT))
        for n, b in across: q = im.convert('RGBA'); q.putalpha(shut(edge(b, 16, 16))); save('%s_%s_%s%s' % (id, n, id, m), q.crop(b))
        if v2:
            for n, b in TUNNEL: save('nova2_%s_nova2%s' % (n, m), I['t' + m].crop(b))
        if v3: save('nova3_end_nova3' + m, I['s' + m].crop(END))
    W = Widgets(); W.back([350, 84, 1220, 474] if v2 else [END[0], END[1], END[2] - END[0], END[3] - END[1]] if v3 else [0, 0, 0, 0], id)
    if v2:
        for n, b in TUNNEL: W.add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 0, 1, picture='nova2_' + n, toggle='!mapUp')
    elif v3: W.add('pic_end', 'picture', END[0], END[1], END[2] - END[0], END[3] - END[1], 0, 1, picture='nova3_end', toggle='!mapUp')
    else:
        W[0] = {k: v for k, v in W[0].items() if not k.startswith('hole') and k != 'mapLayout'}
        W[0].update(h=60)                                 # the scene covers the rest
    W.add('scene', 'picture', 0, 0, 1920, H, z, 1, picture=id + '_back', own=True)
    e = EDGE
    for right in (False, True):
        s = 'right' if right else 'left'; X = (lambda x: 1920 - x) if right else (lambda x: x); sg = -1 if right else 1
        def level(id, z, x0, x1, y0, y1, bend, conn=0, foot=0, **k): W.add(id, 'level', X(x1) if right else x0, y0, x1 - x0, y1 + foot - y0, z, conn, bend=[X(bend[0]), X(bend[1]), X(bend[2]), bend[3]], **{'from': y1, 'to': y0}, **k)
        k = dict(signal='rpm' if right else 'speed', min=0, max=6000 if right else 260)
        level('band_' + s, 1 + z, 300, 540, Y0, Y1, e, foot=YF - Y1, fillColor='trail', markColor='fg', mark=5, glow=[90, .55], reach=[0, BAND + (0 if v2 else 8), sg], **k)
        sh = BAND + 9; level('flag_' + s, 3 + z, 350, 580, Y0, Y1, (e[0] + sh, e[1] + sh, 475 + sh, e[3]), fillColor='thin', markColor='fg', mark=2.4, reach=[27, 29, sg], conn=3, **k)
        a, b, c = GLASS[:3]
        gk = dict(signal='oil', min=50, max=150) if right else dict(signal='fuel', min=0, max=1); gb = (gx(GY0), b[0], gx(GY1 + 12), b[1]); gm = (gx(GY0) + 4, b[0] + 11, gx(GY1) + 5, b[1])
        level('glass_' + s, 1 + z, 134, 372, GY0, GY1, gb, foot=12, fillColor='trail', markColor='fg', mark=1, glow=[60, .5], reach=[0, 122, sg], **gk)
        level('glmark_' + s, 3 + z, 134, 372, GY0, GY1, gm, conn=3, fillColor='clear', markColor='fg', mark=3, reach=[0, 42, sg], **gk)
        W.add('pic_' + s, 'picture', 1920 - BOX[2] if right else BOX[0], BOX[1], BOX[2] - BOX[0], BOX[3] - BOX[1], 2 + z, 1, picture=id + '_' + s)
        x = X(292) - 60; W.text('g_' + s, '{{oil}}' if right else '{{fuelPct}}', 'nv_val', x, 474, 120, 24); W.text('gu_' + s, '{{u:temp}}' if right else '%', 'nv_unit', x, 504, 120, 22, 'dim')
        W.add('gi_' + s, 'icon', *((X(292) - 23, 530, 46, 44) if right else (X(292) - 13, 536, 27, 29)), 5, 2, icon='oilcan' if right else 'fuel', color='dim')
    for n, b in across: W.add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 2 + z, 1, picture=id + '_' + n)
    # the shift lights close in on the middle; the right three run backwards, so what is lit there is the dark part
    D = lambda i: 649 + 79 * i; ys = {1: 156, 2: 120, 3: 114}[v]
    W.add('shift_l', 'meter', D(0), ys, 230, 4, 4 + z, 3, signal='rpm', min=3400, max=4900, segments=3, gap=7, colors=['fg'] * 3, trackColor='dash')
    W.add('shift_m', 'meter', D(3), ys, 151, 4, 4 + z, 3, signal='rpm', min=4750, max=4760, segments=2, gap=7, colors=['amber'] * 3, trackColor='amber_off')
    W.add('shift_r', 'meter', D(5), ys, 230, 4, 4 + z, 3, signal='rpm', min=4400, max=2900, segments=3, gap=7, colors=['dash'] * 3, trackColor='fg')
    if v2:
        W.text('speed', '{{speed}}', 'nv_speed2', 452, 261, 250, 82, edge='edge'); W.text('speed_u', '{{u:speed}}', 'nv_unit', 497, 349, 160, 26, edge='edge')
        W.text('gear', '{{gear}}', 'nv_gear2', 1218, 261, 250, 82, edge='edge'); W.text('rpm', '{{rpm}} RPM', 'nv_rpm', 1263, 349, 160, 26, edge='edge')
    elif v3:
        for n, x, t, f in (('speed', 526, '{{speed}}', 'nv_speed3'), ('gear', 1394, '{{gear}}', 'nv_gear3')): W.text(n, t, f, x - 108, 234, 216, 72)
        W.text('speed_u', '{{u:speed}}', 'nv_unit', 446, 320, 160, 22, 'dim'); W.text('rpm', '{{rpm}} RPM', 'nv_rpm', 1314, 320, 160, 22, 'dim')
    else:
        W.text('speed', '{{speed}}', 'nv_speed', 760, 234, 400, 100); W.text('speed_u', '{{u:speed}}', 'nv_unit', 880, 346, 160, 22, 'dim')
        W.text('gear', '{{gear}}', 'nv_gear', 890, 402, 140, 40, 'soft')
    if v > 1:
        for i, (lab, val, unit) in enumerate((('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'), ('Boost', '{{boost}}', '{{u:boostLc}}'))):      # no map: three readings in the tunnel's end
            x = 960 + (i - 1) * 112 - 56; k = dict(toggle='!mapUp', conn=3); W.text('mid_l%d' % i, lab, 'nv_unit', x, 290, 112, 22, 'dim', **k); W.text('mid_v%d' % i, val, 'nv_val', x, 324, 112, 24, **k); W.text('mid_u%d' % i, unit, 'nv_unit', x, 358, 112, 22, 'dim', **k)
    # the shelf
    y = 600; u = y + 3
    W.add('pump', 'icon', 404, y - 4, 27, 29, 5, 2, icon='fuel', color='dim'); W.text('range', '{{range}} ', 'nv_val', 436, y, 104, 24, align='right'); W.text('range_u', '{{u:distLc}}', 'nv_unit', 544, u, 50, 22, 'dim', 'left')
    W.text('time', '{{time}}', 'nv_val', 650, y, 120, 24)
    W.text('mode', '{{mode}}', 'nv_mode', 840, 592, 240, 24)
    W.add('coolant_i', 'icon', 1162, y - 10, 40, 40, 5, 2, icon='therm', color='dim'); W.text('coolant_v', '{{coolant}}°', 'nv_val', 1200, y, 94, 24, align='left')
    W.text('out', '{{ambient}}', 'nv_val', 1376, y, 84, 24, align='right'); W.text('out_u', '{{u:temp}}', 'nv_unit', 1465, u, 44, 22, 'dim', 'left')
    layout(id, 'Nova V%d' % v if v > 1 else 'Nova', id, W)
if __name__ == '__main__': nova(); nova(2); nova(3)
