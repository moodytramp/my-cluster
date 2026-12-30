#!/usr/bin/env python3
"""Writes Cruiser: a strip speedometer of the late sixties (from a photo of one), a black face between two chrome lines, tall thin numbers
in a row, marks fanned towards a pivot far below, a red needle, walnut with two windows at each end; new: the windows on
the right show the song, the dash wears the drive mode's colour. The scene is SVG. Needs
Pillow, numpy and node with Playwright. Run tools/bake_fonts.py my_cluster after."""
import colorsys, math, os, subprocess, tempfile
import numpy as np
from PIL import Image
from gen_map_themes import Widgets, layout, save
MODES = {'': (203, .72), '_sport': (4, .80), '_eco': (152, .62)}      # hue, how colourful
H, Y0, Y1 = 660, 150, 552                                 # the strip between the chrome lines
C, HALF, D, TT = 960, 33, 812, 322                        # the needle's middle x, half its sweep in degrees, how far its pivot is under TT, the marks' upper ends
TOP = 260
WOOD = 372                                                # the walnut's width at each end
WIN = ((38, 176, 342, 404), (38, 424, 342, 528))          # the left windows; the right ones mirrored
FACE = (380, 186, 1540, 384)                              # numbers and marks, one sharp picture
ang = lambda v: math.radians((v / TOP * 2 - 1) * HALF)
def ray(v, y): return C + (TT + D - y) * math.tan(ang(v))
mir = lambda b: (1920 - b[2], b[1], 1920 - b[0], b[3])
WINS = WIN + tuple(mir(b) for b in WIN)

W_, H_ = 20, 82                                           # a digit, between its strokes' middles
def digit(c):
    r = W_ / 2; oval = lambda y0, y1: 'M0 %g A%g %g 0 0 1 %g %g V%g A%g %g 0 0 1 0 %g Z' % (y0 + r, r, r, W_, y0 + r, y1 - r, r, r, y1 - r)
    return {'0': oval(0, H_), '8': oval(0, 38) + oval(38, H_), '1': 'M1 %g L%g 0 V%g' % (W_ * .7, W_ * .5, H_ + 2.4),
            '2': 'M0 18 V%g A%g %g 0 0 1 %g %g V22 C%g 42 0 56 0 %g H%g' % (r, r, r, W_, r, W_, H_, W_ + 2.4),
            '4': 'M%g %g V0 L-1 58 H%g' % (W_ * .78, H_ + 2.4, W_ + 3), '6': oval(36, H_) + 'M%g 18 V%g A%g %g 0 0 0 0 %g V48' % (W_, r, r, r, r)}[c]
def number(v, y, col):
    s = str(v); at = [0]
    for ch in s[:-1]: at.append(at[-1] + (20 if ch == '1' else 31))
    x = ray(v, TT) - (at[-1] + W_) / 2 - (14 if v in (0, TOP) else 0)      # the first and the last a little to the left of their marks
    return ''.join('<path transform="translate(%.2f %g)" d="%s" fill="none" stroke="%s" stroke-width="5" stroke-linejoin="round"/>' % (x + a, y, digit(c), col) for a, c in zip(at, s))

def scene(h):
    def c(l, k=1): return '#%02x%02x%02x' % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h[0] / 360, l, h[1] * k))
    G = ''.join('<filter id="b%d" x="-300" y="-300" width="2600" height="1400" filterUnits="userSpaceOnUse"><feGaussianBlur stdDeviation="%d"/></filter>' % (n, n) for n in (4, 14, 40))
    def lin(id, x1, y1, x2, y2, stops):
        nonlocal G; G += '<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s" gradientUnits="userSpaceOnUse">%s</linearGradient>' % (id, x1, y1, x2, y2, ''.join('<stop offset="%s" stop-color="%s" stop-opacity="%s"/>' % s for s in stops)); return 'url(#%s)' % id
    rect = lambda b, r, f, x='': '<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s" %s/>' % (b[0], b[1], b[2] - b[0], b[3] - b[1], r, f, x)
    # the padded dash over the strip, in the mode's colour; the lower dash
    dash = rect((0, 0, 1920, 136), 0, lin('d1', 0, 0, 0, 136, [(0, c(.03), 1), (.30, c(.17), 1), (.52, c(.25), 1), (.74, c(.16), 1), (1, c(.04), 1)]))
    dash += '<ellipse cx="960" cy="62" rx="620" ry="13" fill="%s" opacity=".30" filter="url(#b40)"/>' % c(.68, .8)
    dash += rect((0, 0, 1920, 136), 0, lin('d2', 0, 0, 1920, 0, [(0, '#000', .72), (.3, '#000', .14), (.7, '#000', .14), (1, '#000', .72)]))
    dash += rect((0, 134, 1920, 151), 0, lin('d3', 0, 134, 0, 151, [(0, '#020303', 1), (.4, '#15181b', 1), (1, '#030404', 1)]))
    low = rect((0, 551, 1920, 660), 0, lin('e1', 0, 551, 0, 660, [(0, '#050607', 1), (.16, '#15181b', 1), (.5, '#0b0d0f', 1), (1, '#000', 1)]))
    # the face: black, a little sheen
    face = rect((WOOD, Y0, 1920 - WOOD, Y1), 0, lin('f1', 0, Y0, 0, Y1, [(0, '#040506', 1), (.10, '#0f1113', 1), (.55, '#0a0b0d', 1), (1, '#030404', 1)]))
    # walnut
    G += '<filter id="w" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".0034 .085" numOctaves="5" seed="11"/><feColorMatrix values="0 0 0 0 .10  0 0 0 0 .040  0 0 0 0 .016  2.6 0 0 0 -.78"/><feComposite in2="SourceGraphic" operator="in"/></filter>'
    G += '<filter id="w2" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency=".002 .022" numOctaves="3" seed="5"/><feColorMatrix values="0 0 0 0 .62  0 0 0 0 .33  0 0 0 0 .15  0 2.4 0 0 -.98"/><feComposite in2="SourceGraphic" operator="in"/></filter>'
    wood = ''
    for i, b in enumerate(((0, Y0, WOOD, Y1), (1920 - WOOD, Y0, 1920, Y1))):
        wood += rect(b, 0, '#5a2f17') + rect(b, 0, '#fff', 'filter="url(#w2)" opacity=".75"') + rect(b, 0, '#fff', 'filter="url(#w)"')
        wood += rect(b, 0, lin('ws%d' % i, 0, Y0, 0, Y1, [(0, '#000', .55), (.07, '#000', .10), (.5, '#000', .12), (1, '#000', .5)]))
        x = WOOD - 1 if i == 0 else 1920 - WOOD + 1; wood += '<path d="M%g %gV%g" stroke="%s" stroke-width="2.4"/>' % (x, Y0, Y1, lin('we%d' % i, 0, Y0, 0, Y1, [(0, '#f0c79a', .75), (1, '#8a5a34', .5)]))
    for i, b in enumerate(WINS):
        wood += rect((b[0] - 7, b[1] - 7, b[2] + 7, b[3] + 7), 13, lin('g%d' % i, 0, b[1] - 7, 0, b[3] + 7, [(0, '#1a0b04', .95), (.5, '#1a0b04', .55), (1, '#e0a878', .45)]))
        wood += rect(b, 8, lin('v%d' % i, 0, b[1], 0, b[3], [(0, '#020203', 1), (.3, '#0b0d0f', 1), (1, '#101316', 1)])) + rect(b, 8, 'none', 'stroke="#000" stroke-opacity=".8" stroke-width="2"')
    # chrome
    chrome = ''
    for i, y in enumerate((Y0, Y1)): chrome += rect((0, y - 4, 1920, y + 4), 0, lin('c%d' % i, 0, y - 4, 0, y + 4, [(0, '#5c636b', 1), (.25, '#f7fafd', 1), (.5, '#aab2ba', 1), (.62, '#3a4047', 1), (.85, '#c3cad1', 1), (1, '#23272b', 1)])) + rect((0, y - 4, 1920, y + 4), 0, lin('k%d' % i, 0, 0, 1920, 0, [(0, '#000', .55), (.22, '#000', 0), (.4, '#000', .28), (.6, '#fff', .25), (.8, '#000', .15), (1, '#000', .6)]))
    # numbers and marks, ivory
    ivory = '#efeadd'; dial = ''.join(number(v, 200, ivory) for v in (0, *range(20, TOP + 1, 40)))
    mark = lambda v, a, b, col, w: '<path d="M%.2f %gL%.2f %g" stroke="%s" stroke-width="%s" stroke-linecap="round"/>' % (ray(v, a), a, ray(v, b), b, col, w)
    for v in range(0, TOP + 1, 10): dial += mark(v, TT, TT + 50, ivory, 4) if v % 20 == 0 else mark(v, TT + 18, TT + 42, ivory, 2.4)
    defs = '<defs>%s</defs>' % G
    return dict(back=defs + dash + low + face, wood=defs + wood, chrome=defs + chrome, dial=defs + dial)

def cruiser():
    svg = lambda body: '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="%d" viewBox="0 0 1920 %d">%s</svg>' % (H, H, body)
    I = {}
    with tempfile.TemporaryDirectory() as t:
        for m, h in MODES.items():
            for n, b in scene(h).items():
                if m and n != 'back': continue            # the rest is the same in every mode
                I[n + m] = os.path.join(t, n + m); open(I[n + m] + '.svg', 'w').write(svg(b))
        subprocess.check_call(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'svg_png.js')] + [p + '.svg' for p in I.values()])
        I = {n: Image.open(p + '.png').convert('RGBA') for n, p in I.items()}
    ease = lambda v: (lambda t: t * t * (3 - 2 * t))(np.clip(v, 0, 1))
    for m in MODES: save('cruiser_back_cruiser' + m, I['back' + m].resize((960, H // 2), Image.BOX))
    pieces = dict(wood_l=('wood', (0, Y0 - 4, WOOD + 2, Y1 + 4)), wood_r=('wood', (1920 - WOOD - 2, Y0 - 4, 1920, Y1 + 4)), line_t=('chrome', (0, Y0 - 4, 1920, Y0 + 4)), line_b=('chrome', (0, Y1 - 4, 1920, Y1 + 4)), dial=('dial', FACE))
    for n, (src, b) in pieces.items(): save('cruiser_' + n, I[src].crop(b))
    # the cover fills the right upper window
    x0, y0, x1, y1 = cov = WINS[2]; k = 4; from PIL import ImageDraw
    m = Image.new('L', ((x1 - x0) * k, (y1 - y0) * k)); ImageDraw.Draw(m).rounded_rectangle((k, k, (x1 - x0 - 1) * k, (y1 - y0 - 1) * k), 8 * k, fill=255); a = np.asarray(m.resize((x1 - x0, y1 - y0), Image.BOX)).astype(float)
    y = np.mgrid[0:y1 - y0, 0:x1 - x0][0]; br = 255 * (.72 + .28 * ease(y / 16))
    save('cruiser_cover', Image.fromarray(np.dstack([br, a * 0 + 255, a * 0, a]).round().astype('uint8'), 'RGBA'))

    W = Widgets(); W.add('under', 'fill', 0, 0, 1920, H, 0, color='bg')
    W.add('strip_l', 'grad', 0, H, 1380, 60, 0, colors=['bg', 'bg'], span=[0, 720], stripRow='l'); W.add('strip_r', 'grad', 1460, H, 460, 60, 0, colors=['bg', 'bg'], span=[0, 720], stripRow='r')
    sweep = dict(signal='speed', min=0, max=TOP, center=[C, TT + D], start=-90 - HALF, sweep=2 * HALF)
    def live(id, y0, z, **k): x = C - ray(0, y0) + 12; W.add(id, 'gauge', C - x, y0, 2 * x, Y1 - 3 - y0, z, 0, **sweep, **k)
    W.add('scene', 'picture', 0, 0, 1920, H, 2, 1, picture='cruiser_back', own=True)
    for n, (src, b) in pieces.items(): W.add('pic_' + n, 'picture', b[0], b[1], b[2] - b[0], b[3] - b[1], 3, 1, picture='cruiser_' + n)
    live('needle', TT, 4, needle=[300, 1000, 3.6, 3.6], needleColor='needle', shadow=[5, 3, .5, 1.5])
    W.text('unit', 'km/h', 'h_label', 400, 508, 80, 28, 'dim', 'left', conn=3)
    # the left windows: gear and mode, fuel
    x0, y0, x1, y1 = WINS[0]; W.text('gear', '{{gear}}', 'cr_gear', x0 + 10, y0 + 28, x1 - x0 - 20, 124); W.text('mode', '{{mode}}', 'cr_small', x0 + 10, y1 - 60, x1 - x0 - 20, 34, 'accent')
    x0, y0, x1, y1 = WINS[1]; W.add('pump', 'icon', x0 + 22, y0 + 20, 30, 32, 6, 2, icon='fuel', color='dim'); W.text('range', '{{range}} {{u:distLc}}', 'cr_val', x0 + 66, y0 + 18, x1 - x0 - 88, 42, align='right')
    bar = dict(gap=0, segments=65, trackColor='track'); W.add('fuel_bar', 'meter', x0 + 22, y1 - 28, x1 - x0 - 44, 6, 6, 3, signal='fuel', min=0, max=1, colors=['accent'] * 3, **bar)
    # the right ones: the song
    N = dict(showWhen='media'); W.add('cover', 'cover', cov[0], cov[1], cov[2] - cov[0], cov[3] - cov[1], 6, 1, mask='cruiser_cover', tile='panel')
    x0, y0, x1, y1 = WINS[3]; w = x1 - x0 - 44
    W.text('song_title', '{{mediaTitle}}', 'cr_title', x0 + 22, y0 + 10, w, 34, align='left', ellipsis=True, **N); W.text('song_artist', '{{mediaArtist}}', 'h_label', x0 + 22, y0 + 45, w, 28, 'dim', 'left', ellipsis=True, **N)
    W.add('song_bar', 'meter', x0 + 22, y1 - 20, w, 6, 6, 3, signal='mediaPct', min=0, max=100, colors=['accent'] * 3, showWhen='media', **bar)
    W.text('song_none', 'Nothing playing', 'h_label', x0 + 22, y0 + 38, w, 28, 'dim', showWhen='!media')
    # the lower dash
    y = 584
    for n, x, s, ic, iw in (('time', 420, '{{time}}', None, 0), ('oil', 690, '{{oil}} {{u:temp}}', 'oilcan', 52), ('coolant', 1230, '{{coolant}} {{u:temp}}', 'therm', 40), ('out', 1500, '{{ambient}} {{u:temp}}', None, 0)):
        if ic: W.add(n + '_i', 'icon', x - 40 - iw, y - 3, iw, 44, 6, 2, icon=ic, color='dim'); W.text(n, s, 'cr_val', x - 28, y, 130, 42, align='left')
        else: W.text(n, s, 'cr_val', x - 80, y, 160, 42)
    W.text('speed', '{{speed}} {{u:speedLc}}', 'cr_speed', 810, 574, 300, 62, conn=3)
    layout('cruiser', 'Cruiser', 'cruiser', W)
if __name__ == '__main__': cruiser()
