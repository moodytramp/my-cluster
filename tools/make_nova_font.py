#!/usr/bin/env python3
"""Makes tools/fonts-src/NovaWide.ttf: Michroma (SIL OFL 1.1, Michroma-OFL.txt) under another name, its 1 narrower and without the foot
and its degree sign up at the top of the figures. Needs fontTools."""
import os
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts-src')
f = TTFont(os.path.join(SRC, 'Michroma-Regular.ttf')); gs = f.getGlyphSet()
p = TTGlyphPen(None); pts = [(x - 398, y) for x, y in ((1192, 0), (1192, 1374), (619, 1183), (558, 1331), (1178, 1536), (1384, 1536), (1384, 0))]
p.moveTo(pts[0]); [p.lineTo(q) for q in pts[1:]]; p.closePath(); one = p.glyph()
r = RecordingPen(); gs['degree'].draw(r); p = TTGlyphPen(None); k = .72; mv = lambda q: (round(q[0] * k), round((q[1] - 928) * k) + 1536)
for op, a in r.value: getattr(p, op)(*[mv(q) for q in a])
f['glyf']['one'] = one; f['glyf']['degree'] = p.glyph(); f['hmtx']['one'] = (1190, 160); f['hmtx']['degree'] = (900, round(192 * k))
for t in ('fpgm', 'prep', 'cvt ', 'GPOS', 'GSUB', 'GDEF'): del f[t]                # the hints and pairs belong to the old shapes
for g in f['glyf'].glyphs: f['glyf'][g].removeHinting()
for n in f['name'].names:
    if n.nameID in (1, 3, 4, 6, 16): n.string = 'NovaWide'
f.save(os.path.join(SRC, 'NovaWide.ttf'))
