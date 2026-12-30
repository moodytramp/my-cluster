#!/usr/bin/env python3
"""Writes Orbit V2: Orbit with no fades. The map on the left and the song's cover on the right run from edge to edge and meet over a round
dial of revs with the speed in it, which floats before a dark ring. The song's progress is an orbit round the round cover, the readings
stand on a planet's edge at the foot. The scene is SVG. Needs Pillow, numpy and node with Playwright. Run tools/bake_fonts.py my_cluster after."""
import colorsys, os, random, subprocess, tempfile
import numpy as np
from PIL import Image
from gen_map_themes import Widgets, layout, save
from gen_orbit import MODES, arc, on
H, C, K = 660, (960, 346), .916                           # the ring: its centre, its size
R, MOAT = 214 * K, 268                                    # the middle of its band; the dark ring round the dial, where the map and the cover end
DISC, DR, OR = (1500, 258), 108, 136                      # the round cover: centre, radius, the orbit's
HOLE = (0, 0, 960, 622)                                   # the map's window: from the panel's edge to the middle, over the ring
COVER = (960, 0, 1920, 622)                               # the big dim cover, the map's window mirrored
SONG, LIMB = (1350, 108, 1650, 408), (0, 574, 1920, 652)      # the sharp pieces
RING = (686, 0, 1234, 596)
LR, TOP = 12000, 584                                      # the planet's radius, its top

def scene(A, B):
    def c(h, l, k=1): return '#%02x%02x%02x' % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h[0] / 360, l, h[1] * k))
    G = ''
    for n in (3, 8, 18, 45): G += '<filter id="b%d" x="-600" y="-300" width="3200" height="1400" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="%d"/></filter>' % (n, n)
    def rad(id, x, y, r, stops):
        nonlocal G; G += '<radialGradient id="%s" cx="%s" cy="%s" r="%s" gradientUnits="userSpaceOnUse">%s</radialGradient>' % (id, x, y, r, ''.join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % s for s in stops)); return 'url(#%s)' % id
    def lin(id, x1, y1, x2, y2, stops):
        nonlocal G; G += '<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s" gradientUnits="userSpaceOnUse">%s</linearGradient>' % (id, x1, y1, x2, y2, ''.join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % s for s in stops)); return 'url(#%s)' % id
    blur = lambda n: 'filter="url(#b%d)"' % n
    # the sky: a little light on both sides, a few stars, the glow over the planet's edge
    P = random.Random(3); sky = '<rect width="1920" height="720" fill="#000"/>'
    sky += '<ellipse cx="960" cy="330" rx="560" ry="230" fill="%s" opacity=".8" %s/>' % (c(A, .10), blur(45)) + '<ellipse cx="1500" cy="300" rx="330" ry="190" fill="%s" opacity=".6" %s/>' % (c(B, .10, .7), blur(45))
    sky += ''.join('<circle cx="%d" cy="%d" r="%.1f" fill="#fff" opacity="%.2f"/>' % (P.randint(330, 1590), P.randint(70, 570), P.choice((1.6, 2, 2.6)), P.uniform(.25, .7)) for _ in range(70))
    # the planet's edge
    ground = '<circle cx="960" cy="%d" r="%d"' % (TOP + LR, LR); side = lambda id, col, a: lin(id, 0, 0, 1920, 0, [(0, col, .22 * a), (.25, col, .55 * a), (.5, col, a), (.75, col, .55 * a), (1, col, .22 * a)])
    glow = ground + ' fill="none" stroke="%s" stroke-width="26" %s/>' % (side('l1', c(A, .5), .5), blur(18))      # in the soft scene only
    limb = ground + ' fill="#000"/>' + ground + ' fill="%s"/>' % lin('gr', 0, TOP, 0, 652, [(0, c(A, .20), .9), (.45, c(A, .08), .7), (1, '#000', 1)])
    limb += (ground + ' fill="none" stroke="%s" stroke-width="5" opacity=".8" %s/>' % (side('l2', c(A, .65), 1), blur(3)) + ground + ' fill="none" stroke="%s" stroke-width="1.8"/>' % side('l3', c(A, .92), 1))
    # the dial in front of its dark ring, a line of light along that: the ring's colour by the map, the song's by the cover; over it a thin gap between the two
    edge = lin('rim', 692, 0, 1228, 0, [(0, c(A, .72), 1), (.46, c(A, .9), 1), (.54, c(B, .88), 1), (1, c(B, .68), 1)])
    circ = lambda q: 'M960 %dA%s %s 0 0 0 960 %dA%s %s 0 0 0 960 %dZ' % (C[1] - q, q, q, C[1] + q, q, q, C[1] - q)
    body = '<rect x="957" y="-10" width="6" height="120" fill="#000"/><path d="%s" fill="#000"/><path d="%s" fill="none" stroke="%s" stroke-width="3"/>' % (circ(MOAT), circ(MOAT - 1), edge)
    body += '<path d="%s" fill="%s"/><path d="%s" fill="none" stroke="%s" stroke-width="2.4"/>' % (circ(228), lin('dl', 0, 118, 0, 574, [(0, c(A, .17), 1), (.5, c(A, .07), 1), (1, c(A, .05), 1)]), circ(227), lin('dr', 0, 118, 0, 574, [(0, c(A, .95), 1), (.5, c(A, .75), .55), (1, c(A, .8), .4)]))
    C0 = (960, 326); ring = ''                             # drawn at full size round C0, then put in place
    ring += '<circle cx="%d" cy="%d" r="194" fill="%s"/>' % (*C0, rad('disc', C0[0], C0[1] - 10, 204, [(0, '#000', 1), (.55, c(A, .035), 1), (.9, c(A, .13), 1), (1, c(A, .19), 1)]))
    ring += '<circle cx="%d" cy="%d" r="194" fill="none" stroke="%s" stroke-width="1.6"/>' % (*C0, lin('re', 0, C0[1] - 194, 0, C0[1] + 194, [(0, c(A, .9), .85), (.4, c(A, .7), .25), (.75, c(A, .7), .15), (1, c(A, .85), .6)]))
    red = 135 + 270 * 5 / 6
    ring += '<path d="%s" fill="none" stroke="%s" stroke-width="14" stroke-linecap="round"/><path d="%s" fill="none" stroke="#d8362c" stroke-opacity=".75" stroke-width="14" stroke-linecap="round"/><path d="%s" fill="none" stroke="%s" stroke-width="16"/>' % (arc(C0, 214, 135, 405), c(A, .19), arc(C0, 214, red, 405), arc(C0, 214, red - 6, red - .4), c(A, .19))
    ring += '<path d="%s" fill="none" stroke="%s" stroke-width="1.4"/>' % (arc(C0, 230, 135, 405), lin('ro', 0, 90, 0, 480, [(0, c(A, .8), .7), (1, c(A, .8), .15)]))
    for i in range(13):
        a = 135 + 270 * i / 12; (x, y), (u, v) = on(C0, 230, a), on(C0, 240 if i % 2 == 0 else 235, a); ring += '<path d="M%.1f %.1fL%.1f %.1f" stroke="%s" stroke-width="%s"/>' % (x, y, u, v, '#ff5a50' if i >= 10 else c(A, .85), 2.6 if i % 2 == 0 else 1.6)
    ring = body + '<g transform="translate(%d %d) scale(%s) translate(-960 -326)">%s</g>' % (*C, K, ring)
    # the round cover's shade and orbit
    song = '<circle cx="%d" cy="%d" r="%d" fill="#000" fill-opacity=".6"/>' % (*DISC, OR) + '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-opacity=".32" stroke-width="3"/>' % (*DISC, OR, c(B, .8))
    song += '<circle cx="%d" cy="%d" r="%d" fill="none" stroke="%s" stroke-opacity=".5" stroke-width="2"/>' % (*DISC, DR + 5, c(B, .8)) + ''.join('<path d="M%.1f %.1fL%.1f %.1f" stroke="%s" stroke-opacity=".6" stroke-width="2"/>' % (*on(DISC, OR + 6, a), *on(DISC, OR + 11, a), c(B, .85)) for a in range(0, 360, 30))
    defs = '<defs>%s</defs>' % G
    return dict(back=defs + sky + glow + limb, ring=defs + ring, song=defs + song, limb=defs + limb)

def orbit2():
    svg = lambda body: '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="%d" viewBox="0 0 1920 %d">%s</svg>' % (H, H, body)
    I = {}
    with tempfile.TemporaryDirectory() as t:
        for m, h in MODES.items():
            for n, b in scene(*h).items(): I[n + m] = os.path.join(t, n + m); open(I[n + m] + '.svg', 'w').write(svg(b))
        subprocess.check_call(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'svg_png.js')] + [p + '.svg' for p in I.values()])
        I = {n: Image.open(p + '.png').convert('RGBA') for n, p in I.items()}
    Y, X = np.mgrid[0:H, 0:1920].astype(float); ground = TOP + (X - 960) ** 2 / 2 / LR
    # the map's window: out to the panel's edges, to the middle, down to the planet; the dark ring and the planet, drawn sharp over it, give it its shape
    win = ((Y < ground + 6) & (X < HOLE[2]) & (Y < HOLE[3]) & (np.hypot(X - C[0], Y - C[1]) > MOAT - 8)).astype(float)
    for m in MODES:
        a = np.asarray(I['back' + m]).copy(); a[..., 3] = ((1 - win) * 255).round(); save('orbit2_back_orbit2' + m, Image.fromarray(a, 'RGBA').resize((960, H // 2), Image.BOX))
        for n, b in (('ring', RING), ('song', SONG), ('limb', LIMB)): save('orbit2_%s_orbit2%s' % (n, m), I[n + m].crop(b))
    # the big cover, dim
    x0, y0, x1, y1 = COVER; X, Y = (v[y0:y1, x0:x1] for v in (X, Y))
    a = win[:, ::-1][y0:y1, x0:x1]
    br = np.full(a.shape, .30)
    save('orbit2_cover', Image.fromarray(np.dstack([br * 255, br * 60, a * 0, a * 255]).round().astype('uint8'), 'RGBA').resize(((x1 - x0) // 2, (y1 - y0) // 2), Image.BOX))

    W = Widgets(); W.add('back', 'grad', 0, 0, 1920, H, 0, colors=['bg', 'bg'], span=[0, 720], hole=[HOLE[0], HOLE[1], HOLE[2] - HOLE[0], HOLE[3] - HOLE[1]], holeWhen='mapUp', holeInset=0, holeRadius=0, mapLayout='my_cluster/orbit2')
    W.add('scene', 'picture', 0, 0, 1920, H, 1, 1, picture='orbit2_back', own=True)
    W.add('cover_big', 'cover', x0, y0, x1 - x0, y1 - y0, 2, 1, mask='orbit2_cover', own=True, tile='song')
    for n, b in (('ring', RING), ('song', SONG), ('limb', LIMB)): W.add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 3, 1, picture='orbit2_' + n)
    def gauge(id, c, r, half, start, sweep, **k): q = r + half + 8; W.add(id, 'gauge', c[0] - q, c[1] - q, 2 * q, 2 * q, 4, 0, center=list(c), start=start, sweep=sweep, band=[r - half, r + half, 1], **k)
    gauge('revs', C, R, 7 * K, 135, 270, signal='rpm', min=0, max=6000, colors=['trail', 'trail2'], red=5000, redColor='danger', needle=[R - 11, R + 11, 2.5, 2.5], needleColor='fg')
    gauge('orbit', DISC, OR, 4, -90, 360, signal='mediaPct', min=0, max=100, colors=['song', 'song'], needle=[OR - 8, OR + 8, 4, 4], needleColor='fg')
    # in the ring
    x, y = C; W.text('mode', '{{mode}}', 'ob_mode', x - 110, 251, 220, 26, 'soft'); W.text('speed', '{{speed}}', 'ob_speed', x - 180, 304, 360, 96); W.text('speed_u', '{{u:speedLc}}', 'ob_unit', x - 60, 422, 120, 30, 'dim')
    # the song
    N = dict(showWhen='media'); x, y = DISC
    W.add('cover', 'cover', x - DR, y - DR, 2 * DR, 2 * DR, 5, 1, radius=DR, tile='track', color='dim')
    W.text('song_title', '{{mediaTitle}}', 'h_title', x - 210, 418, 420, 42, ellipsis=True, **N); W.text('song_artist', '{{mediaArtist}}', 'h_artist', x - 210, 464, 420, 32, 'song', ellipsis=True, **N)
    W.text('song_at', '{{mediaElapsed}}', 'h_label', x - 130, 504, 118, 27, align='right', **N); W.text('song_end', '{{mediaLeft}}', 'h_label', x + 12, 504, 118, 27, 'soft', 'left', **N)
    W.text('song_none', 'Nothing playing', 'h_label', x - 210, 426, 420, 28, 'dim', showWhen='!media')
    # on the planet
    y = 608
    W.add('pump', 'icon', 476, y - 2, 27, 29, 5, 2, icon='fuel', color='dim'); W.text('range', '{{range}} {{u:distLc}}', 'ob_val', 512, y, 140, 28, align='left')
    W.text('gear', '{{gear}}', 'ob_val', 710, y, 100, 28); W.text('time', '{{time}}', 'ob_val', 890, y, 140, 28)
    W.add('oil_i', 'icon', 1106, y - 9, 48, 44, 5, 2, icon='oilcan', color='dim'); W.text('oil', '{{oil}}°', 'ob_val', 1160, y, 90, 28, align='left')
    W.text('out', '{{ambient}} {{u:temp}}', 'ob_val', 1304, y, 140, 28, align='right')
    for i, (lab, val, unit) in enumerate((('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'), ('Boost', '{{boost}}', '{{u:boostLc}}'))):      # no map: three readings in its place
        x = 420 + (i - 1) * 180 - 85; k = dict(toggle='!mapUp', conn=3)
        W.text('mid_l%d' % i, lab, 'h_label', x, 256, 170, 28, 'dim', **k); W.text('mid_v%d' % i, val, 'ob_gear', x, 298, 170, 38, **k); W.text('mid_u%d' % i, unit, 'h_label', x, 350, 170, 28, 'dim', **k)
    layout('orbit2', 'Orbit V2', 'orbit2', W)
if __name__ == '__main__': orbit2()
