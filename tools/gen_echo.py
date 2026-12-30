#!/usr/bin/env python3
"""Writes Echo: two big glass panels, the map on the left and the song on its cover on the right, a narrow core of light between them
with the speed, the gear and the oil temperature; the revs climb the core's two edges, the song's progress runs through a drawn
sound wave. The scene is one SVG, two hues a mode; the pictures cut from it are see-through where the map, the cover or a live part
shows. Needs Pillow, numpy and node with Playwright. Run tools/bake_fonts.py my_cluster after."""
import colorsys, math, os, random, subprocess, tempfile
import numpy as np
from PIL import Image, ImageFilter
from gen_map_themes import Widgets, layout, save
from gen_facet import rounded
MODES = {'': (188, 284), '_sport': (18, 346), '_eco': (214, 172)}      # the hues: the map's side, the song's side
H, Y0, Y1, FOOT = 660, 84, 622, 540                       # the panels' top and bottom, where their foot begins
CORE = (856, 758, 866, 300)                               # the core's edge: x at the top, at the bend, at the foot; the bend's y
GAP, BAND = 32, 10                                        # px between the core and a panel; the revs' line
HOLE = (64, 84, 832, 540)                                 # the map's window; the cover mirrors it
SIDE, FEET, MID = (44, 66, 228, 636), (228, 528, 684, 636), (684, 66, 1236, 636)      # the sharp pieces (the first two mirrored too)
UNDER = (750, 84, 880, 548)
WAVE = (1264, 554, 1656, 608); STEP = 7
def edge(y, off=0):
    a, b, f, m = CORE; return off + (a + (b - a) * (y - Y0) / (m - Y0) if y < m else b + (f - b) * (y - m) / (Y1 - m))
d = lambda pts: 'M' + 'L'.join('%.2f %.2f' % p for p in pts)
flip = lambda s: '<g transform="translate(1920 0) scale(-1 1)">%s</g>' % s
PANEL = rounded([(252, Y0, 26), (edge(Y0, -GAP), Y0, 10), (edge(300, -GAP), 300, 34), (edge(Y1, -GAP), Y1, 14), (122, Y1, 20), (64, 540, 26), (64, 302, 40)], True)
half = [(edge(Y0), Y0, 14), (edge(300), 300, 34), (edge(Y1), Y1, 14)]
COREP = rounded([(1920 - x, y, r) for x, y, r in half[::-1]] + half, True)
def line(off): return rounded([(edge(y, off), y, r) for y, r in ((Y0 + 14, 0), (300, 34), (Y1 - 14, 0))])
REVS = d(line(0) + line(BAND)[::-1]) + 'Z'

YR = Y1 - 14 + (Y0 + 28 - Y1) * 5 / 6                      # 5000 rpm: red from here up
RED = [(edge(Y0 + 14), Y0 + 14), (edge(YR), YR), (edge(YR, BAND), YR), (edge(Y0 + 14, BAND), Y0 + 14)]

def scene(ha, hb):
    def c(h, l, s=.8): return '#%02x%02x%02x' % tuple(round(v * 255) for v in colorsys.hls_to_rgb((h % 360) / 360, l, s))
    G = []
    def lin(id, stops, x1=0, y1=0, x2=0, y2=1):
        G.append('<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s" gradientUnits="userSpaceOnUse">%s</linearGradient>' % (id, x1, y1, x2, y2, ''.join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % st for st in stops))); return 'url(#%s)' % id
    for n in (4, 9, 20, 40): G.append('<filter id="b%d" x="-600" y="-300" width="3200" height="1400" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="%d"/></filter>' % (n, n))
    blur = lambda n: 'filter="url(#b%d)"' % n
    o = ['<rect width="1920" height="720" fill="#000"/>']
    p = d(PANEL) + 'Z'
    for i, h in enumerate((ha, hb)):
        s = '<path d="%s" fill="none" stroke="%s" stroke-width="16" opacity=".55" %s/>' % (p, c(h, .45, .9), blur(20))
        s += '<path d="%s" fill="%s"/>' % (p, lin('g%d' % i, [(0, c(h, .10, .6), 1), (.8, c(h, .05, .6), 1), (1, c(h, .13, .65), 1)], 0, Y0, 0, Y1))
        # the foot: brighter glass under a line of light
        s += '<clipPath id="k%d"><path d="%s"/></clipPath><g clip-path="url(#k%d)"><rect x="40" y="%d" width="860" height="90" fill="%s"/>' % (i, p, i, FOOT, lin('f%d' % i, [(0, c(h, .17, .6), 1), (1, c(h, .08, .6), 1)], 0, FOOT, 0, Y1))
        s += '<path d="M40 %d.75H900" stroke="%s" stroke-width="1.5"/></g>' % (FOOT, lin('u%d' % i, [(0, c(h, .7), .1), (.5, c(h, .75), .9), (1, c(h, .7), .2)], 64, 0, 832, 0))
        s += '<path d="%s" fill="none" stroke="%s" stroke-width="2"/>' % (p, lin('r%d' % i, [(0, c(h, .65, .9), .55), (.45, c(h, .6, .9), .5), (1, c(h, .72, .95), 1)], 64, 0, 800, 0))
        # the corners lit: the outer bend, the foot, the top's inner end
        lit = d(rounded([(118, 239.4, 0), (64, 302, 40), (64, 410, 0)])) + d(rounded([(64, 505, 0), (64, 540, 26), (122, Y1, 20), (250, Y1, 0)])) + d([(700, Y0), (796, Y0)]) + d([(712, Y1), (808, Y1)])
        s += '<path d="%s" fill="none" stroke="%s" stroke-width="9" opacity=".7" %s/><path d="%s" fill="none" stroke="%s" stroke-width="3.4" stroke-linecap="round"/>' % (lit, c(h, .6, .95), blur(4), lit, c(h, .82, .95))
        o.append(flip(s) if i else s)
    # the core
    q = d(COREP) + 'Z'; duo = lambda id, l, a=1: lin(id, [(0, c(ha, l, .9), a), (.5, c((ha + hb) / 2 if abs(ha - hb) < 180 else hb + 16, l, .7), a), (1, c(hb, l, .9), a)], 758, 0, 1162, 0)
    o.append('<path d="%s" fill="%s" opacity=".6" %s/>' % (q, duo('cg', .4), blur(20)))
    o.append('<path d="%s" fill="#04050b"/><path d="%s" fill="%s"/>' % (q, q, duo('cf', .22, .55)))
    o.append('<clipPath id="kc"><path d="%s"/></clipPath><g clip-path="url(#kc)"><ellipse cx="960" cy="318" rx="170" ry="120" fill="#000" opacity=".5" %s/>' % (q, blur(40)))
    # a floor of light running away under the readings
    fl = ''.join('M%.1f 640L%.1f 520' % (960 + k * 46, 960 + k * 17) for k in range(-7, 8)) + ''.join('M740 %.1fH1180' % (522 + 100 * t ** 2) for t in (0, .28, .5, .7, .87))
    o.append('<path d="%s" stroke="%s" stroke-width="1.3" fill="none" opacity=".55"/></g>' % (fl, lin('fl', [(0, c((ha + hb) / 2 if abs(ha - hb) < 180 else hb, .7), 0), (1, c((ha + hb) / 2 if abs(ha - hb) < 180 else hb, .7), 1)], 0, 515, 0, 622)))
    for i, h in enumerate((ha, hb)):
        s = '<path d="%s" fill="%s"/>' % (REVS, c(h, .62, .6))
        s += '<path d="%sZ" fill="#ff4a40"/>' % d(RED)
        o.append(flip(s) if i else s)
    o.append('<path d="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (q, duo('cr', .74)))
    o.append('<path d="M842 412H1078" stroke="%s" stroke-width="1.5"/><path d="M944 436V484" stroke="#fff" stroke-opacity=".25" stroke-width="1.5"/>' % lin('dv', [(0, '#fff', 0), (.5, '#fff', .55), (1, '#fff', 0)], 842, 0, 1078, 0))
    o.append('<rect y="625" width="1920" height="40" fill="%s"/>' % lin('low', [(0, '#000', 0), (1, '#000', 1)], 0, 625, 0, H - 2))
    return ''.join(o), ''.join(G)

def bars():
    R = random.Random(11); o = ''; n = (WAVE[2] - WAVE[0]) // STEP; y = (WAVE[1] + WAVE[3]) / 2
    for i in range(n):
        t = i / (n - 1); e = .30 + .70 * abs(math.sin(t * 9.2 + .5)) * (.65 + .35 * math.sin(t * 3.1)); h = max(5, 27 * e * (.55 + .45 * R.random()))
        o += '<rect x="%.1f" y="%.1f" width="4" height="%.1f" rx="2"/>' % (WAVE[0] + i * STEP + 1.5, y - h, 2 * h)
    return o
def holes():
    """How much of the scene is seen, 0..1 (white: all): not over the map and the cover, darker glass towards their edges."""
    clip = '<clipPath id="w"><path d="%sZ"/></clipPath><filter id="b" x="-20%%" y="-20%%" width="140%%" height="140%%"><feGaussianBlur stdDeviation="16"/></filter>' % d(PANEL)
    win = '<g clip-path="url(#w)"><rect x="60" y="%d" width="800" height="%d"/><path d="%sM60 %d.5H860" fill="none" stroke="#888" stroke-width="20" filter="url(#b)" clip-path="url(#t)"/></g><path d="%sZ" fill="none" stroke="#fff" stroke-width="3.4"/>' % (Y0, FOOT - Y0, d(PANEL) + 'Z', FOOT, d(PANEL))
    revs = '<path d="%s" fill="#484848"/><path d="%sZ" fill="#a0a0a0"/>' % (REVS, d(RED))
    return '<defs>%s<clipPath id="t"><rect width="1920" height="%d"/></clipPath></defs><rect width="1920" height="720" fill="#fff"/>%s%s%s' % (clip, FOOT, win + revs, flip(win + revs), bars())

def echo():
    svg = lambda body: '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="%d" viewBox="0 0 1920 %d">%s</svg>' % (H, H, body)
    with tempfile.TemporaryDirectory() as t:
        F = {'holes': svg(holes()), 'panel': svg('<rect width="1920" height="720"/><path d="%sZ" fill="#fff"/>' % d(PANEL))}
        F['under'] = svg('<rect width="1920" height="720"/><path d="%s" fill="#fff" stroke="#fff" stroke-width="8"/>' % REVS)
        for m, hs in MODES.items(): body, g = scene(*hs); F['s' + m] = svg('<defs>%s</defs>%s' % (g, body))
        for n, s in F.items(): open(os.path.join(t, n + '.svg'), 'w').write(s)
        subprocess.check_call(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'svg_png.js')] + [os.path.join(t, n + '.svg') for n in F])
        I = {n: Image.open(os.path.join(t, n + '.png')).convert('RGB') for n in F}
    other = lambda b: (1920 - b[2], b[1], 1920 - b[0], b[3])
    PIECES = dict(l1=SIDE, l2=FEET, mid=MID, r2=other(FEET), r1=other(SIDE))
    al = np.asarray(I['holes'].convert('L')).astype(float)
    for m in MODES:
        a = np.asarray(I['s' + m]).astype(float)
        im = Image.fromarray(np.dstack([a, al]).round().astype('uint8'), 'RGBA')
        for n, b in PIECES.items(): save('echo_%s_echo%s' % (n, m), im.crop(b))
        # under the sharp pieces the soft scene is cut out, so its half-size edges never show beside theirs
        cut = Image.new('L', (1920, H))
        for b in PIECES.values(): cut.paste(255, b)
        a2 = np.where((np.asarray(cut.filter(ImageFilter.MinFilter(9))) > 0) | ((np.asarray(cut) > 0) & (al < 150)), 0, al)
        save('echo_back_echo' + m, Image.fromarray(np.dstack([a, a2]).round().astype('uint8'), 'RGBA').resize((960, H // 2), Image.BOX))
    # black behind the left line of the revs: the map's window reaches under it
    un = np.asarray(I['under'].convert('L').crop(UNDER)); z = un * 0; save('echo_under', Image.fromarray(np.dstack([z, z, z, un]), 'RGBA').resize(((UNDER[2] - UNDER[0]) // 2, (UNDER[3] - UNDER[1]) // 2), Image.BOX))
    # the cover: big and dim behind the song, brighter towards the panel's outer side
    CB = other(HOLE); sh = np.asarray(I['panel'].convert('L').transpose(Image.FLIP_LEFT_RIGHT).crop(CB)).astype(float) / 255; Y, X = np.mgrid[CB[1]:CB[3], CB[0]:CB[2]].astype(float)
    br = .42 - .24 * np.exp(-(((X - 1640) / 220) ** 4 + ((Y - 300) / 110) ** 4)); br *= np.clip((FOOT + 60 - Y) / 200, .3, 1)
    save('echo_cover', Image.fromarray(np.dstack([br * 255, br * 90, sh * 0, sh * 255]).round().astype('uint8'), 'RGBA').resize((sh.shape[1] // 2, sh.shape[0] // 2), Image.BOX))

    W = Widgets(); w, h = HOLE[2] - HOLE[0], HOLE[3] - HOLE[1]
    W.add('back', 'grad', 0, 0, 1920, H, 0, colors=['bg', 'bg'], span=[0, 720], hole=[HOLE[0], HOLE[1], w, h], holeWhen='mapUp', holeInset=0, holeRadius=0, mapLayout='my_cluster/echo')
    W.add('under', 'picture', UNDER[0], UNDER[1], UNDER[2] - UNDER[0], UNDER[3] - UNDER[1], 0, 3, picture='echo_under', own=True)
    for i in (0, 1):                                      # the revs, up both edges of the core
        X = (lambda x: 1920 - x) if i else (lambda x: x); x0, x1 = CORE[1] - 6, CORE[2] + BAND + 6
        W.add('revs_%d' % i, 'level', X(x1) if i else x0, Y0 + 14, x1 - x0, Y1 - Y0 - 28, 1, signal='rpm', min=0, max=6000, **{'from': Y1 - 14, 'to': Y0 + 14}, bend=[round(X(edge(Y0 + 14)), 1), X(CORE[1]), round(X(edge(Y1 - 14)), 1), CORE[3]],
              reach=[0, BAND + 3, -1 if i else 1], mark=5, glow=[90, .6], markColor='fg', fillColor='trail2' if i else 'trail')
    W.add('wave', 'meter', WAVE[0], WAVE[1], WAVE[2] - WAVE[0], WAVE[3] - WAVE[1], 1, signal='mediaPct', min=0, max=100, segments=(WAVE[2] - WAVE[0]) // STEP, gap=0, colors=['wave'] * 3, trackColor='wave_off')
    W.add('cover_big', 'cover', CB[0], CB[1], w, h, 1, 1, mask='echo_cover', own=True, tile='trail2')
    W.add('scene', 'picture', 0, 0, 1920, H, 2, 1, picture='echo_back', own=True)
    for n, b in PIECES.items(): W.add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 3, 1, picture='echo_' + n)
    # the core
    W.text('mode', '{{mode}}', 'nv_mode', 850, 152, 220, 24, 'soft')
    W.text('speed', '{{speed}}', 'nv_speed', 760, 250, 400, 100); W.text('speed_u', '{{u:speed}}', 'nv_unit', 880, 366, 160, 22, 'dim')
    W.text('gear', '{{gear}}', 'ec_gear', 828, 443, 116, 36, 'soft')
    W.add('oil_i', 'icon', 953, 438, 46, 44, 5, 2, icon='oilcan', color='dim'); W.text('oil', '{{oil}}°', 'nv_val', 1003, 448, 94, 24, align='left')
    # the song
    N = dict(showWhen='media'); x = 1520
    W.add('cover', 'cover', 1252, 194, 236, 236, 5, 1, radius=10, tile='track', color='dim')
    W.text('song_title', '{{mediaTitle}}', 'h_title', x, 258, 296, 42, align='left', ellipsis=True, **N); W.text('song_artist', '{{mediaArtist}}', 'h_artist', x, 312, 296, 32, 'wave', 'left', ellipsis=True, **N)
    W.text('song_none', 'Nothing playing', 'h_label', x, 296, 290, 28, 'dim', 'left', showWhen='!media')
    W.text('song_at', '{{mediaElapsed}}', 'h_label', 1130, 567, 118, 27, align='right', **N); W.text('song_end', '{{mediaLeft}}', 'h_label', 1672, 567, 110, 27, 'dim', 'left', **N)
    # the map's foot
    y = 569; u = y + 3
    W.add('pump', 'icon', 134, y - 4, 27, 29, 5, 2, icon='fuel', color='dim'); W.text('range', '{{range}} ', 'nv_val', 158, y, 88, 24, align='right'); W.text('range_u', '{{u:distLc}}', 'nv_unit', 250, u, 50, 22, 'dim', 'left')
    W.text('time', '{{time}}', 'nv_val', 388, y, 120, 24)
    W.text('out', '{{ambient}}', 'nv_val', 616, y, 84, 24, align='right'); W.text('out_u', '{{u:temp}}', 'nv_unit', 705, u, 44, 22, 'dim', 'left')
    for i, (lab, val, unit) in enumerate((('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'), ('Boost', '{{boost}}', '{{u:boostLc}}'))):      # no map: three readings in its place
        x = 393 + (i - 1) * 190 - 85; k = dict(toggle='!mapUp', conn=3)
        W.text('mid_l%d' % i, lab, 'h_label', x, 250, 170, 28, 'dim', **k); W.text('mid_v%d' % i, val, 'ec_gear', x, 294, 170, 36, **k); W.text('mid_u%d' % i, unit, 'h_label', x, 350, 170, 28, 'dim', **k)
    layout('echo', 'Echo', 'echo', W)
if __name__ == '__main__': echo()
