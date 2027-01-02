#!/usr/bin/env python3
"""Boxer (its second version: id boxer2), from the first one that gen_dials.py wrote: the map in the left dial, the gear in the oil's, the song in the right one; fuel and oil as numbers in the
bottom row. Without a map the left dial is the fuel gauge.
   python3 tools/gen_boxer.py <folder of the pictures tools/dials/static.ts drew>      Then tools/bake_fonts.py my_cluster, tools/shrink_pictures.js 0"""
import json, os, sys
import numpy as np
from PIL import Image
from gen_map_themes import save
PICS = sys.argv[1]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); HUD = os.path.join(ROOT, 'apps', 'my_cluster', 'hud')
CY, MAP, SONG, SPEED, GEAR = 336.2, 268.8, 1651.2, 566.4, 1353.6      # the dials' centres
GLASS, NEXT = 190, 232.5                                  # an outer dial's glass; the rim of the dial that stands before it
HOLE, COVER = (76, 144, 316, 384), (1490, 146, 380, 380)  # x, y, w, h
SHADE = 372                                               # the cover is dim from here down, under the song's name
modes = (('night', ''), ('sport', '_sport'), ('eco', '_eco'))
colours = open(os.path.join(ROOT, 'shared', 'dial_themes.js')).read()
def bg(suf): return json.loads(next(l for l in colours.split('\n') if l.startswith('    boxer%s: ' % suf)).split(': ', 1)[1].rstrip(','))['background'][:3]
def glass(x, y, c, n): return np.clip(GLASS + .5 - np.hypot(x - c, y - CY), 0, 1) * np.clip(np.hypot(x - n, y - CY) - NEXT + .5, 0, 1)
def tile(pal, suf, box):
    """A piece of the panel over the theme's background (gen_dials.py's grown), see-through in the two windows."""
    at = (box[0] + 192, box[1] + 127, box[2] + 192, box[3] + 127)
    b, w = (np.asarray(Image.open(os.path.join(PICS, 'boxer-%s-own-%s@2304.png' % (pal, n))).convert('RGB').crop(at)).astype(float) for n in 'bw')
    y, x = np.mgrid[box[1]:box[3], box[0]:box[2]] + .5
    ground = np.array(bg(suf)) * (1 - y[..., None] / 660)
    a = 1 - glass(x, y, MAP, SPEED) - glass(x, y, SONG, GEAR)
    return Image.fromarray(np.dstack([b + ground * (w - b) / 255, a * 255]).round().clip(0, 255).astype('uint8'), 'RGBA')

BOX = {'map': (48, 24, 504, 648), 'gear': (960, 24, 1416, 648), 'song': (1416, 24, 1872, 648)}
for pal, suf in modes:
    for n, b in BOX.items():
        im = tile(pal, suf, b); save('boxer2_%s_boxer%s' % (n, suf), im if n != 'gear' else im.convert('RGB').convert('RGBA'))
y, x = np.mgrid[0:COVER[3], 0:COVER[2]] + .5; y += COVER[1]; x += COVER[0]
br = np.where(y < SHADE, .92, .92 - .70 * np.clip((y - SHADE) / 26, 0, 1))
ring = np.clip(np.hypot(x - SONG, y - CY) - 165.5, 0, 1); br = br + (.16 - br) * ring         # a dark track for the song's progress
save('boxer2_cover', Image.fromarray(np.dstack([br * 255, br * 40, br * 0, br * 0 + 255]).round().astype('uint8'), 'RGBA'))

L = json.load(open(os.path.join(ROOT, 'tools', 'dials', 'boxer', 'layout.json'))); W = {w['id']: w for w in L['widgets']}
W['back'].update(hole=list(HOLE), holeWhen='mapUp', holeInset=0, holeRadius=0, mapLayout='my_cluster/boxer2')
out = [W['back'], W['strip_l'], W['strip_r']]
def add(id, type, x, y, w, h, z, conn, **k): out.append(dict(id=id, type=type, z=z, x=round(x), y=round(y), w=round(w), h=round(h), conn=conn, **k))
add('cover', 'cover', *COVER, 1, 1, mask='boxer2_cover', tile='text-muted')
def pic(id, n, b, **k): add(id, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 2, 1, picture=n, **k)
pic('pic_map', 'boxer2_map', BOX['map'], toggle='mapUp'); pic('pic_fuel', 'boxer_dials0', BOX['map'], toggle='!mapUp')
pic('pic_dials1', 'boxer_dials1', (504, 24, 960, 648)); pic('pic_gear', 'boxer2_gear', BOX['gear']); pic('pic_song', 'boxer2_song', BOX['song'])
for n in ('fuel', 'speed', 'rev'):
    g = dict(W['live_needle-' + n], z=3, conn=0)
    if n == 'fuel': g['toggle'] = '!mapUp'
    out.append(g)
q = 178; add('song_ring', 'gauge', SONG - q - 10, CY - q - 10, 2 * q + 20, 2 * q + 20, 3, 0, center=[SONG, CY], start=-112, sweep=224, band=[q - 2.5, q + 2.5, 1], signal='mediaPct', min=0, max=100, colors=['needle', 'needle'])
def text(id, t, font, x, y, w, h, color='text', align='center', **k): add(id, 'text', x, y, w, h, 5, 2, text=t, font=font, color=color, align=align, **k)
g, m, x = W['gear'], W['drive-mode'], round(GEAR)          # in the middle of its dial
out += [dict(g, x=x - g['w'] // 2), dict(m, x=x - m['w'] // 2), W['speed']]
N = dict(showWhen='media'); x = 1688
text('song_title', '{{mediaTitle}}', 'bx_title', x - 104, 390, 208, 34, ellipsis=True, **N); text('song_artist', '{{mediaArtist}}', 'bx_artist', x - 80, 427, 160, 29, 'outside', ellipsis=True, **N)
text('song_none', 'Nothing playing', 'h_label', x - 100, 420, 200, 28, 'text-muted', showWhen='!media')
# the bottom row: fuel and range under the map, oil and outside under the song
r = W['range']; f, y, h = r['font'], r['y'], r['h']
def icon(id, i, x, y, w, h): add(id, 'icon', x, y, w, h, 5, 2, icon=i, color='text-muted')
icon('pump', 'fuel', 110, y + 2, 30, 32); text('fuel_v', '{{fuelPct}} %', f, 150, y, 112, h, 'outside', 'left'); text('range', '{{range}} {{u:distLc}}', f, 290, y, 150, h, 'outside', 'left')
icon('oil_i', 'oilcan', 1518, y - 4, 50, 46); text('oil_v', '{{oil}} {{u:temp}}', f, 1576, y, 130, h, 'outside', 'left'); text('outside', '{{ambientN}} {{u:temp}}', f, 1732, y, 120, h, 'outside', 'left')
L['widgets'] = out; L['name'] = 'Boxer'; L['_about'] = 'Made by tools/gen_boxer.py (edit that and run it again).'
json.dump(L, open(os.path.join(HUD, 'layouts', 'boxer2.json'), 'w'), indent=1, ensure_ascii=False)
