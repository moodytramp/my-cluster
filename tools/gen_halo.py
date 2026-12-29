#!/usr/bin/env python3
"""Writes the Halo and Halo V2 layouts (python3 tools/gen_halo.py). V2 has two panels beside the curve: the map and the song playing. Its colours follow the drive mode (hud_themes.js)."""
import json, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'apps', 'my_cluster', 'hud', 'layouts')
CX, HALF, TOP, DROP = 960, 428, 168, 90      # the rev curve: y = DROP u^2 + TOP, u = (x - CX) / HALF

PY, PW, PH, PL, PR = 150, 440, 440, 40, 1440      # V2's panels: top, size, left edges. The map's shape is in cluster-map-layouts.json too

def layout(name, theme, v2=False):
    W = []
    def add(id, type, x, y, w, h, **k):
        W.append(dict(id=id, type=type, z=k.pop('z', 5), x=round(x), y=round(y), w=w, h=h, **k))
    def text(id, t, font, x, y, w, h, color='fg', align='center', **k):
        add(id, 'text', x, y, w, h, text=t, font=font, color=color, align=align, **k)
    fill = {'class': 'content', 'z': 0, 'color': 'bg'}
    add('bg', 'fill', 0, 0, 1920, 660, **fill, **(dict(hole=[PL, PY, PW, PH], holeWhen='mapUp', holeInset=0, holeRadius=36, mapLayout='my_cluster/halo2') if v2 else {}))
    if v2:
        card = {'class': 'content', 'z': 1, 'fill': 'card', 'line': 'card', 'border': 0, 'radius': 36, 'head': 0}
        add('card_l', 'box', PL, PY, PW, PH, toggle='!mapUp', **card)
        add('card_r', 'box', PR, PY, PW, PH, **card)
        # without the map: three readings
        for i, (lab, val, unit) in enumerate((('Range', '{{range}}', '{{u:distLc}}'), ('Torque', '{{torque}}', '{{u:torque}}'), ('Power', '{{power}}', '{{u:powerLc}}'))):
            y = PY + 108 + i * 98
            text('l%d_l' % i, lab, 'h_label', PL + 44, y, 160, 28, 'dim', 'left', toggle='!mapUp')
            text('l%d_v' % i, val, 'h_val', PL + 200, y - 8, 130, 37, 'fg', 'right', toggle='!mapUp')
            text('l%d_u' % i, unit, 'h_label', PL + 340, y, 60, 28, 'dim', 'left', toggle='!mapUp')
        # the song (hud.js HmiMediaState, cover_art.js): its cover over its title
        X, SW, ART = PR + 40, PW - 80, 204
        add('cover', 'cover', PR + (PW - ART) / 2, PY + 32, ART, ART, radius=20, tile='track', color='dim', **{'class': 'content', 'z': 2})
        text('song_none', 'Nothing playing', 'h_label', X, PY + 296, SW, 28, 'dim', showWhen='!media')
        text('song_title', '{{mediaTitle}}', 'h_title', X, PY + 260, SW, 42, 'fg', 'center', ellipsis=True, showWhen='media')
        text('song_artist', '{{mediaArtist}}', 'h_artist', X, PY + 306, SW, 32, 'dim', 'center', ellipsis=True, showWhen='media')
        add('song_bar', 'meter', X, PY + 362, SW, 5, signal='mediaPct', min=0, max=100, segments=90, gap=0, colors=['accent'] * 3, showWhen='media', **{'class': 'content', 'z': 2})
        text('song_at', '{{mediaElapsed}}', 'h_label', X, PY + 380, 120, 27, 'dim', 'left', showWhen='media')
        text('song_left', '{{mediaLeft}}', 'h_label', X + SW - 120, PY + 380, 120, 27, 'dim', 'right', showWhen='media')
    add('revs', 'ribbon', CX - HALF - 40, TOP - 40, 2 * HALF + 80, DROP + 90, curve=[DROP, 0, TOP],
        span=[CX - HALF, CX + HALF, CX, HALF], over=1000, flash=False, **{'class': 'content', 'z': 2})
    add('gear_pill', 'box', CX - 39, 258, 78, 50, fill='bg', line='accent', border=2, radius=25, head=0, **{'class': 'content', 'z': 2})
    # numbers under the curve's dots, one set per redline setting (5000: 0..6, 6000: 0..7, 7000: 0..8)
    for red in (5, 6, 7):
        n = red + 1
        for i in range(n + 1):
            x = CX - HALF + 2 * HALF * i / n
            u = (x - CX) / HALF
            text('rs%d_%d' % (red, i), str(i), 'h_label', x - 15, DROP * u * u + TOP + 45, 30, 27,
                 'hot' if i >= n - 1 else 'dim', toggle='ribScale=%d' % red)
    text('gear', '{{gearnum}}', 'h_gear', CX - 34, 270, 68, 27)
    text('speed', '{{speed}}', 'h_speed', CX - 230, 346, 460, 172)
    text('speed_unit', '{{u:speedLc}}', 'h_label', CX - 60, 538, 120, 28, 'dim')
    L, R, CW = 540, 1380, 200
    for id, label, val, side, y in (('oil', 'Oil', '{{oil}}°', 'left', 428), ('coolant', 'Coolant', '{{coolant}}°', 'left', 520)):
        text(id + '_l', label, 'h_label', L, y, CW, 28, 'dim', side)
        text(id, val, 'h_val', L, y + 30, 100, 37, 'fg', side)
    text('boost_l', 'Boost', 'h_label', R - CW, 428, CW, 28, 'dim', 'right')
    text('boost', '{{boost}}', 'h_val', R - 136, 458, 90, 37, 'fg', 'right')
    text('boost_u', '{{u:boost}}', 'h_label', R - 42, 466, 42, 28, 'dim', 'right')
    text('mode_l', 'Mode', 'h_label', R - CW, 520, CW, 28, 'dim', 'right')
    text('mode', '{{mode}}', 'h_mode', R - 300, 554, 300, 30, 'fg', 'right')
    add('fuel', 'meter', CX - 110, 610, 220, 5, signal='fuel', min=0, max=1, segments=55, gap=0,
        colors=['fg', 'fg', 'fg'], **{'class': 'content', 'z': 2})
    add('fuel_icon', 'icon', CX - 148, 599, 22, 26, icon='fuel', color='dim')
    # Cluster Themes' own bottom row (from its Minimal): BMW's gear letter at x 1380..1460 stays uncovered, and the
    # setting "Leave BMW's bottom strip clear" drops the whole row
    add('strip_cover_l', 'fill', 0, 660, 1380, 60, stripRow='l', **fill)
    add('strip_cover_r', 'fill', 1460, 660, 460, 60, stripRow='r', **fill)
    row = lambda id, t, x, w, side, color, al: text(id, t, 'h_label', x, 678, w, 27, color, al, stripRow=side, z=3)
    row('strip_time', '{{time}}', 198, 70, 'l', 'fg', 'right')
    row('strip_ampm', '{{ampm}}', 274, 32, 'l', 'dim', 'left')
    row('strip_range', '{{range}}', 920, 60, 'l', 'fg', 'right')
    row('strip_range_u', '{{u:distLc}}', 986, 32, 'l', 'dim', 'left')
    row('strip_out', '{{ambientN}}', 1712, 44, 'r', 'fg', 'right')
    row('strip_out_u', '{{u:temp}}', 1762, 30, 'r', 'dim', 'left')
    if v2:
        for w in W:
            # the clock and the outside temperature under the middle of their panels
            if w['id'] in ('strip_time', 'strip_ampm'): w['x'] += 21
            if w['id'] in ('strip_out', 'strip_out_u'): w['x'] -= 97
            # the range is in the left panel already, unless the map is there
            if w['id'] in ('strip_range', 'strip_range_u'): w['toggle'] = 'mapUp'
            # three connections (at most 8 layers on each): the background with the map's window and the curve, the rest, the texts
            w['conn'] = 2 if w['type'] in ('text', 'icon') else 0 if w['id'] in ('bg', 'revs', 'strip_cover_l', 'strip_cover_r') else 1
    return dict(schemaVersion=2, name=name, packWaste=5, theme=theme,
                _about='Halo, generated by tools/gen_halo.py (edit that and regenerate).', widgets=W)

for file, name in (('halo', 'Halo'), ('halo2', 'Halo V2')):
    with open(os.path.join(OUT, file + '.json'), 'w') as f:
        json.dump(layout(name, 'halo', file == 'halo2'), f, indent=2, ensure_ascii=False)
        f.write('\n')
