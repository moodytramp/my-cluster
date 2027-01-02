#!/usr/bin/env python3
"""Writes the two themes with the map between their dials and the song on its cover on the right: Vertex (rims after BMW's own, a grey blade with a lit edge
inside each) and Prism (a hexagon with straight scales). Needs Pillow and numpy. Run tools/gen_dials.py first, tools/bake_fonts.py my_cluster after."""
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
def load(name, folder=os.path.join(HUD, 'pictures')):
    """A picture of hud/pictures, unpacked as shared/pictures.js does."""
    p = json.load(open(os.path.join(folder, name + '.json'))); ch, n = p['ch'], p['w'] * p['ch']
    b = zlib.decompress(base64.b64decode(p['z'])); was = bytearray(n); out = bytearray()
    for y in range(p['h']):
        f = b[y * (n + 1)]; s = bytearray(b[y * (n + 1) + 1:(y + 1) * (n + 1)])
        for i in range(n):
            a = s[i - ch] if i >= ch else 0; u = was[i]; c = was[i - ch] if i >= ch else 0; q = a + u - c
            pa, pb, pc = abs(q - a), abs(q - u), abs(q - c)
            s[i] = (s[i] + (0, a, u, (a + u) // 2, a if pa <= pb and pa <= pc else u if pb <= pc else c)[f]) & 255
        out += s; was = s
    return np.asarray(Image.frombytes('RGBA' if p['ch'] == 4 else 'RGB', (p['w'], p['h']), bytes(out)).convert('RGBA')).astype(float)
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
def smooth(D, n=7):
    """A running mean over n px both ways, twice: evens the steps out of a distance."""
    k = np.ones(n) / n; f = lambda v: np.convolve(np.pad(v, n // 2, mode='edge'), k, 'valid')
    for _ in range(2): D = np.apply_along_axis(f, 1, np.apply_along_axis(f, 0, D))
    return D
mirror = lambda pts: [(1920 - x, y) for x, y in pts]

def layout(id, name, theme, W):
    json.dump(dict(schemaVersion=2, name=name, theme=theme, packWaste=2.2, _about='Made by tools/gen_map_themes.py (edit that and run it again).', widgets=W),
              open(os.path.join(HUD, 'layouts', id + '.json'), 'w'), indent=1, ensure_ascii=False)
class Widgets(list):
    def add(s, id, type, x, y, w, h, z, conn=0, **k): s.append(dict(id=id, type=type, z=z, x=round(x), y=round(y), w=round(w), h=round(h), conn=conn, **k))
    def text(s, id, t, font, x, y, w, h, color='fg', align='center', **k): s.add(id, 'text', x, y, w, h, 5, k.pop('conn', 2), text=t, font=font, color=color, align=align, **k)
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
    def middle(s, rows, y, dy, step=180):
        """Readings in the map's place while there is no map."""
        for r, row in enumerate(rows):
            for i, (lab, val, unit) in enumerate(row):
                x = 960 + (i - (len(row) - 1) / 2) * step - 85; yy = y + r * dy; k = dict(toggle='!mapUp')
                s.text('mid_l%d%d' % (r, i), lab, 'i_m22', x, yy, 170, 24, 'dim', **k); s.text('mid_v%d%d' % (r, i), val, 'i_m44', x, yy + 38, 170, 44, **k); s.text('mid_u%d%d' % (r, i), unit, 'i_m22', x, yy + 91, 170, 24, 'dim', **k)

# ---------------- Vertex (its second version: id vertex2), from the pictures and the layout of the first, which tools/gen_dials.py makes
FIRST = os.path.join(ROOT, 'tools', 'dials', 'vertex')
def vertex2():
    LB, RB = (66, 40, 770, 644), (1124, 40, 1854, 644)
    # after BMW's own panel: a grey blade with a bevelled inner edge (tip, notch, foot); between it and the rim, LINE px, the lit band fades inwards
    EDGE = [(712, 119), (606, 146), (467, 338), (554, 640)]; LINE = 54
    def rim(name, box, drop):
        """A Vertex picture's lines and numbers alone inside the rim; outside it as it is. -> premultiplied rgb, alpha, inside, px from the rim"""
        p = load(name, FIRST); al = p[..., 3] / 255; rgb = p[..., :3] * al[..., None]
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
        # the marks stand inwards from the rim: fill them in, so that the distance is the rim's own
        P = 40; w = Image.new('L', (g.width + 2 * P, g.height + 2 * P)); w.paste(Image.fromarray(inside.astype('uint8') * 255), (P, P)); q = 16; ry, rx = np.mgrid[-q:q + 1, -q:q + 1]; disc = np.argwhere(np.hypot(ry, rx) <= q) - q
        m = np.asarray(w) > 0; grow = lambda m: np.logical_or.reduce([np.roll(m, (dy, dx), (0, 1)) for dy, dx in disc]); whole = ~grow(~grow(m)); whole = whole[P:-P, P:-P] | inside
        r = 70; edge = ~whole & (np.asarray(Image.fromarray(whole.astype('uint8') * 255).filter(ImageFilter.MaxFilter(3))) > 0)
        X = np.arange(inside.shape[1]) + box[0]; edge &= (X < 706) if box is LB else (X > 1920 - 706)
        D = away(edge, r); D = smooth(D)
        past = (X > 710) if box is LB else (X < 1920 - 710)                 # beyond the rim's open side: the map
        a = np.where(inside | past, ink, np.maximum(al, ink))
        return rgb, a, inside, D
    def panel(box, D, inside):
        """-> the blade's shape; its edges, and what fades the band (premultiplied, alpha)"""
        x0, y0, x1, y1 = box; k = 2; Y, X = np.mgrid[y0:y1, x0:x1] + .5; X = X if box is LB else 1920 - X
        poly = EDGE + [(400, 700), (60, 700), (60, 40), (706, 40)]
        left = shape(box, poly if box is LB else mirror(poly)); body = left * inside * np.clip(D - LINE + .5, 0, 1)
        far = np.full(X.shape, 1e9)                       # px from the inner edge
        for (ax, ay), (bx, by) in zip(EDGE, EDGE[1:]):
            t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1); far = np.minimum(far, np.hypot(X - ax - t * (bx - ax), Y - ay - t * (by - ay)))
        soft = np.clip((Y - 150) / 60, .35, 1)            # the bevel thins out along the narrow tip
        dark = np.clip(1.6 - np.abs(far - 11), 0, 1) * .5 * body * soft; bright = np.clip(1.5 - far, 0, 1) * .5 * body; step = np.clip(10 - far, 0, 1) * .10 * body * soft
        ink = over(np.array([200, 202, 214.]) * step[..., None], step, np.zeros(X.shape + (3,)), dark); ink = over(*ink, np.array([190, 194, 208.]) * bright[..., None], bright)
        t = np.clip((D - 5) / 41, 0, 1); fade = t * t * (3 - 2 * t) * inside * (D <= LINE + .5) * np.where(Y > 480, 1 - np.clip((X - 460) / 60, 0, 1), 1) * (X < 706)
        line = np.clip(1.3 - np.abs(D - LINE), 0, 1) * left * inside * .4      # its outer edge
        ink = over(*ink, np.array([190, 194, 208.]) * line[..., None], line)
        return body, over(np.zeros(X.shape + (3,)), fade, *ink)
    def dress(box, D, inside, rgb, a):
        body, img = panel(box, D, inside); return body, over(*img, rgb, a)
    for mode, c in MODES.items():
        rgb, a, inside, D = rim('vertex_left_vertex' + mode, LB, [(330, 400, 770, 420), (520, 575, 620, 610), (676, 355, 770, 395)])
        b, img = dress(LB, D, inside, rgb, a)
        for x0, x1, y0, y1, ink in ((350, 764, 410.2, 411.8, (112, 118, 128)), (350, 404, 408, 414, dict(_sport=(255, 178, 26), _eco=(63, 180, 255)).get(mode, (244, 246, 248)))):      # Vertex's line under the speed
            m = shape(LB, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 5); img = over(*img, np.array(ink, float) * m[..., None], m)
        save('vertex2_left_vertex' + mode, image(*img))
    Y = np.mgrid[LB[1]:LB[3], LB[0]:LB[2]][0].astype(float)
    BB = (180, 100, 712, 584); cut = np.s_[BB[1] - LB[1]:BB[3] - LB[1], BB[0] - LB[0]:BB[2] - LB[0]]
    save('vertex2_blade', image(np.array([76, 77, 87.]) * ((1.12 - .34 * np.clip((Y - 130) / 440, 0, 1)) * b)[..., None], b).crop((BB[0] - LB[0], BB[1] - LB[1], BB[2] - LB[0], BB[3] - LB[1])).resize(((BB[2] - BB[0]) // 2, (BB[3] - BB[1]) // 2), Image.BOX))
    rgb, a, inside, D = rim('vertex_right', RB, [(1124, 295, 1400, 312), (1260, 575, 1415, 610)])
    b, img = dress(RB, D, inside, rgb, a); save('vertex2_right', image(*img))
    CB = (1204, 100, 1744, 584)                           # the cover's box, on the panel
    cut = np.s_[CB[1] - RB[1]:CB[3] - RB[1], CB[0] - RB[0]:CB[2] - RB[0]]
    outside = b.copy(); outside[cut] = 0; print('vertex2: blade outside the cover box', round(outside.max(), 2))
    b = b[cut]; Y, X = np.mgrid[CB[1]:CB[3], CB[0]:CB[2]].astype(float); l = b * .8
    bright = .72 * np.clip(1.15 - np.abs(Y - 330) / 560, .5, 1) * (.36 + .64 * np.clip((X - 1470) / 90, 0, 1))      # dark enough for the numbers and the song on it
    save('vertex2_cover', Image.fromarray(np.dstack([bright * 255, l * 255, b * 0, b * 255]).round().astype('uint8'), 'RGBA').resize(((CB[2] - CB[0]) // 2, (CB[3] - CB[1]) // 2), Image.BOX))
    # the map's window: up to the blades, soft at its edges, darker under the speed and the song
    HOLE = (468, 64, 1452, 616); q = 4; hb = Image.new('L', ((HOLE[2] - HOLE[0]) // q + 80, (HOLE[3] - HOLE[1]) // q + 80))
    E = [(736, 72), (726, 124), (618, 154), (478, 338), (564, 610)]
    ImageDraw.Draw(hb).polygon([((x - HOLE[0]) / q + 40, (y - HOLE[1]) / q + 40) for x, y in E + mirror(E)[::-1]], fill=255)
    m = np.asarray(hb.filter(ImageFilter.GaussianBlur(9)))[40:-40, 40:-40] / 255
    m = np.clip((m - .5) * 2, 0, 1) ** .7
    h, w = m.shape; Y, X = np.mgrid[0:h, 0:w].astype(float) * q; X += HOLE[0] + q / 2; Y += HOLE[1] + q / 2
    for cx, cy, rx, ry, k in ((582, 364, 210, 110, .72), (1368, 350, 220, 220, .82)):
        m *= 1 - k * np.exp(-(((X - cx) / rx) ** 4 + ((Y - cy) / ry) ** 4))
    save('vertex2_window', image(np.zeros((h, w, 3)), 1 - m))
    W = Widgets(); W.back([HOLE[0], HOLE[1], HOLE[2] - HOLE[0], HOLE[3] - HOLE[1]], 'vertex2')
    W.add('window', 'picture', HOLE[0], HOLE[1], HOLE[2] - HOLE[0], HOLE[3] - HOLE[1], 1, 1, picture='vertex2_window', own=True)
    for w in json.load(open(os.path.join(FIRST, 'layout.json')))['widgets']:
        if w['type'] != 'gauge': continue
        if w['id'] in ('live_speed-dial', 'live_rev-dial'):      # nothing of the band beyond the blade's edge
            (nx, ny), (tx, ty), (fx, fy) = EDGE[2], EDGE[1], EDGE[3]
            w = dict(w, band=[170, 350, 0], clip=[nx - 500, ny - 352, round((fx - nx) / (fy - ny), 4), round((tx - nx) / (ty - ny), 4), tx - 500, ty - 352])
        W.append(dict(w, conn=0))
    W.add('cover_big', 'cover', CB[0], CB[1], CB[2] - CB[0], CB[3] - CB[1], 3, 1, mask='vertex2_cover', own=True, tile='blade')
    W.add('blade', 'picture', BB[0], BB[1], BB[2] - BB[0], BB[3] - BB[1], 3, 1, picture='vertex2_blade', own=True)
    W.add('pic_left', 'picture', LB[0], LB[1], LB[2] - LB[0], LB[3] - LB[1], 4, 1, picture='vertex2_left'); W.add('pic_right', 'picture', RB[0], RB[1], RB[2] - RB[0], RB[3] - RB[1], 4, 1, picture='vertex2_right')
    W.text('speed', '{{speed}}', 'i_b112n', 354, 310, 250, 86, 'text', 'right'); W.text('speed_u', '{{u:speedLc}}', 'i_m27', 618, 363, 80, 28, 'dim', 'left')
    C = 1368; N = dict(showWhen='media')
    W.add('cover', 'cover', C - 68, 184, 136, 136, 5, 1, radius=4, tile='track', color='dim')
    W.text('song_title', '{{mediaTitle}}', 'h_title', C - 125, 340, 250, 42, ellipsis=True, **N); W.text('song_artist', '{{mediaArtist}}', 'h_artist', C - 125, 385, 250, 32, ellipsis=True, **N)
    W.text('song_none', 'Nothing playing', 'h_label', C - 125, 346, 250, 28, 'dim', showWhen='!media')
    W.text('song_left', '{{mediaElapsed}}', 'h_label', C + 5, 424, 120, 27, align='right', **N)
    W.add('song_bar', 'meter', C - 125, 456, 250, 6, 5, 1, signal='mediaPct', min=0, max=100, segments=50, gap=0, colors=['needle'] * 3, showWhen='media')
    W.middle([(('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'), ('Boost', '{{boost}}', '{{u:boostLc}}'))], 274, 0, 170)
    W.strip(); layout('vertex2', 'Vertex', 'vertex', W)

# ---------------- Prism
def prism():                                 # Prism's id is prism2: it is the second version
    B = (90, 34, 762, 652)                                # the left picture; the right one mirrors it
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
        band = [TOP, BEND, FOOT] + INNER[::-1]; d.polygon(P(band), fill=(13, 18, 27))
        # fine slanted hatching, strongest at the foot
        hat = Image.new('L', im.size); hd = ImageDraw.Draw(hat)
        for i in range(0, 700, 7): hd.line(P([(300, 200 + i), (760, 20 + i)]), fill=255, width=6)
        bm = Image.new('L', im.size); ImageDraw.Draw(bm).polygon(P(band), fill=255)
        f = np.asarray(hat) / 255 * (np.asarray(bm) / 255); Y = np.arange(h * K)[:, None] / K + B[1]
        f = f * (np.clip((Y - 330) / 280, 0, 1) ** 1.6 * .30 + .05)
        a = np.asarray(im).astype(float); a += f[..., None] * (np.array([90, 140, 200.]) - a); im = Image.fromarray(a.round().astype('uint8')); d = ImageDraw.Draw(im)
        # see-through past the inner side: the map
        m.polygon(P(INNER + [(B[2] + 5, FOOT[1] + 60), (B[2] + 5, B[1] - 5), (INNER[0][0], B[1] - 5)]), fill=0)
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
    for mode in MODES:
        save('prism_left_prism' + mode, pic(False, mode)); save('prism_right_prism' + mode, pic(True, mode))
    CB = (1328, 84, 1920, 612)                            # Prism: the cover's box behind the numbers and the song
    im = Image.new('L', ((CB[2] - CB[0]) * K, (CB[3] - CB[1]) * K)); P = lambda pts: [((x - CB[0]) * K, (y - CB[1]) * K) for x, y in pts]
    ImageDraw.Draw(im).polygon(P([(1920 - TOP[0] + 5, TOP[1]), (1920 - BEND[0] + 5, BEND[1]), (1920 - FOOT[0] + 5, FOOT[1]), (CB[2], FOOT[1]), (CB[2], TOP[1])]), fill=255)
    shape = np.asarray(im.resize((CB[2] - CB[0], CB[3] - CB[1]), Image.BOX)) / 255; Y, X = np.mgrid[CB[1]:CB[3], CB[0]:CB[2]].astype(float)
    soft = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
    out = X - np.array([1920 - ex(y) for y in Y[:, 0]])[:, None]                      # px from the gauge
    shape = shape * soft((Y - CB[1]) / 10 + .2) * soft((CB[3] - Y) / 14)      # to the panel's right edge
    # holes for the numbers of the picture under it
    n = np.asarray(pic(True, '').convert('RGB')).astype(float); x0 = CB[0] - (1920 - B[2]); y0_ = CB[1] - B[1]; n = np.pad(n, ((0, 0), (0, 200), (0, 0)))[y0_:y0_ + shape.shape[0], x0:x0 + shape.shape[1]]
    ink = np.where(out > 9, np.clip((n.max(2) - 70) / 170, 0, 1), 0)
    bright = .30 + .24 * np.clip((out - 70) / 120, 0, 1); bright *= 1 - .55 * np.exp(-(((X - 1722) / 160) ** 4 + ((Y - 440) / 90) ** 4))      # darker under the song
    save('prism2_cover', Image.fromarray(np.dstack([bright * 255, (.25 + .75 * np.clip(1 - out / 380, 0, 1)) * 85, shape * 0, shape * (1 - ink) * 255]).round().astype('uint8'), 'RGBA').resize(((CB[2] - CB[0]) // 2, (CB[3] - CB[1]) // 2), Image.BOX))
    HOLE = [516, 92, 888, 512]
    W = Widgets(); W.back(HOLE, 'prism')
    W.add('fade_top', 'grad', HOLE[0], HOLE[1], HOLE[2], 60, 1, 1, colors=['bg', 'clear'], span=[HOLE[1], HOLE[1] + 60]); W.add('fade_low', 'grad', HOLE[0], 550, HOLE[2], 56, 1, 1, colors=['clear', 'bg'], span=[550, 600])
    for side in ('left', 'right'):
        R = side == 'right'; X = lambda x: 1920 - x if R else x
        W.add('pic_' + side, 'picture', 1920 - B[2] if R else B[0], B[1], B[2] - B[0], B[3] - B[1], 2, 1, picture='prism_' + side)
        x0, x1 = BEND[0] - 4, INNER[2][0] + 4
        W.add('live_' + side, 'level', X(x1) if R else x0, y0, x1 - x0, y1 - y0 - 3, 3, signal='rpm' if R else 'speed', min=0, max=6000 if R else 260,
              **({} if R else dict(scale=[[v, round(frac(y), 5)] for v, y in KMH])), **{'from': y1, 'to': y0},
              mark=5, glow=[60, .4], markColor='fg', fillColor='trail', bend=[X(TOP[0]), X(BEND[0]), X(round(ex(y1 - 3), 1)), BEND[1]], reach=[46, REACH, -1 if R else 1])
    W.text('unit_l', '{{u:speedLc}}', 'i_m24', 590, 46, 90, 27, align='left'); W.text('unit_r', 'rpm x1000', 'i_m24', 1200, 46, 130, 27, align='right')
    # the gear at the top, the speed at the foot
    C = 176; W.text('gear', '{{gear}}', 'x_num2', C - 100, 146, 200, 48); W.text('mode', '{{modeShort}}', 'i_m24', C - 100, 206, 200, 27, 'accent')
    W.text('speed', '{{speed}}', 'x_num', C - 125, 494, 250, 62); W.text('speed_u', '{{u:speedLc}}', 'i_m24', C - 50, 568, 100, 27, 'dim')
    # the song on its cover, on the right
    C, N = 1722, dict(showWhen='media')
    W.add('cover_big', 'cover', CB[0], CB[1], CB[2] - CB[0], CB[3] - CB[1], 3, 1, mask='prism2_cover', own=True, tile='trail')
    W.add('cover', 'cover', C - 75, 205, 150, 150, 5, 1, radius=4, tile='track', color='dim')
    W.text('song_title', '{{mediaTitle}}', 'h_title', C - 125, 371, 250, 42, ellipsis=True, **N); W.text('song_artist', '{{mediaArtist}}', 'h_artist', C - 125, 416, 250, 32, ellipsis=True, **N)
    W.text('song_none', 'Nothing playing', 'h_label', C - 125, 379, 250, 28, 'dim', showWhen='!media')
    W.text('song_left', '{{mediaElapsed}}', 'h_label', C - 45, 458, 120, 27, align='right', **N)
    W.add('song_bar', 'meter', C - 75, 491, 150, 6, 5, 1, signal='mediaPct', min=0, max=100, segments=50, gap=0, colors=['accent'] * 3, showWhen='media')
    W.middle([(('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'), ('Boost', '{{boost}}', '{{u:boostLc}}'))], 290, 0)
    W.strip(mode=False, engine=True); layout('prism2', 'Prism', 'prism', W)

if __name__ == '__main__':                               # all, or the ones named
    for n, f in dict(vertex2=vertex2, prism2=prism).items():
        if n in (sys.argv[1:] or [n]): f()
