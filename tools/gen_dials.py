#!/usr/bin/env python3
"""Makes the ten dial themes from their idv7lol sources: layouts, pictures, colours and font list.
   python3 tools/gen_dials.py <idv7lol folder> <folder of the pictures tools/dials/static.ts drew>
   Needs Pillow. Then: python3 tools/bake_fonts.py my_cluster"""
import base64, io, json, os, re, struct, sys, zlib
from PIL import Image, ImageChops
SRC, PICS = sys.argv[1], sys.argv[2]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
HUD = os.path.join(ROOT, 'apps', 'my_cluster', 'hud')
MODES = (('night', ''), ('sport', '_sport'), ('eco', '_eco'))
SIG = {'vehicle.speed': 'speed', 'engine.rpm': 'rpm', 'fuel.level': 'fuel', 'engine.coolant.temp': 'coolant', 'engine.oil.temp': 'oil', 'engine.boost': 'boost', 'engine.power': 'powerPct'}
TOK = {'vehicle.speed': '{{speed}}', 'vehicle.range': '{{range}}', 'environment.outside.temp': '{{ambientN}}', 'engine.oil.temp': '{{oil}}', 'engine.coolant.temp': '{{coolant}}',
       'fuel.level': '{{fuelPct}}', 'drive.mode': '{{modeShort}}', 'engine.boost': '{{boost}}', 'engine.power': '{{power}}', 'engine.rpm': '{{rpm}}'}
fonts, themes = {}, {}

# id: name, background ("grad" two palette roles over 0..720, or "column": the picture's left edge stretched), crops
# {name: box} of the dials, r0: where a needle leaves its hub, over: small crops drawn over the needles
SPEC = {
    'ribbon': dict(id='strip', name='Ribbon 70s', bg='column', floor='edge', r0={'needle-speed': 90, 'needle-fuel': 30, 'needle-coolant': 30}, clip=500,
                   crops=dict(left=(44, 233, 390, 500), mid=(404, 140, 1490, 484), right=(1530, 233, 1884, 500), w1=(284, 554, 484, 644), w2=(668, 554, 868, 644), w3=(1052, 554, 1252, 644), w4=(1436, 554, 1636, 644)),
                   over=dict(odo=(883, 452, 1037, 502)), drop=['odometer']),
    'mirror': dict(id='mirror', name='Mirror', bg='column', floor='edge', r0={'needle-speed': 28, 'needle-rev': 28, 'needle-fuel': 11, 'needle-coolant': 11},
                   crops=dict(dials=(504, 112, 1416, 576), left=(296, 256, 472, 578), right=(1448, 256, 1624, 578))),
    'grand-tourer': dict(id='grandtourer', name='Grand Tourer', bg=('background', 'background-2'), r0={'needle-speed': 106, 'needle-rev': 106, 'needle-fuel': 13, 'needle-oil': 13},
                         crops=dict(speed=(138, 126, 630, 618), rev=(1290, 126, 1782, 618), small=(740, 390, 1180, 582), line=(866, 270, 1054, 276))),
    'meridian': dict(id='meridian', name='Meridian', bg=('surface', 'surface'), floor='background', crops={}, map=(0, 0, 1920, 646, 0)),
    'vertex': dict(id='vertex', name='Vertex', bg=('background', 'background'), top=46, clip=640, over_dials=dict(left=(66, 40, 770, 644), right=(1124, 40, 1854, 644)), crops={}, r0={k: 60 for k in ('speed-dial', 'rev-dial', 'fuel-dial', 'oil-dial')}),
    'tifosi': dict(id='tifosi', name='Tifosi', bg=('background', 'background-2'), r0={'needle-revs': 44},
                   crops=dict(left=(182, 188, 586, 592), revs=(700, 130, 1220, 650), right=(1334, 188, 1738, 592))),
    'boxer': dict(id='boxer', name='Boxer', bg=('background', 'background-2'), r0={'needle-fuel': 22, 'needle-speed': 25, 'needle-oil': 25, 'needle-rev': 42},
                  crops=dict(dials=(206, 128, 1714, 644))),
    'overtake': dict(id='overtake', name='Overtake', bg=('background', 'background-2'), r0={'rev-dial': 109}, crops=dict(dial=(546, 138, 1374, 646))),
    'aura': dict(id='aura', name='Aura', bg=('wash', 'background'), crops=dict(left=(172, 146, 596, 530), right=(1324, 146, 1748, 530)), map=(630, 156, 660, 404, 44)),
    'dual-glass': dict(id='dualglass', name='Dual Glass', bg=('background', 'background-2'), r0={'speed-dial': 120, 'rev-dial': 134},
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

def png(im):
    """The packed rows of a PNG of im (RGB or RGBA), as shared/pictures.js unpacks them."""
    best = None
    rows = im.tobytes(); ch = len(im.getbands()); n = im.width * ch; was = bytes(n); out = bytearray()
    for y in range(im.height):
        r = rows[y * n:(y + 1) * n]
        left = bytes(ch) + r[:-ch]; ul = bytes(ch) + was[:-ch]
        sub = bytes((a - b) & 255 for a, b in zip(r, left)); up = bytes((a - b) & 255 for a, b in zip(r, was))
        pae = bytearray()
        for x, a, b, c in zip(r, left, was, ul):
            p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            pae.append((x - (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255)
        cost = lambda d: sum(v if v < 128 else 256 - v for v in d)
        f, d = min(((1, sub), (2, up), (4, bytes(pae))), key=lambda t: cost(t[1]))
        out.append(f); out += d; was = r
    return dict(w=im.width, h=im.height, ch=ch, z=base64.b64encode(zlib.compress(bytes(out), 9)).decode())

def save(path, v):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f: json.dump(v, f, separators=(',', ':'), ensure_ascii=False)

def build(src, S):
    T = json.load(open(os.path.join(SRC, 'themes', src, 'theme.json')))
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
        themes[tid + suf] = P
    img = lambda pal, n='static': Image.open(os.path.join(PICS, '%s-%s-%s.png' % (src, pal, n))).convert('RGB')
    def pictures(name, box, alpha=False, own=False):
        made = []
        for pal, suf in MODES:
            if alpha:          # drawn over black and over white: what differs is see-through
                b, w = img(pal, 'b').crop(box), img(pal, 'w').crop(box)
                al = ImageChops.invert(ImageChops.subtract(w, b).convert('L'))
                px = [(min(255, round(r * 255 / v)), min(255, round(g * 255 / v)), min(255, round(bl * 255 / v)), v) if v else (0, 0, 0, 0) for (r, g, bl), v in zip(b.get_flattened_data(), al.get_flattened_data())]
                im = Image.new('RGBA', b.size); im.putdata(px)
            else: im = img(pal).crop(box)
            made.append((suf, im))
        same = all(m[1].tobytes() == made[0][1].tobytes() for m in made)
        for suf, im in made[:1] if same else made:
            save(os.path.join(HUD, 'pictures', '%s_%s%s.json' % (tid, name, '' if same else '_' + tid + suf)), png(im))
    # the background, open where BMW draws its gear letter (x 1380..1460 of the strip)
    mp = S.get('map')
    hole = dict(hole=list(mp[:4]), holeWhen='mapUp', holeInset=0, holeRadius=mp[4]) if mp else {}
    strips = (('l', 0, 1380), ('r', 1460, 460))
    if S['bg'] == 'column':
        pictures('back', (2, 0, 4, 660))
        add('back', 'picture', 0, 0, 1920, 660, picture=tid + '_back', own=True)
    else: add('back', 'grad', 0, 0, 1920, 660, colors=list(S['bg']), span=[0, 720], **hole)
    for s, x, w in strips:
        cs = [S['floor']] * 2 if S.get('floor') else list(S['bg'])
        add('strip_' + s, 'grad', x, 660, w, 60, colors=cs, span=[0, 720], stripRow=s)
    if src == 'meridian':
        add('shade_top', 'grad', 0, 0, 1920, 150, 1, colors=['shade', 'clear'], conn=1); add('shade_low', 'grad', 0, 576, 1920, 84, 1, colors=['clear', 'shade'], span=[576, 646], conn=1)
        add('redline', 'fill', 441, 488, 28, 5, 1, color='danger', conn=1)
    for n, b in S['crops'].items():
        pictures(n, b); add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 1, picture=tid + '_' + n)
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
            L = nd['length'] * R; r0 = S.get('r0', {}).get(c['id'], 0); hw = nd['width'] / 2; rn = L
            tip = hw if nd['shape'] == 'bar' else 0.5
            g['needle'] = [r0, round(L, 1), round(hw + (tip - hw) * r0 / L, 2), tip]; g['needleColor'] = role(nd['color'])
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
    boxes = list(S['crops'].values()) + list(S.get('over_dials', {}).values())
    baked = lambda c: any(b[0] <= c['x'] and b[1] <= c['y'] and c['x'] + c['width'] <= b[2] and c['y'] + c['height'] <= b[3] for b in boxes)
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
    if src == 'overtake': text('shift', '{{shiftPrompt}}', comps['shift']['props']['style'], 860, 538, 200, 50, color='danger')
    if src == 'ribbon': text('gear', '{{gearnum}}', dict(size=36, weight='medium', color='$text', align='center'), 885, 454, 150, 46)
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
              open(os.path.join(HUD, 'layouts', tid + '.json'), 'w'), indent=1, ensure_ascii=False)

for s in SPEC: build(s, SPEC[s])
with open(os.path.join(ROOT, 'shared', 'dial_themes.js'), 'w') as f:
    f.write("'use strict';\n/** The colours of the dial themes, made by tools/gen_dials.py: \"<theme>\", and \"<theme>_sport\" / \"<theme>_eco\" in those drive modes. */\nmodule.exports = {\n")
    for k, v in themes.items(): f.write("    %s: %s,\n" % (k, json.dumps(v)))
    f.write('};\n')
json.dump([[n, a, b, c, 0, None, None, t, False] for n, (a, b, c, t) in sorted(fonts.items())], open(os.path.join(ROOT, 'tools', 'dials', 'fonts.json'), 'w'), ensure_ascii=False, indent=0)
print(len(fonts), 'fonts')
