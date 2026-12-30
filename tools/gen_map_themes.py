#!/usr/bin/env python3
"""Writes the two themes with the map between their dials (and Prism Vector, a Prism without one): Vertex V2 (Vertex's rims from its pictures, grey blades inside
them, the right one showing the album cover) Prism (a hexagon with straight scales) Prism V2 (Prism with the gear under the speed and the song on the right) and Prism V3 (the song on its own cover). Needs Pillow and numpy.
Run tools/gen_dials.py first, tools/bake_fonts.py my_cluster after."""
import base64, json, math, os, sys, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from dial_png import png
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
HUD = os.path.join(ROOT, 'apps', 'my_cluster', 'hud'); FS = os.path.join(ROOT, 'tools', 'fonts-src')
K = 4                                                     # drawn 4 times the size
WHITE, GREY = (236, 238, 243), (150, 155, 165)
MODES = {'': dict(hot=(255, 52, 38), warm=(255, 150, 60)), '_sport': dict(hot=(255, 150, 20), warm=(255, 214, 90)), '_eco': dict(hot=(30, 130, 255), warm=(90, 210, 255))}

def save(name, im):
    with open(os.path.join(HUD, 'pictures', name + '.json'), 'w') as f: json.dump(png(im), f)
def load(name):
    """A picture of hud/pictures, unpacked as shared/pictures.js does."""
    p = json.load(open(os.path.join(HUD, 'pictures', name + '.json'))); ch, n = p['ch'], p['w'] * p['ch']
    b = zlib.decompress(base64.b64decode(p['z'])); was = bytearray(n); out = bytearray()
    for y in range(p['h']):
        f = b[y * (n + 1)]; s = bytearray(b[y * (n + 1) + 1:(y + 1) * (n + 1)])
        for i in range(n):
            a = s[i - ch] if i >= ch else 0; u = was[i]; c = was[i - ch] if i >= ch else 0; q = a + u - c
            pa, pb, pc = abs(q - a), abs(q - u), abs(q - c)
            s[i] = (s[i] + (0, a, u, (a + u) // 2, a if pa <= pb and pa <= pc else u if pb <= pc else c)[f]) & 255
        out += s; was = s
    return np.asarray(Image.frombytes('RGBA', (p['w'], p['h']), bytes(out))).astype(float)
def over(rgb, a, crgb, ca):
    """Premultiplied (rgb, a) under the premultiplied (crgb, ca); alphas 0..1."""
    return crgb + rgb * (1 - ca[..., None]), ca + a * (1 - ca)
def image(rgb, a):
    c = np.where(a[..., None] > 0, rgb / np.maximum(a[..., None], 1e-6), 0)
    return Image.fromarray(np.dstack([np.clip(c, 0, 255), a * 255]).round().astype('uint8'), 'RGBA')
def shape(box, pts, k=K):
    """A polygon's coverage 0..1 over a box of the panel."""
    x0, y0, x1, y1 = box; m = Image.new('L', ((x1 - x0) * k, (y1 - y0) * k)); ImageDraw.Draw(m).polygon([((x - x0) * k, (y - y0) * k) for x, y in pts], fill=255)
    return np.asarray(m.resize((x1 - x0, y1 - y0), Image.BOX)) / 255
def away(m, reach):
    """How far, px, each pixel is from the coverage m (0 on it), to reach."""
    ys, xs = np.nonzero(m > .5); pts = np.stack([xs, ys], 1); h, w = m.shape
    d = np.full((h, w), float(reach)); r = int(reach); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disc = np.hypot(yy, xx)
    for x, y in pts:
        a, b, c, e = max(0, y - r), min(h, y + r + 1), max(0, x - r), min(w, x + r + 1)
        np.minimum(d[a:b, c:e], disc[a - y + r:b - y + r, c - x + r:e - x + r], out=d[a:b, c:e])
    return d
mirror = lambda pts: [(1920 - x, y) for x, y in pts]

def layout(id, name, theme, W):
    json.dump(dict(schemaVersion=2, name=name, theme=theme, packWaste=2.2, _about='Made by tools/gen_map_themes.py (edit that and run it again).', widgets=W),
              open(os.path.join(HUD, 'layouts', id + '.json'), 'w'), indent=1, ensure_ascii=False)
class Widgets(list):
    def add(s, id, type, x, y, w, h, z, conn=0, **k): s.append(dict(id=id, type=type, z=z, x=round(x), y=round(y), w=round(w), h=round(h), conn=conn, **k))
    def text(s, id, t, font, x, y, w, h, color='fg', align='center', **k): s.add(id, 'text', x, y, w, h, 5, 2, text=t, font=font, color=color, align=align, **k)
    def back(s, hole, name):
        s.add('back', 'grad', 0, 0, 1920, 660, 0, colors=['bg', 'bg'], span=[0, 720], hole=hole, holeWhen='mapUp', holeInset=0, holeRadius=0, mapLayout='my_cluster/' + name)
        s.add('strip_l', 'grad', 0, 660, 1380, 60, 0, colors=['bg', 'bg'], span=[0, 720], stripRow='l')
        s.add('strip_r', 'grad', 1460, 660, 460, 60, 0, colors=['bg', 'bg'], span=[0, 720], stripRow='r')
    def strip(s, mode=True, engine=False):
        """The bottom row, clear of the seat-belt light and of BMW's gear letter."""
        L, R = dict(stripRow='l'), dict(stripRow='r')
        s.add('pump', 'icon', 220, 672, 30, 32, 5, 2, icon='fuel', color='dim', **L)
        s.text('range', '{{range}} ', 'k_val', 256, 672, 84, 32, align='right', **L); s.text('range_u', '{{u:distLc}}', 'k_unit', 342, 679, 50, 31, 'dim', 'left', **L)
        s.text('time', '{{time}}', 'k_val', 440, 672, 110, 32, align='left', **L)
        if mode: s.text('mode', '{{modeShort}}', 'i_m27', 1170, 677, 190, 28, 'accent', 'right', **L)
        s.text('out', '{{ambient}}', 'k_val', 1466 if engine else 1480, 672, 70 if engine else 96, 32, align='right', **R); s.text('out_u', '{{u:temp}}', 'k_unit', 1541 if engine else 1584, 679, 40 if engine else 50, 31, 'dim', 'left', **R)
        if engine:                                        # the coolant and the oil beside the weather
            for n, icon, x, y, w, h in (('coolant', 'therm', 1588, 666, 42, 42), ('oil', 'oilcan', 1722, 664, 50, 46)):
                s.add(n + '_i', 'icon', x, y, w, h, 5, 2, icon=icon, color='dim', **R); v = 1624 if n == 'coolant' else 1776
                s.text(n + '_v', '{{%s}}' % n, 'k_val', v, 672, 64, 32, align='right', **R); s.text(n + '_u', '°', 'k_unit', v + 67, 679, 16, 31, 'dim', 'left', **R)
    def middle(s, rows, y, dy):
        """Readings in the map's place while there is no map."""
        for r, row in enumerate(rows):
            for i, (lab, val, unit) in enumerate(row):
                x = 960 + (i - (len(row) - 1) / 2) * 180 - 85; yy = y + r * dy; k = dict(toggle='!mapUp')
                s.text('mid_l%d%d' % (r, i), lab, 'i_m22', x, yy, 170, 24, 'dim', **k); s.text('mid_v%d%d' % (r, i), val, 'i_m44', x, yy + 38, 170, 44, **k); s.text('mid_u%d%d' % (r, i), unit, 'i_m22', x, yy + 91, 170, 24, 'dim', **k)

# ---------------- Vertex V2
def vertex2():
    LB, RB = (66, 40, 770, 644), (1124, 40, 1854, 644)
    # the blade's inner edge: a tip under the top end, the notch, the foot (from a photo of BMW's own)
    EDGE = [(700, 134), (590, 160), (467, 338), (554, 602)]
    def rim(name, box, drop):
        """A Vertex picture's lines and numbers alone inside the rim; outside it as it is. -> premultiplied rgb, alpha, inside, px from the rim"""
        p = load(name); al = p[..., 3] / 255; rgb = p[..., :3] * al[..., None]
        for x0, y0, x1, y1 in drop: rgb[y0 - box[1]:y1 - box[1], x0 - box[0]:x1 - box[0]] = 0
        ink = rgb.max(2) / 255
        g = Image.fromarray((ink > .45).astype('uint8') * 255); d = ImageDraw.Draw(g)
        x = 712 if box is LB else 1920 - 712
        d.line([(x - box[0], 0), (x - box[0], box[3] - box[1])], fill=255)
        c = (500, 480) if box is LB else (1420, 480)
        ImageDraw.floodfill(g, (c[0] - box[0], c[1] - box[1]), 128)
        ins = np.asarray(g) == 128
        # the numbers and marks are inside too: close the holes
        ins = np.asarray(Image.fromarray(ins.astype('uint8') * 255).filter(ImageFilter.MaxFilter(3)))
        g = Image.fromarray(ins).convert('L'); ImageDraw.floodfill(g, (0, 0), 128); ImageDraw.floodfill(g, (g.width - 1, g.height // 2), 128); ImageDraw.floodfill(g, (0, g.height // 2), 128); ImageDraw.floodfill(g, (g.width - 1, 0), 128); ImageDraw.floodfill(g, (g.width - 1, g.height - 1), 128); ImageDraw.floodfill(g, (0, g.height - 1), 128)
        inside = np.asarray(g) != 128
        r = 70; out = ~inside; edge = out & (np.asarray(Image.fromarray(inside.astype('uint8') * 255).filter(ImageFilter.MaxFilter(3))) > 0)
        X = np.arange(inside.shape[1]) + box[0]; edge &= (X < 706) if box is LB else (X > 1920 - 706)
        D = away(edge, r)
        past = (X > 710) if box is LB else (X < 1920 - 710)                 # beyond the rim's open side: the map
        a = np.where(inside | past, ink, np.maximum(al, ink))
        return rgb, a, inside, D
    def blade(box, D, inside, pts):
        """The blade: its shape, and px from the rim as a soft edge that leaves the lit band free."""
        x0, y0, x1, y1 = box; L = box is LB
        far = lambda x: np.clip((590 - x) / 90, 0, 1); Y, X = np.mgrid[y0:y1, x0:x1].astype(float); X = X if L else 1919 - X
        end = 1 - np.clip((250 - Y) / 60, 0, 1) * (1 - far(X))             # the top end fades out before the last numbers
        poly = pts + ([(400, 640), (60, 640), (60, 40), (690, 40)] if L else mirror([(400, 640), (60, 640), (60, 40), (690, 40)]))
        ease = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((D - a) / (b - a), 0, 1))
        return shape(box, poly) * inside * ease(5, 46) * end, ease(20, 58), end      # its shape, how bright it is by the rim, its end
    def light(box):                                       # grey, brightest in the middle
        x0, y0, x1, y1 = box; Y, X = np.mgrid[y0:y1, x0:x1].astype(float)
        if box is not LB: X = 1919 - X
        return np.clip(1.08 - np.abs(Y - 300) / 520 - np.clip(X - 420, 0, 400) / 900, .3, 1)
    def hair(box, inside, pts, end):                      # the blade's bright edge
        x0, y0, x1, y1 = box; m = Image.new('L', ((x1 - x0) * K, (y1 - y0) * K)); ImageDraw.Draw(m).line([((x - x0) * K, (y - y0) * K) for x, y in pts], fill=255, width=6, joint='curve')
        e = np.asarray(m.resize((x1 - x0, y1 - y0), Image.BOX)) / 255 * .5 * inside * end
        return np.array([190, 196, 206.]) * e[..., None], e
    for mode, c in MODES.items():
        rgb, a, inside, D = rim('vertex_left_vertex' + mode, LB, [(330, 400, 770, 420), (520, 575, 620, 610), (676, 355, 770, 395)])
        b, lit, end = blade(LB, D, inside, EDGE); base = np.array([92, 96, 104.]) * (light(LB) * lit)[..., None]
        img = over(base * b[..., None], b, *hair(LB, inside, EDGE, end))
        img = over(*img, rgb, a); save('vertex2_left_vertex' + mode, image(*img))
    rgb, a, inside, D = rim('vertex_right', RB, [(1124, 295, 1400, 312), (1260, 575, 1415, 610)])
    b, lit, end = blade(RB, D, inside, mirror(EDGE)); l = light(RB) * lit
    img = over(*hair(RB, inside, mirror(EDGE), end), rgb, a); save('vertex2_right', image(*img))
    CB = (1330, 80, 1738, 616)                            # the cover's box, on the panel
    cut = np.s_[CB[1] - RB[1]:CB[3] - RB[1], CB[0] - RB[0]:CB[2] - RB[0]]
    outside = b.copy(); outside[cut] = 0; print('vertex2: blade outside the cover box', round(outside.max(), 2))
    b, l, lit = b[cut], l[cut], lit[cut]; Y, X = np.mgrid[CB[1]:CB[3], CB[0]:CB[2]].astype(float)
    bright = .8 * lit * np.clip(1.15 - np.abs(Y - 330) / 560, .5, 1) * (.36 + .64 * np.clip((X - 1470) / 90, 0, 1))      # dark enough for the numbers and the song on it
    save('vertex2_cover', Image.fromarray(np.dstack([bright * 255, l * 255, b * 0, b * 255]).round().astype('uint8'), 'RGBA'))
    # the map's window: up to the blades, soft at its edges, darker under the speed and the song
    HOLE = (468, 64, 1452, 616); q = 4; hb = Image.new('L', ((HOLE[2] - HOLE[0]) // q + 80, (HOLE[3] - HOLE[1]) // q + 80))
    E = [(736, 72), (722, 122), (606, 160), (478, 338), (564, 610)]
    ImageDraw.Draw(hb).polygon([((x - HOLE[0]) / q + 40, (y - HOLE[1]) / q + 40) for x, y in E + mirror(E)[::-1]], fill=255)
    m = np.asarray(hb.filter(ImageFilter.GaussianBlur(9)))[40:-40, 40:-40] / 255
    m = np.clip((m - .5) * 2, 0, 1) ** .7
    h, w = m.shape; Y, X = np.mgrid[0:h, 0:w].astype(float) * q; X += HOLE[0] + q / 2; Y += HOLE[1] + q / 2
    for cx, cy, rx, ry, k in ((560, 372, 190, 130, .72), (1368, 350, 220, 220, .82)):
        m *= 1 - k * np.exp(-(((X - cx) / rx) ** 4 + ((Y - cy) / ry) ** 4))
    save('vertex2_window', image(np.zeros((h, w, 3)), 1 - m))
    W = Widgets(); W.back([HOLE[0], HOLE[1], HOLE[2] - HOLE[0], HOLE[3] - HOLE[1]], 'vertex2')
    W.add('window', 'picture', HOLE[0], HOLE[1], HOLE[2] - HOLE[0], HOLE[3] - HOLE[1], 1, 1, picture='vertex2_window', own=True)
    for w in json.load(open(os.path.join(HUD, 'layouts', 'vertex.json')))['widgets']:
        if w['type'] == 'gauge': W.append(dict(w, conn=0))
    W.add('cover_big', 'cover', CB[0], CB[1], CB[2] - CB[0], CB[3] - CB[1], 3, 1, mask='vertex2_cover', tile='blade')
    W.add('pic_left', 'picture', LB[0], LB[1], LB[2] - LB[0], LB[3] - LB[1], 4, 1, picture='vertex2_left'); W.add('pic_right', 'picture', RB[0], RB[1], RB[2] - RB[0], RB[3] - RB[1], 4, 1, picture='vertex2_right')
    W.text('speed', '{{speed}}', 'i_b112n', 435, 306, 250, 86, 'text'); W.text('speed_u', '{{u:speedLc}}', 'i_m27', 500, 404, 120, 28, 'dim')
    C = 1368; N = dict(showWhen='media')
    W.add('cover', 'cover', C - 68, 184, 136, 136, 5, 1, radius=4, tile='track', color='dim')
    W.text('song_title', '{{mediaTitle}}', 'h_title', C - 125, 340, 250, 42, ellipsis=True, **N); W.text('song_artist', '{{mediaArtist}}', 'h_artist', C - 125, 385, 250, 32, ellipsis=True, **N)
    W.text('song_none', 'Nothing playing', 'h_label', C - 125, 346, 250, 28, 'dim', showWhen='!media')
    W.text('song_left', '{{mediaElapsed}}', 'h_label', C + 5, 424, 120, 27, align='right', **N)
    W.add('song_bar', 'meter', C - 125, 456, 250, 6, 5, 1, signal='mediaPct', min=0, max=100, segments=50, gap=0, colors=['needle'] * 3, showWhen='media')
    W.middle([(('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'), ('Boost', '{{boost}}', '{{u:boostLc}}'))], 300, 0)
    W.strip(); layout('vertex2', 'Vertex V2', 'vertex', W)

# ---------------- Prism, and Prism Vector: no map, glass panels and a mesh of triangles in its place
VECTOR = {'': dict(mesh=(38, 130, 200), low=(5, 16, 38), high=(16, 74, 138), light=(214, 216, 204), floor=(0, 92, 224), edges=((52, 128, 255), (255, 44, 52))),
          '_sport': dict(mesh=(176, 98, 24), low=(28, 13, 4), high=(112, 54, 10), light=(255, 224, 178), floor=(206, 92, 0), edges=((255, 170, 50), (255, 60, 40))),
          '_eco': dict(mesh=(30, 140, 220), low=(3, 18, 42), high=(10, 84, 160), light=(200, 224, 240), floor=(0, 110, 235), edges=((90, 210, 255), (90, 210, 255)))}
def vectors(B, c, right):
    """The left half of the inside, up to the panel's middle."""
    w, h = (B[2] - B[0]) * K, (B[3] - B[1]) * K; P = lambda pts: [((x - B[0]) * K, (y - B[1]) * K) for x, y in pts]
    Y, X = np.mgrid[0:h, 0:w].astype('float32') / K; X += B[0]; Y += B[1]; col = lambda v: np.array(v, 'float32')
    def drawn(f): m = Image.new('L', (w, h)); f(ImageDraw.Draw(m)); return np.asarray(m, 'float32')[..., None] / 255
    a = np.zeros((h, w, 3), 'float32')
    # the light on the floor
    fl = np.exp(-((X - 930) / 230) ** 2) * np.clip((Y - 470) / 135, 0, 1) ** 2 * np.clip((616 - Y) / 8, 0, 1); a += (fl * .8)[..., None] * col(c['floor'])
    # the mesh, dimmer right behind the speed
    G, T = 54, 54 / math.sqrt(3)
    def mesh(d):
        for k in range(8): d.line(P([(960 - k * G, 0), (960 - k * G, 700)]), fill=150, width=6)
        for n in range(-8, 30):
            y = 270 + (n - 8) * 2 * T
            for s in (1, -1): d.line(P([(960, y), (960 - 8 * G, y + s * 8 * T)]), fill=190, width=6)
        for k in range(8):
            for n in range(-4, 16):
                (x, y), = P([(960 - k * G, 270 + (n - 8) * 2 * T + (k % 2) * T)]); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=255)
    r = np.hypot((X - 960) / 290, (Y - 300) / 215); near = np.exp(-(((X - 960) / 165) ** 4 + ((Y - 280) / 78) ** 4))
    f = np.clip(1.2 - r, 0, 1) * (1 - .82 * near) * np.clip((Y - 84) / 60, 0, 1)
    a += drawn(mesh) * np.minimum(f * 1.35, 1)[..., None] * col(c['mesh'])
    # two panes of glass beside the band, lit from its foot
    A, M, L, F = (716, 112), (628, 210), (545, 302), (752, 592); R, S = (937, 592), (804, 592)      # floating over the floor, flat below
    for pane, k in (([A, R, S, M], 1), ([M, S, F, L], .92)):
        m = drawn(lambda d: d.polygon(P(pane), fill=255)); t = np.clip((Y - 112) / 480, 0, 1) ** 1.5
        g = col(c['low']) * (1 - t)[..., None] + col(c['high']) * t[..., None]
        li = np.exp(-(((X - 742) * .85 + (Y - 596) * .42) / 78) ** 2) * np.clip((Y - 330) / 250, 0, 1) ** 1.5 * .78
        a = a * (1 - m) + m * k * (g * (1 - li[..., None]) + col(c['light']) * li[..., None])
    def line(pts, width, v, fade=None):
        nonlocal a; m = drawn(lambda d: d.line(P(pts), fill=255, width=round(width * K), joint='curve')); m = m if fade is None else m * fade[..., None]; a = a * (1 - m) + m * col(v)
    line([M, S], 4, (0, 0, 0)); line([M, S], 1.6, c['edges'][0] if not right else c['floor'], np.clip((Y - 470) / 120, 0, 1))
    line([A, M, L], 1.6, (120, 132, 150), np.clip((330 - Y) / 160, .25, .8)); line([A, R], 2, c['edges'][right], np.clip(1.1 - np.abs(Y - 330) / 300, .25, 1))
    line([R, F], 2, c['floor']); line([(730, 612), (888, 612)], 3.4, c['edges'][right], np.clip((X - 735) / 25, 0, 1) * np.clip((892 - X) / 60, .0, 1))
    return Image.fromarray(np.clip(a, 0, 255).round().astype('uint8'))

def prism(vector=False, song=0):                          # song: 2 is Prism V2, 3 Prism V3
    B = (90, 34, 960 if vector else 762, 652)                                # the left picture; the right one mirrors it
    TOP, BEND, FOOT = (556, 84), (365, 300), (588, 612)   # the scale's edge
    REACH = 150                                           # px from the edge to the band's inner side, along x
    INNER = [(x + REACH, y) for x, y in (TOP, BEND, FOOT)]
    y0, y1 = TOP[1], FOOT[1]; frac = lambda y: (y1 - y) / (y1 - y0)
    def ex(y): return TOP[0] + (BEND[0] - TOP[0]) * (y - TOP[1]) / (BEND[1] - TOP[1]) if y < BEND[1] else BEND[0] + (FOOT[0] - BEND[0]) * (y - BEND[1]) / (FOOT[1] - BEND[1])
    # km/h on the panel's y: even to 120 at the bend, closer above it, as on BMW's own
    KMH = [(0, 612), (120, 300), (150, 226), (200, 156), (260, 84)]
    def at(stops, v):
        for (a, p), (b, q) in zip(stops, stops[1:]):
            if v <= b: return p + (q - p) * (v - a) / (b - a)
    RPM = [(0, 612), (6, 84)]
    def pic(right, mode):
        c = MODES[mode]; w, h = B[2] - B[0], B[3] - B[1]; P = lambda pts: [((x - B[0]) * K, (y - B[1]) * K) for x, y in pts]
        im = Image.new('RGB', (w * K, h * K)); al = Image.new('L', im.size, 255); d, m = ImageDraw.Draw(im), ImageDraw.Draw(al)
        # a soft glow outside the foot
        g = Image.new('RGB', (w, h)); gd = ImageDraw.Draw(g); gd.line([(455 - B[0], 500 - B[1]), (545 - B[0], 596 - B[1])], fill=tuple(round(v * .5) for v in c['hot']), width=54); im.paste(g.filter(ImageFilter.GaussianBlur(30)).resize(im.size, Image.BICUBIC))
        if vector: im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(vectors(B, VECTOR[mode], right)))); d = ImageDraw.Draw(im)
        band = [TOP, BEND, FOOT] + INNER[::-1]; d.polygon(P(band), fill=(13, 18, 27))
        # fine slanted hatching, strongest at the foot
        hat = Image.new('L', im.size); hd = ImageDraw.Draw(hat)
        for i in range(0, 700, 7): hd.line(P([(300, 200 + i), (760, 20 + i)]), fill=255, width=6)
        bm = Image.new('L', im.size); ImageDraw.Draw(bm).polygon(P(band), fill=255)
        f = np.asarray(hat) / 255 * (np.asarray(bm) / 255); Y = np.arange(h * K)[:, None] / K + B[1]
        f = f * (np.clip((Y - 330) / 280, 0, 1) ** 1.6 * .30 + .05)
        a = np.asarray(im).astype(float); a += f[..., None] * (np.array([90, 140, 200.]) - a); im = Image.fromarray(a.round().astype('uint8')); d = ImageDraw.Draw(im)
        # see-through past the inner side: the map
        if not vector: m.polygon(P(INNER + [(B[2] + 5, FOOT[1] + 60), (B[2] + 5, B[1] - 5), (INNER[0][0], B[1] - 5)]), fill=0)
        m.rectangle([P([(B[0], FOOT[1])])[0], P([(B[2], B[3])])[0]], fill=255); m.rectangle([P([(B[0], B[1])])[0], P([(B[2], TOP[1])])[0]], fill=255)
        def line(pts, w, col): d.line(P(pts), fill=col, width=round(w * K), joint='curve'); m.line(P(pts), fill=255, width=round(w * K), joint='curve')
        line(INNER, 1.6, (74, 82, 96))
        # the marks and the edge
        stops = RPM if right else KMH; red = lambda v: right and v >= 5
        RED = (255, 46, 34)
        for v in ([i / 5 for i in range(31)] if right else range(0, 261, 10)):
            y = at(stops, v); big = abs(v - round(v)) < 1e-6 if right else v in (0, 30, 60, 90, 120, 150, 200, 260); x = ex(y)
            if v in (0, stops[-1][0]): continue
            line([(x + 3, y), (x + (40 if big else 24), y)], 3.4 if big else 2.2, RED if red(v) else WHITE)
        edge = [(FOOT[0] + REACH, FOOT[1]), FOOT, BEND, TOP, (TOP[0] + 90, TOP[1])]
        line(edge[:3], 6, WHITE)
        yr = at(RPM, 5)
        if right: line([BEND, (ex(yr), yr)], 6, WHITE); line([(ex(yr), yr), TOP], 6, RED); line(edge[3:], 3.4, RED)
        else: line([BEND, TOP], 6, WHITE); line(edge[3:], 3.4, WHITE)
        d.ellipse([P([(BEND[0] - 3, BEND[1] - 3)])[0], P([(BEND[0] + 3, BEND[1] + 3)])[0]], fill=WHITE)
        for i, col in enumerate((c['warm'], c['warm'], RED)):      # three dashes run on past the top
            x = TOP[0] + 96 + i * 18
            if x + 14 < B[2]: line([(x, TOP[1]), (x + 13, TOP[1])], 3.4, col)
        # the stepped line under the dial
        line([(110, 622), (330, 622), (352, 642), (470, 642)], 3, (196, 200, 210))
        im, al = im.resize((w, h), Image.BOX), al.resize((w, h), Image.BOX)
        if right: im, al = im.transpose(Image.FLIP_LEFT_RIGHT), al.transpose(Image.FLIP_LEFT_RIGHT)
        # the numbers, outside the edge
        big = Image.new('RGB', im.size); tm = Image.new('L', (w * K, h * K)); t = ImageDraw.Draw(tm); tr = Image.new('L', (w * K, h * K)); t2 = ImageDraw.Draw(tr)
        fo = ImageFont.truetype(os.path.join(FS, 'BladeWide.ttf'), 40 * K)
        for v in (range(0, 7) if right else (0, 30, 60, 90, 120, 150, 200, 260)):
            y = at(stops, v); x = ex(y) - (26 if y > 100 else 22); y = y - (6 if v == 0 else 0); bb = fo.getbbox('0', anchor='ls')
            X = (w - (x - B[0])) if right else x - B[0]
            (t2 if red(v) else t).text((X * K, (y - B[1]) * K - (bb[1] + bb[3]) / 2), str(v), font=fo, fill=255, anchor='ls' if right else 'rs')
        for mk, col in ((tm, WHITE), (tr, RED)): im.paste(Image.new('RGB', im.size, col), (0, 0), mk.resize(im.size, Image.BOX))
        im = im.convert('RGBA'); im.putalpha(al); return im
    id = 'prismvector' if vector else 'prism'
    if not song:                                          # Prism V2 and V3 show Prism's pictures
      for mode in MODES:
        save(id + '_left_prism' + mode, pic(False, mode)); save(id + '_right_prism' + mode, pic(True, mode))
    CB = (1328, 84, 1900, 612)                            # Prism V3: the cover's box behind the numbers and the song
    if song == 3:
        im = Image.new('L', ((CB[2] - CB[0]) * K, (CB[3] - CB[1]) * K)); P = lambda pts: [((x - CB[0]) * K, (y - CB[1]) * K) for x, y in pts]
        ImageDraw.Draw(im).polygon(P([(1920 - TOP[0] + 5, TOP[1]), (1920 - BEND[0] + 5, BEND[1]), (1920 - FOOT[0] + 5, FOOT[1]), (CB[2], FOOT[1]), (CB[2], TOP[1])]), fill=255)
        shape = np.asarray(im.resize((CB[2] - CB[0], CB[3] - CB[1]), Image.BOX)) / 255; Y, X = np.mgrid[CB[1]:CB[3], CB[0]:CB[2]].astype(float)
        soft = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
        out = X - np.array([1920 - ex(y) for y in Y[:, 0]])[:, None]                      # px from the gauge
        shape = shape * soft((402 - out) / 44) * soft((CB[2] - X) / 30) * soft((Y - CB[1]) / 10 + .2) * soft((CB[3] - Y) / 14)      # its far side runs along the gauge's
        # holes for the numbers of the picture under it
        n = np.asarray(pic(True, '').convert('RGB')).astype(float); x0 = CB[0] - (1920 - B[2]); y0_ = CB[1] - B[1]; n = np.pad(n, ((0, 0), (0, 200), (0, 0)))[y0_:y0_ + shape.shape[0], x0:x0 + shape.shape[1]]
        ink = np.where(out > 9, np.clip((n.max(2) - 70) / 170, 0, 1), 0)
        bright = .30 + .24 * np.clip((out - 70) / 120, 0, 1); bright *= 1 - .55 * np.exp(-(((X - 1722) / 160) ** 4 + ((Y - 440) / 90) ** 4))      # darker under the song
        save('prism3_cover', Image.fromarray(np.dstack([bright * 255, (.25 + .75 * np.clip(1 - out / 380, 0, 1)) * 85, shape * 0, shape * (1 - ink) * 255]).round().astype('uint8'), 'RGBA'))
    HOLE = [516, 92, 888, 512]
    W = Widgets(); W.back(HOLE, 'prism')
    if vector: W[0] = {k: v for k, v in W[0].items() if not k.startswith('hole') and k != 'mapLayout'}
    else: W.add('fade_top', 'grad', HOLE[0], HOLE[1], HOLE[2], 60, 1, 1, colors=['bg', 'clear'], span=[HOLE[1], HOLE[1] + 60]); W.add('fade_low', 'grad', HOLE[0], 550, HOLE[2], 56, 1, 1, colors=['clear', 'bg'], span=[550, 600])
    for side in ('left', 'right'):
        R = side == 'right'; X = lambda x: 1920 - x if R else x
        W.add('pic_' + side, 'picture', 1920 - B[2] if R else B[0], B[1], B[2] - B[0], B[3] - B[1], 2, 1, picture=id + '_' + side)
        x0, x1 = BEND[0] - 4, INNER[2][0] + 4
        W.add('live_' + side, 'level', X(x1) if R else x0, y0, x1 - x0, y1 - y0 - 3, 3, signal='rpm' if R else 'speed', min=0, max=6000 if R else 260,
              **({} if R else dict(scale=[[v, round(frac(y), 5)] for v, y in KMH])), **{'from': y1, 'to': y0},
              mark=5, glow=[60, .4], markColor='fg', fillColor='trail', bend=[X(TOP[0]), X(BEND[0]), X(round(ex(y1 - 3), 1)), BEND[1]], reach=[46, REACH, -1 if R else 1])
    W.text('unit_l', '{{u:speedLc}}', 'i_m24', 590, 46, 90, 27, align='left'); W.text('unit_r', 'rpm x1000', 'i_m24', 1200, 46, 130, 27, align='right')
    if vector:
        W.text('speed', '{{speed}}', 'x_num', 820, 226, 280, 62); W.text('speed_u', '{{u:speedLc}}', 'i_m27', 900, 304, 120, 30)
        for i, (lab, val) in enumerate((('Oil', '{{oil}}'), ('Coolant', '{{coolant}}'))):
            x = 100 + i * 115; W.text('l%d' % i, lab, 'i_m22', x, 462, 110, 24, 'dim'); W.text('v%d' % i, val, 'i_m44', x, 498, 110, 44); W.text('u%d' % i, '{{u:temp}}', 'i_m22', x, 552, 110, 24, 'dim')
    elif song != 3:
        # the engine's temperatures beside the map (without it they stand in the middle)
        T = (('coolant', 'Coolant', 76 if song else 140), ('oil', 'Oil', 194 if song else 1650))
        for n, lab, x in T:
            W.text(n + '_l', lab, 'i_m22', x, 340, 116, 24, 'dim', toggle='mapUp'); W.text(n + '_v', '{{%s}}{{u:temp}}' % n, *(('i_m36', x, 374, 116, 38) if song else ('i_m44', x - 15, 374, 146, 46)), toggle='mapUp')
        W.text('speed', '{{speed}}', 'x_num', 60, 462, 250, 62, align='right'); W.text('speed_u', '{{u:speedLc}}', 'i_m24', 316, 500, 70, 27, 'dim', 'left')
    if song == 3:                                           # the speed over the gear, at the middle of the gauge's height
        C = 158; W.text('speed', '{{speed}}', 'x_num', C - 125, 176, 250, 62); W.text('speed_u', '{{u:speedLc}}', 'i_m24', C - 50, 248, 100, 27, 'dim')
        W.text('gear', '{{gear}}', 'x_num2', C - 100, 424, 200, 48); W.text('mode', '{{modeShort}}', 'i_m24', C - 100, 486, 200, 27, 'accent')
    if song == 3:                                           # the song on its cover, on the right
        C, N = 1722, dict(showWhen='media')
        W.add('cover_big', 'cover', CB[0], CB[1], CB[2] - CB[0], CB[3] - CB[1], 3, 1, mask='prism3_cover', tile='trail')
        W.add('cover', 'cover', C - 75, 205, 150, 150, 5, 1, radius=4, tile='track', color='dim')
        W.text('song_title', '{{mediaTitle}}', 'h_title', C - 125, 371, 250, 42, ellipsis=True, **N); W.text('song_artist', '{{mediaArtist}}', 'h_artist', C - 125, 416, 250, 32, ellipsis=True, **N)
        W.text('song_none', 'Nothing playing', 'h_label', C - 125, 379, 250, 28, 'dim', showWhen='!media')
        W.text('song_left', '{{mediaElapsed}}', 'h_label', C - 45, 458, 120, 27, align='right', **N)
        W.add('song_bar', 'meter', C - 75, 491, 150, 6, 5, 1, signal='mediaPct', min=0, max=100, segments=50, gap=0, colors=['accent'] * 3, showWhen='media')
    elif song:                                            # the gear under the speed, the song on the right
        W.text('gear', '{{gear}}', 'x_num2', 160, 546, 150, 48, align='right'); W.text('mode', '{{modeShort}}', 'i_m22', 316, 568, 110, 24, 'accent', 'left')
        C, N = 1735, dict(showWhen='media')
        W.add('cover', 'cover', C - 75, 286, 150, 150, 5, 1, radius=4, tile='track', color='dim')
        W.text('song_title', '{{mediaTitle}}', 'h_title', C - 125, 452, 250, 42, ellipsis=True, **N); W.text('song_artist', '{{mediaArtist}}', 'h_artist', C - 125, 497, 250, 32, ellipsis=True, **N)
        W.text('song_none', 'Nothing playing', 'h_label', C - 125, 460, 250, 28, 'dim', showWhen='!media')
        W.text('song_left', '{{mediaElapsed}}', 'h_label', C + 5, 542, 120, 27, align='right', **N)
        W.add('song_bar', 'meter', C - 125, 576, 250, 6, 5, 1, signal='mediaPct', min=0, max=100, segments=50, gap=0, colors=['accent'] * 3, showWhen='media')
    else: W.text('gear', '{{gear}}', 'x_num', 1610, 462, 200, 62, align='center'); W.text('mode', '{{modeShort}}', 'i_m24', 1610, 546, 200, 27, 'accent')
    if song == 3: W.middle([(('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'), ('Boost', '{{boost}}', '{{u:boostLc}}'))], 290, 0)
    elif not vector: W.middle([(('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'), ('Boost', '{{boost}}', '{{u:boostLc}}')), (('Oil', '{{oil}}', '{{u:temp}}'), ('Fuel', '{{fuelPct}}', '%'), ('Coolant', '{{coolant}}', '{{u:temp}}'))], 212, 164)
    W.strip(mode=False, engine=song == 3); layout('prism%d' % song if song else id, 'Prism V%d' % song if song else 'Prism Vector' if vector else 'Prism', 'prism', W)

if __name__ == '__main__':                               # all, or the ones named
    for n, f in dict(vertex2=vertex2, prism=prism, prism2=lambda: prism(song=2), prism3=lambda: prism(song=3), prismvector=lambda: prism(True)).items():
        if n in (sys.argv[1:] or [n]): f()
