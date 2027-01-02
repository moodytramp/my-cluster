#!/usr/bin/env python3
"""Makes the eight dial themes from their idv7lol sources: layouts, pictures, colours and font list.
   python3 tools/gen_dials.py <idv7lol folder> <folder of the pictures tools/dials/static.ts drew>
   Needs Pillow. Then: python3 tools/bake_fonts.py my_cluster"""
import base64, io, json, os, re, struct, sys, zlib
from PIL import Image, ImageChops
from dial_png import png
SRC, PICS = sys.argv[1], sys.argv[2]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
HUD = os.path.join(ROOT, 'apps', 'my_cluster', 'hud')
ONLY = {t: os.path.join(ROOT, 'tools', 'dials', t) for t in ('vertex', 'boxer')}      # no themes of their own any more: today's Vertex (tools/gen_map_themes.py) and Boxer (tools/gen_boxer.py) are made from them
USED = ('dials0', 'dials1')                               # of Boxer's pictures, the ones its theme still shows
MODES = (('night', ''), ('sport', '_sport'), ('eco', '_eco'))
SIG = {'vehicle.speed': 'speed', 'engine.rpm': 'rpm', 'fuel.level': 'fuel', 'engine.coolant.temp': 'coolant', 'engine.oil.temp': 'oil', 'engine.boost': 'boost', 'engine.power': 'powerPct'}
TOK = {'vehicle.speed': '{{speed}}', 'vehicle.range': '{{range}}', 'environment.outside.temp': '{{ambientN}}', 'engine.oil.temp': '{{oil}}', 'engine.coolant.temp': '{{coolant}}',
       'fuel.level': '{{fuelPct}}', 'drive.mode': '{{modeShort}}', 'engine.boost': '{{boost}}', 'engine.power': '{{power}}', 'engine.rpm': '{{rpm}}'}
fonts, themes = {}, {}
# a speed scale with room for the city: steps of 10 up to 40 (a notch every 5), then of 20 (a notch every 10), each step the
# same angle, so the needle moves twice as far per km/h below 40. The dials that have it are tools/dials/<theme>-speed.png,
# which static.ts puts in the source's place
CITY = [[0, 0], [40, 4 / 15], [260, 1]]

# id: name, background ("grad" a palette role that runs to black at 660; with low, two roles over 0..720 and black from there on; or "column": the picture's left edge stretched), crops
# {name: box} of the dials, r0: where a needle leaves its hub, over: small crops drawn over the needles
SPEC = {
    # 1.3 x its source, over the metal and above where it fades to black
    'mirror': dict(id='mirror', name='Mirror', bg='column', scale={'needle-speed': CITY}, r0={'needle-speed': 28, 'needle-rev': 28, 'needle-fuel': 11, 'needle-coolant': 11},
                   grow=[(1.3, (960, 344), (960, 318.2), lambda c: True, dict(speed=(360, 20, 960, 620), rev=(960, 20, 1560, 620), left=(96, 200, 328, 620), right=(1592, 200, 1824, 620)))], crops={}),
    # bigger than its source: the two dials 1.2 x, moved apart from the hood line, the middle 1.15 x
    'grand-tourer': dict(id='grandtourer', name='Grand Tourer', bg=('background', 'background-2'), r0={'needle-speed': 106, 'needle-rev': 106, 'needle-fuel': 13, 'needle-oil': 13},
                         grow=[(1.2, (384, 372), (403.8, 353.4), lambda c: c['x'] + c['width'] / 2 < 640, dict(speed=(108, 56, 700, 650))),
                               (1.2, (1536, 372), (1516.2, 353.4), lambda c: c['x'] + c['width'] / 2 > 1280, dict(rev=(1220, 56, 1812, 650))),
                               (1.15, (960, 372), (960, 353.8), lambda c: True, dict(small=(704, 374, 1216, 598), line=(848, 236, 1072, 244)))], crops={}),
    'meridian': dict(id='meridian', name='Meridian', bg=('surface', 'surface'), low=576, crops={}, map=(0, 0, 1920, 648, 0)),
    'vertex': dict(id='vertex', name='Vertex', bg=('background', 'background'), top=46, clip=640, over_dials=dict(left=(66, 40, 770, 644), right=(1124, 40, 1854, 644)), crops={}, r0={k: 60 for k in ('speed-dial', 'rev-dial', 'fuel-dial', 'oil-dial')}),
    'tifosi': dict(id='tifosi', name='Tifosi', bg=('background', 'background-2'), r0={'needle-revs': 44},
                   # the rev dial 1.2 x its source, in two halves; the rest moves up with its centre
                   grow=[(1.2, (960, 390), (960, 344), lambda c: 700 < c['x'] + c['width'] / 2 < 1200, dict(revs0=(652, 36, 960, 652), revs1=(960, 36, 1268, 652))),
                         (1, (384, 390), (384, 344), lambda c: True, dict(left=(182, 142, 586, 546), right=(1334, 142, 1738, 546)))], crops={}),
    'boxer': dict(id='boxer', name='Boxer', bg=('background', 'background-2'), scale={'needle-speed': CITY}, r0={'needle-fuel': 22, 'needle-speed': 25, 'needle-oil': 25, 'needle-rev': 42},
                  # 1.2 x its source, in four pictures (one this wide could come out ragged on the car); the gear and the
                  # mode sit up from the ring under them
                  put={'gear': dict(y=295, size=120), 'drive-mode': dict(y=426)},
                  grow=[(1.2, (960, 386), (960, 336.2), lambda c: True, {'dials%d' % i: (48 + 456 * i, 24, 504 + 456 * i, 648) for i in range(4)})], crops={}),
    'aura': dict(id='aura', name='Aura', bg=('wash', 'background'), crops=dict(left=(172, 146, 596, 530), right=(1324, 146, 1748, 530)), map=(630, 156, 660, 404, 44)),
    'dual-glass': dict(id='dualglass', name='Dual Glass', bg=('background', 'background-2'), low=580, r0={'speed-dial': 120, 'rev-dial': 134},
                       put={'gear': dict(y=286), 'drive-mode': dict(y=418)},       # level with the speed and its unit, clear of the ring
                       crops=dict(left=(12, 148, 594, 568), right=(1326, 148, 1908, 568)), map=(620, 153, 680, 410, 32)),
}

def rgba(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) for i in range(0, len(h), 2)] + ([255] if len(h) == 6 else [])

def role(c, d='text'):
    if isinstance(c, dict): c = c['stops'][0]['color']
    if not c: return d
    return c[1:] if c[0] == '$' else rgba(c)

def font(style, text):
    kind = 'b' if style.get('weight') == 'bold' else 'm'
    num = re.sub(r'{{(speed|gearnum)}}', '', text) == ''
    name = 'i_%s%d%s' % (kind, style['size'], 'n' if num else '')
    chars = '0123456789-PRNDSM' if num else '0123456789-+.:/% ' + 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz°'
    fonts[name] = ('Barlow-Bold.woff' if kind == 'b' else 'Barlow-Medium.ttf', style['size'], chars, '' if num else '°')
    return name

def metrics(name):
    """(cell height, baseline) as tools/bake_fonts.py will bake it."""
    from PIL import ImageFont
    file, size, chars, tuck = fonts[name]
    f = ImageFont.truetype(os.path.join(ROOT, 'tools', 'fonts-src', file), size)
    b = [f.getbbox(c, anchor='ls') for c in chars if c not in ' °']
    return max(x[3] for x in b) - min(x[1] for x in b) + 4, 2 - min(x[1] for x in b)

def save(path, v):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f: json.dump(v, f, separators=(',', ':'), ensure_ascii=False)

def build(src, S):
    T = json.load(open(os.path.join(SRC, 'themes', src, 'theme.json')))
    for c in T['components']:
        for k, v in S.get('put', {}).get(c['id'], {}).items():
            if k == 'size': c['props']['style']['size'] = v
            else: c[k] = v
    r0 = dict(S.get('r0', {}))
    for c in T['components']:       # "grow": (scale, the point of the source, where it goes, which parts, {picture: box on the panel})
        if c['id'] in ('bg', 'panel', 'shade', 'floor'): continue
        for k, (fx, fy), (tx, ty), mine, _ in S.get('grow', []):
            if not mine(c): continue
            c['x'] = tx + (c['x'] - fx) * k; c['y'] = ty + (c['y'] - fy) * k; c['width'] *= k; c['height'] *= k
            nd, st = c['props'].get('needle'), c['props'].get('style')
            if nd and 'width' in nd: nd['width'] *= k
            if st:
                st['size'] = round(st['size'] * k)
                if st.get('letterSpacing'): st['letterSpacing'] = round(st['letterSpacing'] * k, 1)
            if c['id'] in r0: r0[c['id']] = round(r0[c['id']] * k, 1)
            break
    comps = {c['id']: c for c in T['components']}
    tid = S['id']; W = []
    def add(id, type, x, y, w, h, z=0, **k): W.append(dict(id=id, type=type, z=z, x=round(x), y=round(y), w=round(w), h=round(h), **k)); return W[-1]
    def text(id, t, style, x, y, w, h, **k):
        f = font(style, t); ch, base = metrics(f)
        top = round(y + h / 2 + 0.4 * style['size']) - base
        add(id, 'text', x, top, w, ch, 5, text=t, font=f, color=k.pop('color', None) or role(style.get('color')), align=style.get('align', 'left'), **({'spacing': style['letterSpacing']} if style.get('letterSpacing') else {}), **k)
    # colours
    for pal, suf in MODES:
        P = {k: rgba(v) for k, v in T['palettes'][pal]['colors'].items()}
        a, a2 = P['accent'][:3], P.get('accent-2', P['accent'])[:3]
        P.update(name=S['name'] + {'': '', '_sport': ' (Sport)', '_eco': ' (Eco Pro)'}[suf], fg=P['text'], dim=P['text-muted'], arc=P['accent'], glow=0, stripe=False,
                 bar=dict(low=a2, mid=a, high=[255, 69, 58], midAt='shift'), rev={'from': a2, 'to': a}, bg=[0, 0, 0, 255], panel=P.get('surface', [0, 0, 0, 255]), line=P['accent'],
                 head=[226, 228, 232, 255], ink=[12, 12, 14, 255], well=[0, 0, 0, 255])
        if not suf: P['modes'] = True
        P['danger'] = P.get('danger', [255, 59, 48, 255])
        P['clear'] = [0, 0, 0, 0]
        themes[tid + suf] = P
    img = lambda pal, n='static': Image.open(os.path.join(PICS, '%s-%s-%s.png' % (src, pal, n))).convert('RGB')
    def grown(pal, box, k, f, t):
        """The source drawn k times its size, box of the panel, over the theme's own background there."""
        P = T['palettes'][pal]['colors']; plain = img(pal) if S['bg'] == 'column' else None
        c0, c1 = (None, None) if plain else (rgba(P[S['bg'][0]])[:3], [0, 0, 0])
        dx, dy = round(f[0] * k - t[0]), round(f[1] * k - t[1]); at = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
        n = '@%d' % round(1920 * k); b, w = img(pal, 'b' + n).crop(at).tobytes(), img(pal, 'w' + n).crop(at).tobytes()
        wd = box[2] - box[0]; out = bytearray(len(b)); i = 0
        for y in range(box[1], box[3]):
            q = (y + 0.5) / 660; bg = plain.getpixel((2, y)) if plain else [c0[j] + (c1[j] - c0[j]) * q for j in range(3)]
            for x in range(wd):       # over black it is colour x alpha, and white shows through where it is see-through
                for j in range(3): out[i + j] = max(0, min(255, round(b[i + j] + bg[j] * (w[i + j] - b[i + j]) / 255)))
                i += 3
        return Image.frombytes('RGB', (wd, box[3] - box[1]), bytes(out))
    def pictures(name, box, alpha=False, own=False, grow=None):
        made = []
        for pal, suf in MODES:
            if grow: im = grown(pal, box, *grow)
            elif alpha:          # drawn over black and over white: what differs is see-through
                b, w = img(pal, 'b').crop(box), img(pal, 'w').crop(box)
                al = ImageChops.invert(ImageChops.subtract(w, b).convert('L'))
                px = [(min(255, round(r * 255 / v)), min(255, round(g * 255 / v)), min(255, round(bl * 255 / v)), v) if v else (0, 0, 0, 0) for (r, g, bl), v in zip(b.get_flattened_data(), al.get_flattened_data())]
                im = Image.new('RGBA', b.size); im.putdata(px)
            else: im = img(pal).crop(box)
            made.append((suf, im))
        same = all(m[1].tobytes() == made[0][1].tobytes() for m in made)
        for suf, im in made[:1] if same else made:
            if tid == 'boxer' and name not in USED: continue
            save(os.path.join(ONLY['vertex'] if tid == 'vertex' else os.path.join(HUD, 'pictures'), '%s_%s%s.json' % (tid, name, '' if same else '_' + tid + suf)), png(im))
    # the background, open where BMW draws its gear letter (x 1380..1460 of the strip): it ends black there, and so does the
    # whole strip, or the letter's black box shows as a cut-out
    mp = S.get('map')
    hole = dict(hole=list(mp[:4]), holeWhen='mapUp', holeInset=0, holeRadius=mp[4], **(dict(mapLayout='my_cluster/meridian') if src == 'meridian' else {})) if mp else {}
    strips = (('l', 0, 1380), ('r', 1460, 460))
    if S['bg'] == 'column':
        pictures('back', (2, 0, 4, 660))
        add('back', 'picture', 0, 0, 1920, 660, picture=tid + '_back', own=True)
    else: add('back', 'grad', 0, 0, 1920, 660, colors=[S['bg'][0], S['bg'][1] if S.get('low') else 'well'], span=[0, 720 if S.get('low') else 660], **hole)
    for s, x, w in strips:
        add('strip_' + s, 'grad', x, 660, w, 60, colors=['well'] * 2, span=[0, 720], stripRow=s)
    if S.get('low'): add('shade_low', 'grad', 0, S['low'], 1920, 660 - S['low'], 1, colors=['clear', 'well'], span=[S['low'], 652], conn=1)
    if src == 'meridian':
        add('shade_top', 'grad', 0, 0, 1920, 150, 1, colors=['shade', 'clear'], conn=1)
        add('redline', 'fill', 441, 488, 28, 5, 1, color='danger', conn=1)
    for n, b in S['crops'].items():
        pictures(n, b); add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 1, picture=tid + '_' + n)
    for k, f, t, _, boxes in S.get('grow', []):
        for n, b in boxes.items():
            pictures(n, b, grow=(k, f, t)); add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 1, picture=tid + '_' + n)
    for n, b in S.get('over_dials', {}).items():
        pictures(n, b, alpha=True); add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 3, picture=tid + '_' + n)
    # the needles and lit bands
    for c in T['components']:
        if c['type'] != 'gauge.arc' or c['id'].startswith('shadow'): continue
        p = c['props']; nd = p.get('needle', {}); fl = p.get('fill', {})
        if not (nd.get('show') or fl.get('show')): continue
        R = c['width'] / 2; cx, cy = c['x'] + R, c['y'] + R; b = c['binding']
        g = dict(signal=SIG[b['signal']], min=b['min'], max=b['max'], center=[cx, cy], start=p['startAngle'], sweep=p['sweepAngle'])
        if g['signal'] == 'fuel': g.update(min=0, max=1)
        if c['id'] in S.get('scale', {}): g['scale'] = S['scale'][c['id']]
        rd = p.get('redline', {})
        out = R - (rd['width'] + 4 if rd.get('show') and rd.get('placement') == 'outer' and p.get('track', {}).get('show') else 0)
        if fl.get('show'):
            g['band'] = [out - fl['width'], out, 1 if fl.get('cap') == 'round' else 0]
            col = fl['color']
            g['colors'] = [role(s['color']) for s in col['stops']] if isinstance(col, dict) else [role(col)] * 2
            if fl.get('zones'): g['red'] = fl['zones'][0]['from']; g['redColor'] = role(fl['zones'][0]['color'])
            if fl.get('mode') == 'segments': g['segs'] = [fl['segments'], fl['segmentGap']]
        rn = 0
        if nd.get('show'):
            L = nd['length'] * R; in0 = r0.get(c['id'], 0); hw = nd['width'] / 2; rn = L
            tip = hw if nd['shape'] == 'bar' else 0.5
            g['needle'] = [in0, round(L, 1), round(hw + (tip - hw) * in0 / L, 2), round(tip, 2)]; g['needleColor'] = role(nd['color'])
            sh = comps.get(c['id'].replace('needle', 'shadow'))
            if sh and sh is not c:
                col = sh['props']['needle']['color']
                al = rgba(T['palettes']['night']['colors'][col[1:]] if col[0] == '$' else col)[3] / 255
                g['shadow'] = [sh['x'] - c['x'], sh['y'] - c['y'], round(al, 3), (sh['props']['needle']['width'] - nd['width']) / 2]
        r = max(rn, g.get('band', [0, 0])[1]) + 8; x0, y0 = max(0, int(cx - r)), max(S.get('top', 0), int(cy - r))
        add('live_' + c['id'], 'gauge', x0, y0, min(1920, int(cx + r)) - x0, min(S.get('clip', 660), int(cy + r)) - y0, 2, **g)
    for n, b in S.get('over', {}).items():
        pictures(n, b); add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 3, picture=tid + '_' + n)
    for c in T['components']:
        if c['type'] != 'gauge.bar': continue
        p, b = c['props'], c['binding']; seg = p['fill'].get('mode') == 'segments'; col = p['fill']['color']; sg = SIG[b['signal']]
        lo, hi = (0, 1) if sg == 'fuel' else (0, 100) if sg == 'powerPct' else (b['min'], b['max'])
        rs = [role(s['color']) for s in col['stops']] if isinstance(col, dict) else [role(col)] * 2
        at = [0.5, 1]
        if sg == 'rpm': at = [5 / 6, 5 / 6]; rs = [rs[0], rs[0]]
        if sg == 'oil': at = [0.5, 0.85]
        add('bar_' + c['id'], 'meter', c['x'], c['y'], c['width'], c['height'], 2, signal=sg, min=lo, max=hi, segments=25 if seg else round(c['width'] / 2), gap=4 if seg else 0, colors=rs + ['danger'], at=at)
    # readings and labels
    boxes = list(S['crops'].values()) + list(S.get('over_dials', {}).values()) + [b for g in S.get('grow', []) for b in g[4].values()]
    def baked(c):       # in the pictures already, also where it runs over the seam between two of them
        x = c['x']
        for b in sorted(b for b in boxes if b[1] <= c['y'] and c['y'] + c['height'] <= b[3]):
            if b[0] <= x < b[2]: x = b[2]
        return x >= c['x'] + c['width']
    for c in T['components']:
        if c['id'].startswith('cruise') or c['id'] in S.get('drop', []) or c['id'] == 'shift' or c['type'] not in ('text', 'clock', 'indicator.gear'): continue
        st = dict(c['props']['style']); x, y, w, h = (c[k] for k in ('x', 'y', 'width', 'height')); sig = (c.get('binding') or {}).get('signal')
        if c['type'] == 'clock': t = '{{time}}'
        elif c['type'] == 'indicator.gear': t = '{{gearnum}}'
        elif not sig:
            if baked(c): continue
            t = c['props']['text']
        elif sig == 'vehicle.odometer': t = 'Range {{range}} {{u:distLc}}'
        elif sig == 'fuel.consumption.average': t = 'Average {{avgSpeed}} {{u:speedLc}}'
        elif src == 'vertex' and c['id'] == 'range': t = 'Coolant {{coolant}} {{u:temp}}'
        else:
            t = c['props']['text'].replace('{value}', TOK[sig]).replace(' °C', ' {{u:temp}}').replace(' km', ' {{u:distLc}}').replace(' hp', ' {{u:powerLc}}').replace(' bar', ' {{u:boostLc}}')
        if t == 'km/h': t = '{{u:speedLc}}'
        if sig == 'vehicle.consumption': continue
        text(c['id'], t, st, x, y, w, h)
    if src == 'ribbon': text('gear', '{{gearnum}}', dict(size=36, weight='medium', color='$text', align='center'), 885, 454, 150, 46)
    if src == 'ribbon': text('drive-mode', '{{modeShort}}', dict(size=32, weight='medium', color='$text', align='center'), 1452, 582, 168, 40)      # the fourth window
    med = lambda s, c='$text', al='center': dict(size=s, weight='medium', color=c, align=al)
    if src == 'dual-glass':
        for i, (n, lab, val, x, y) in enumerate((('range', 'Range', '{{range}} {{u:distLc}}', 16, 209), ('avg', 'Average', '{{avgSpeed}} {{u:speedLc}}', 16, 312), ('torque', 'Torque', '{{torque}} {{u:torque}}', 16, 415),
                                                  ('boost', 'Boost', '{{boost}} {{u:boostLc}}', 1768, 209), ('oil', 'Oil', '{{oil}} {{u:temp}}', 1768, 312), ('coolant', 'Coolant', '{{coolant}} {{u:temp}}', 1768, 415))):
            text('lab_' + n, lab, med(16, '$text-muted', 'left'), x + 14, y + 12, 108, 20)
            text('val_' + n, val, med(24, '$text', 'left'), x + 14, y + 38, 120, 30)
    if mp:       # what the middle shows while no map does
        if src != 'meridian': W.insert(3, dict(id='card', type='box', z=1, x=mp[0], y=mp[1], w=mp[2], h=mp[3], fill='surface', line='track', border=2 if src == 'dual-glass' else 0, radius=mp[4], head=0, toggle='!mapUp'))
        mid = (('Power', '{{power}}', '{{u:powerLc}}'),) if src == 'dual-glass' else (('Oil', '{{oil}}', '{{u:temp}}'), ('Coolant', '{{coolant}}', '{{u:temp}}'), ('Boost', '{{boost}}', '{{u:boostLc}}'))
        for i, (lab, v, u) in enumerate(mid):
            x = 960 + (i - (len(mid) - 1) / 2) * 200 - 90; big = 96 if len(mid) == 1 else 44; y = 358
            text('mid_l%d' % i, lab, med(22, '$text-muted'), x, y - big / 2 - 40, 180, 28, toggle='!mapUp')
            text('mid_v%d' % i, v, med(big), x, y - big / 2, 180, big, toggle='!mapUp')
            text('mid_u%d' % i, u, med(22, '$text-muted'), x, y + big / 2 + 10, 180, 28, toggle='!mapUp')
    # three connections: the shapes, the pictures, the texts
    for w in W:
        if w['type'] == 'picture' and not w.get('own'): w['conn'] = 1
        elif w['type'] == 'text': w['conn'] = 2
    json.dump(dict(schemaVersion=2, name=S['name'], theme=tid, packWaste=2.2, _about='Made by tools/gen_dials.py (edit that and run it again).', widgets=W),
              open(os.path.join(ONLY[tid], 'layout.json') if tid in ONLY else os.path.join(HUD, 'layouts', tid + '.json'), 'w'), indent=1, ensure_ascii=False)

for s in SPEC: build(s, SPEC[s])
with open(os.path.join(ROOT, 'shared', 'dial_themes.js'), 'w') as f:
    f.write("'use strict';\n/** The colours of the dial themes, made by tools/gen_dials.py: \"<theme>\", and \"<theme>_sport\" / \"<theme>_eco\" in those drive modes. */\nmodule.exports = {\n")
    for k, v in themes.items(): f.write("    %s: %s,\n" % (k, json.dumps(v)))
    f.write('};\n')
json.dump([[n, a, b, c, 0, None, None, t, False] for n, (a, b, c, t) in sorted(fonts.items())], open(os.path.join(ROOT, 'tools', 'dials', 'fonts.json'), 'w'), ensure_ascii=False, indent=0)
print(len(fonts), 'fonts')
