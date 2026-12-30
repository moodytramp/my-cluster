'use strict';
/**
 * The emblems the home-screen widget shows, one per theme: original drawings (no car maker's badge), written as SVG here
 * and packed into apps/my_cluster/hud/logos/<theme>.json ({ w, h, z: deflated RGBA rows }, as hud/previews).
 *   node tools/make_logos.js [folder for a PNG of each]      (needs Playwright with Chromium)
 */
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const { chromium } = require('playwright');
const K = 260 / 240;                    // px per unit, for the widget's picture of 768 x 512
const OUT = path.join(__dirname, '..', 'apps', 'my_cluster', 'hud', 'logos');
const P = (r, a) => [120 + r * Math.cos(a * Math.PI / 180), 120 + r * Math.sin(a * Math.PI / 180)].map((v) => v.toFixed(2)).join(' ');
const arc = (r, a, b) => `M${P(r, a)}A${r} ${r} 0 ${Math.abs(b - a) > 180 ? 1 : 0} ${b > a ? 1 : 0} ${P(r, b)}`;
const ticks = (r0, r1, a, b, n, c, w) => Array.from({ length: n }, (_, i) => a + (b - a) * i / (n - 1)).map((q) => `<path d="M${P(r0, q)}L${P(r1, q)}" stroke="${c}" stroke-width="${w}"/>`).join('');
const lin = (id, a, b, v) => `<linearGradient id="${id}" x1="0" y1="0" x2="${v ? 0 : 1}" y2="${v ? 1 : 0}"><stop stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;
const chrome = '<linearGradient id="m" x1="0" y1="0" x2=".6" y2="1"><stop stop-color="#fff"/><stop offset=".45" stop-color="#9aa2aa"/><stop offset=".55" stop-color="#5c636b"/><stop offset="1" stop-color="#d5dade"/></linearGradient>';
const mirror = (g) => g + `<g transform="translate(240 0) scale(-1 1)">${g}</g>`;
const disc = (fill, r) => `<circle cx="120" cy="120" r="${r || 106}" fill="${fill}" stroke="url(#m)" stroke-width="7"/>`;
// "WxH|": a drawing wider than the usual 240 x 240
const BIG = /^(\d+)x(\d+)\|/;
const poly = (pts, fill, more) => `<path d="M${pts.map((q) => q.map((v) => Math.round(v * 10) / 10).join(' ')).join('L')}Z" fill="${fill}" ${more || ''}/>`;
/** swept feathers to the left of x 250, longest on top; mirrored for the right wing */
const wings = (fill, edge) => {
    const l = [0, 1, 2, 3, 4].map((i) => { const y = 34 + i * 27, t = 8 + i * i * 7 + i * 16; return poly([[t, y - 16 + i * 3], [252, y], [252, y + 20], [t + 34, y + 8 + i * 2]], fill, `stroke="${edge}" stroke-width="2" stroke-linejoin="round"`); }).join('');
    return l + `<g transform="translate(560 0) scale(-1 1)">${l}</g>`;
};
const LOGOS = {
    // two blades, back to back, with three cuts of colour between them
    blades: `330x200|<defs>${lin('w', '#ffffff', '#aeb6be', 1)}</defs>` + [['#37b6e6', 0], ['#2b3f9e', 44], ['#e0252b', 88]].map(([c, x]) => poly([[x + 62, 6], [x + 100, 6], [x + 50, 100], [x + 100, 194], [x + 62, 194], [x + 12, 100]], c)).join('') + poly([[208, 6], [272, 6], [322, 100], [272, 194], [208, 194], [258, 100]], 'url(#w)'),
    halo: `<defs>${lin('b', '#3f8cff', '#dff0ff')}<filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter></defs>`
        + `<path d="M20 128A118 118 0 0 1 220 128" fill="none" stroke="#3f8cff" stroke-width="16" filter="url(#g)" opacity=".8"/><path d="M20 128A118 118 0 0 1 220 128" fill="none" stroke="url(#b)" stroke-width="13" stroke-linecap="round"/><circle cx="120" cy="138" r="15" fill="#fff"/><path d="M72 180H168" stroke="#8a93a0" stroke-width="8" stroke-linecap="round"/>`,
    // Halo's curve over the two panels: a map arrow and a note
    halo2: `<defs>${lin('b', '#3f8cff', '#dff0ff')}<filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter></defs>`
        + `<path d="M20 110A118 118 0 0 1 220 110" fill="none" stroke="#3f8cff" stroke-width="16" filter="url(#g)" opacity=".8"/><path d="M20 110A118 118 0 0 1 220 110" fill="none" stroke="url(#b)" stroke-width="13" stroke-linecap="round"/>`
        + `<rect x="24" y="126" width="90" height="90" rx="20" fill="#1d2430"/><rect x="126" y="126" width="90" height="90" rx="20" fill="#1d2430"/><path d="M69 144L88 196L69 185L50 196Z" fill="#4d9bff"/>`
        + `<path d="M160 190V152L188 146V184" fill="none" stroke="#fff" stroke-width="7" stroke-linejoin="round"/><ellipse cx="153" cy="191" rx="11" ry="8.5" fill="#fff"/><ellipse cx="181" cy="185" rx="11" ry="8.5" fill="#fff"/>`,
    aura: `<defs>${lin('a', '#7a5cff', '#5fe0ff')}<radialGradient id="c"><stop stop-color="#8f7bff" stop-opacity=".75"/><stop offset="1" stop-color="#2a3cff" stop-opacity="0"/></radialGradient></defs><circle cx="120" cy="120" r="88" fill="url(#c)"/><path d="${arc(96, 130, 410)}" fill="none" stroke="url(#a)" stroke-width="19" stroke-linecap="round"/><circle cx="120" cy="120" r="24" fill="#fff"/>`,
    dualglass: `<defs>${lin('a', '#6f6bff', '#a9a6ff', 1)}${lin('b', '#5fd0ff', '#2a7bd8', 1)}</defs><circle cx="82" cy="120" r="68" fill="url(#a)" fill-opacity=".55" stroke="#c9c7ff" stroke-width="5"/><circle cx="158" cy="120" r="68" fill="url(#b)" fill-opacity=".55" stroke="#c5ecff" stroke-width="5"/><path d="M120 64A68 68 0 0 1 120 176A68 68 0 0 1 120 64Z" fill="#fff" fill-opacity=".85"/>`,
    meridian: `<g fill="none" stroke="#a7b0bb" stroke-width="6"><circle cx="120" cy="120" r="100"/><ellipse cx="120" cy="120" rx="48" ry="100"/><path d="M20 120H220M34 70H206M34 170H206"/></g><path d="M120 62L164 172L120 148L76 172Z" fill="#4d9bff" stroke="#0c0d0f" stroke-width="9" stroke-linejoin="round" paint-order="stroke"/>`,
    // half dials cut from straight lines that meet in a point
    vertex: `340x200|<defs>${lin('w', '#ffffff', '#aeb6be', 1)}</defs>` + [['#37b6e6', 0], ['#2b3f9e', 36], ['#e0252b', 72]].map(([c, x]) => poly([[x + 8, 8], [x + 40, 8], [x + 122, 192], [x + 90, 192]], c)).join('') + poly([[262, 8], [332, 8], [250, 192], [202, 192], [190, 166]], 'url(#w)'),
    // Vertex V2: its two blades, the map's arrow between them
    vertex2: `<path d="M92 34Q40 60 24 120Q40 196 84 206" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/><path d="M148 34Q200 60 216 120Q200 196 156 206" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/><path d="M90 52Q52 74 40 120Q52 178 84 190L68 120Z" fill="#6c727c"/><path d="M150 52Q188 74 200 120Q188 178 156 190L172 120Z" fill="#e0341f"/><path d="M120 78L148 158L120 141L92 158Z" fill="#4d9bff"/>`,
    // Prism V2: the cover's shape along the right edge, the note on it
    prism2: `<defs>${lin('p3', '#ff3426', '#ff963c', 1)}${lin('p3c', '#4a2a9c', '#d0457a', 1)}</defs><path d="M118 30H158L208 104L156 210H102L160 104Z" fill="url(#p3c)"/><path d="M68 30L18 104L76 210M102 30L156 104L88 210" fill="none" stroke="#fff" stroke-width="10" stroke-linejoin="round"/><path d="M38 104L86 194" fill="none" stroke="url(#p3)" stroke-width="13"/><path d="M38 104L78 42" fill="none" stroke="#3a4556" stroke-width="13"/><path d="M174 128V88L196 83V121" fill="none" stroke="#fff" stroke-width="6" stroke-linejoin="round"/><ellipse cx="167.5" cy="129" rx="9.5" ry="7.5" fill="#fff"/><ellipse cx="189.5" cy="122" rx="9.5" ry="7.5" fill="#fff"/>`,
    // Prism without a map: its panes of glass, the mesh between them
    prismvector: `<defs>${lin('pv', '#0c2a55', '#c8d8e0', 1)}</defs><path d="M88 30L30 104L96 210M152 30L210 104L144 210" fill="none" stroke="#fff" stroke-width="10" stroke-linejoin="round"/><path d="M120 62V178M96 76L144 104M144 76L96 104M96 104L144 132M144 104L96 132M104 137L136 155M136 137L104 155" stroke="#2f8fd0" stroke-width="3"/><path d="M88 56L52 104L98 184H114Z" fill="url(#pv)"/><path d="M152 56L188 104L142 184H126Z" fill="url(#pv)"/><path d="M88 56L114 184" stroke="#3480ff" stroke-width="4"/><path d="M152 56L126 184" stroke="#ff2c34" stroke-width="4"/>`,
    // Nova: its frame, the tunnel running away inside it
    nova: `<defs>${lin('nv', '#7f62f4', '#efe6ff', 1)}<filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter></defs><path d="M66 40H174L222 106L178 204H62L18 106Z" fill="#1d0c4e"/>`
        + `<path d="M66 40H174L222 106L178 204H62L18 106Z" fill="none" stroke="#6a35ff" stroke-width="18" stroke-linejoin="round" filter="url(#g)" opacity=".8"/><path d="M66 40L98 94M174 40L142 94M18 106L82 122M222 106L158 122M62 204L96 156M178 204L144 156M120 40V94M120 204V156" stroke="#7a55e8" stroke-width="3"/>`
        + `<path d="M82 66H158L190 113L160 181H80L50 113Z" fill="none" stroke="#7a55e8" stroke-width="4" stroke-linejoin="round"/><path d="M98 94H142L158 122L144 156H96L82 122Z" fill="#b79bff" stroke="#efe6ff" stroke-width="4" stroke-linejoin="round"/><path d="M66 40H174L222 106L178 204H62L18 106Z" fill="none" stroke="url(#nv)" stroke-width="12" stroke-linejoin="round"/>`,
    // Nova V2: the same frame, a map with its arrow inside
    nova2: `<defs>${lin('nv', '#7f62f4', '#efe6ff', 1)}<clipPath id="c"><path d="M66 40H174L222 106L178 204H62L18 106Z"/></clipPath><filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter></defs><path d="M66 40H174L222 106L178 204H62L18 106Z" fill="none" stroke="#6a35ff" stroke-width="18" stroke-linejoin="round" filter="url(#g)" opacity=".8"/>`
        + `<g clip-path="url(#c)"><path d="M0 0H240V240H0Z" fill="#140a30"/><path d="M52 20L74 220M168 20L190 220M10 92L230 66M10 168L230 142" stroke="#5a3fae" stroke-width="7"/><path d="M118 210V130L146 30" fill="none" stroke="#b79bff" stroke-width="12"/></g><path d="M118 82L148 162L118 145L88 162Z" fill="#fff"/><path d="M66 40H174L222 106L178 204H62L18 106Z" fill="none" stroke="url(#nv)" stroke-width="12" stroke-linejoin="round"/>`,
    // Nova V3: the frame, the tunnel, the map's window with its arrow at the end
    nova3: `<defs>${lin('nv', '#7f62f4', '#efe6ff', 1)}<clipPath id="c"><path d="M88 70H152L180 116L152 180H88L60 116Z"/></clipPath><filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter></defs><path d="M66 40H174L222 106L178 204H62L18 106Z" fill="#1d0c4e"/><path d="M66 40H174L222 106L178 204H62L18 106Z" fill="none" stroke="#6a35ff" stroke-width="18" stroke-linejoin="round" filter="url(#g)" opacity=".8"/>`
        + `<path d="M66 40L88 70M174 40L152 70M18 106L60 116M222 106L180 116M62 204L88 180M178 204L152 180" stroke="#7a55e8" stroke-width="4"/><g clip-path="url(#c)"><path d="M0 0H240V240H0Z" fill="#0e0722"/><path d="M50 100L190 84M50 158L190 142" stroke="#5a3fae" stroke-width="6"/><path d="M120 190V120L138 60" fill="none" stroke="#b79bff" stroke-width="10"/></g><path d="M120 90L141 148L120 136L99 148Z" fill="#fff"/><path d="M88 70H152L180 116L152 180H88L60 116Z" fill="none" stroke="#b79bff" stroke-width="7" stroke-linejoin="round"/><path d="M66 40H174L222 106L178 204H62L18 106Z" fill="none" stroke="url(#nv)" stroke-width="12" stroke-linejoin="round"/>`,
    // Echo: its two panels, the sound wave between them
    echo: `<defs><filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter></defs>`
        + [['#22d3ee', '#b9f4ff', ''], ['#c04dff', '#eccbff', ' transform="translate(240 0) scale(-1 1)"']].map(([a, b, t]) => `<g${t} fill="none" stroke-linejoin="round"><path d="M50 42H92L62 120L92 198H40L18 164V84Z" stroke="${a}" stroke-width="16" filter="url(#g)" opacity=".7"/><path d="M50 42H92L62 120L92 198H40L18 164V84Z" fill="${a}" fill-opacity=".16" stroke="${b}" stroke-width="8"/></g>`).join('')
        + [[84, 26, '#8be9fb'], [102, 62, '#a5d8ff'], [120, 100, '#fff'], [138, 62, '#d9c2ff'], [156, 26, '#e3b0ff']].map(([x, h, c]) => `<path d="M${x} ${120 - h / 2}V${120 + h / 2}" stroke="${c}" stroke-width="9" stroke-linecap="round"/>`).join(''),
    // Orbit: a planet, its ring of light, the song's moon on the way round
    orbit: `<defs>${lin('ob', '#5f8fd0', '#dbe8fb', 1)}<radialGradient id="p" cx=".36" cy=".3" r=".85"><stop offset="0" stop-color="#4a6fa8"/><stop offset=".6" stop-color="#14233c"/><stop offset="1" stop-color="#070c16"/></radialGradient><filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter></defs>`
        + `<circle cx="120" cy="120" r="92" fill="none" stroke="#3d6cb4" stroke-width="14" filter="url(#g)" opacity=".7"/><circle cx="120" cy="120" r="92" fill="none" stroke="#22365a" stroke-width="9"/><path d="M55 185A92 92 0 1 1 185 55" fill="none" stroke="url(#ob)" stroke-width="11" stroke-linecap="round"/>`
        + `<circle cx="120" cy="120" r="58" fill="url(#p)" stroke="#a9c4ec" stroke-width="3"/><circle cx="185" cy="55" r="17" fill="#f7a93b" filter="url(#g)"/><circle cx="185" cy="55" r="15" fill="#ffc873"/>`,
    // Orbit V2: the map and the cover side by side, the round dial floating before them
    orbit2: `<defs>${lin('ob2', '#5f8fd0', '#dbe8fb', 1)}${lin('o2c', '#4a2a9c', '#d0457a', 1)}<clipPath id="c"><rect x="12" y="34" width="216" height="172" rx="34"/></clipPath></defs><g clip-path="url(#c)"><path d="M0 0H117V240H0Z" fill="#14323f"/><path d="M0 84L117 62M0 164L117 142M44 0L62 240" stroke="#3f7f93" stroke-width="6"/><path d="M123 0H240V240H123Z" fill="url(#o2c)"/><circle cx="196" cy="86" r="22" fill="#ffc774"/></g>`
        + `<circle cx="120" cy="120" r="72" fill="#000"/><path d="M120 49A71 71 0 0 0 120 191" fill="none" stroke="#a9c8f5" stroke-width="4"/><path d="M120 49A71 71 0 0 1 120 191" fill="none" stroke="#ffc06a" stroke-width="4"/><circle cx="120" cy="120" r="54" fill="#14233c"/><path d="M91.7 148.3A40 40 0 1 1 158 107" fill="none" stroke="url(#ob2)" stroke-width="11" stroke-linecap="round"/>`,
    // Facet: a blue and a red half, facets inside
    facet: `<path d="M112 34H70L22 112L74 206H112" fill="none" stroke="#aaecff" stroke-width="10" stroke-linejoin="round"/><path d="M128 34H170L218 112L166 206H128" fill="none" stroke="#ff203a" stroke-width="10" stroke-linejoin="round"/><path d="M84 56H112V110H54Z M54 122H112V184H88Z" fill="#0a64c8"/><path d="M156 56H128V110H186Z M186 122H128V184H152Z" fill="#a01426"/>`,
    // the hexagon
    prism: `<defs>${lin('p', '#ff3426', '#ff963c', 1)}</defs><path d="M88 30L30 104L96 210M152 30L210 104L144 210" fill="none" stroke="#fff" stroke-width="10" stroke-linejoin="round"/><path d="M50 104L106 194" fill="none" stroke="url(#p)" stroke-width="13"/><path d="M190 104L134 194" fill="none" stroke="url(#p)" stroke-width="13"/><path d="M50 104L98 42M190 104L142 42" fill="none" stroke="#3a4556" stroke-width="13"/><path d="M120 84L142 146L120 132L98 146Z" fill="#4d9bff"/>`,
    // a yellow rev counter with a red needle at the top end
    tifosi: `<defs>${lin('y', '#ffe600', '#f7b500', 1)}<clipPath id="c"><path d="M40 6H200V178Q200 200 180 208L120 234L60 208Q40 200 40 178Z"/></clipPath></defs><g clip-path="url(#c)"><path d="M0 0H240V240H0Z" fill="url(#y)"/><path d="M40 0H94V34H40Z" fill="#009246"/><path d="M94 0H146V34H94Z" fill="#fff"/><path d="M146 0H200V34H146Z" fill="#ce2b37"/></g><path d="M40 6H200V178Q200 200 180 208L120 234L60 208Q40 200 40 178Z" fill="none" stroke="#111" stroke-width="7"/>`
        // a grand prix car of the fifties, rearing up
        + '<g transform="rotate(17 120 130)"><path d="M50 128Q50 112 74 108L122 103Q126 118 142 118Q154 118 155 100L164 98Q172 104 184 110Q194 118 196 130L186 144H60Q50 140 50 128Z" fill="#111"/><path d="M122 103L130 90L133 103Z" fill="#111"/><circle cx="143" cy="98" r="11" fill="#111"/><path d="M84 122H118" stroke="#fbd000" stroke-width="4" stroke-linecap="round"/>' + [[78, 21], [170, 24]].map(([x, q]) => `<circle cx="${x}" cy="144" r="${q}" fill="#111" stroke="#fbd000" stroke-width="4"/><circle cx="${x}" cy="144" r="${q - 9}" fill="none" stroke="#fbd000" stroke-width="3"/><circle cx="${x}" cy="144" r="4" fill="#fbd000"/>`).join('') + '</g>',
    // the flat engine: pistons that punch away from each other
    boxer: `<defs>${lin('o', '#ffe2a0', '#b9812a', 1)}<clipPath id="c"><path d="M30 14H210V120Q210 190 120 232Q30 190 30 120Z"/></clipPath></defs><g clip-path="url(#c)"><path d="M0 0H240V240H0Z" fill="#c4161c"/>${[0, 1, 2, 3, 4, 5].map((i) => `<path d="M${-90 + i * 66} 240L${50 + i * 66} 40H${78 + i * 66}L${-62 + i * 66} 240Z" fill="#101214" stroke="url(#o)" stroke-width="4"/>`).join('')}<path d="M0 0H240V60H0Z" fill="url(#o)"/><path d="M30 60H210" stroke="#101214" stroke-width="4"/></g>`
        + ['M56 24V50H68Q76 50 76 43Q76 37 69 37H56M69 37Q75 37 75 30Q75 24 68 24H56', 'M88 24H104V50H88Z', 'M115 24L133 50M133 24L115 50', 'M160 24H144V50H160M144 37H157', 'M170 50V24H182Q189 24 189 31Q189 38 182 38H170M180 38L189 50'].map((d) => `<path d="${d}" fill="none" stroke="#101214" stroke-width="5.5"/>`).join('')
        + '<circle cx="120" cy="132" r="50" fill="url(#o)" stroke="#101214" stroke-width="5"/>' + [112, 132, 152].map((y) => `<path d="M86 ${y}H154" stroke="#101214" stroke-width="5"/><rect x="78" y="${y - 7}" width="18" height="14" rx="3" fill="#101214"/><rect x="144" y="${y - 7}" width="18" height="14" rx="3" fill="#101214"/>`).join('') + '<rect x="111" y="98" width="18" height="68" rx="6" fill="#c4161c" stroke="#101214" stroke-width="3"/><path d="M30 14H210V120Q210 190 120 232Q30 190 30 120Z" fill="none" stroke="url(#o)" stroke-width="8"/>',
    grandtourer: `560x190|<defs>${lin('w', '#ffffff', '#aeb6be', 1)}${lin('g', '#2a8a62', '#063523')}</defs>${wings('url(#w)', '#0c1210')}${poly([[280, 6], [352, 40], [352, 116], [280, 178], [208, 116], [208, 40]], 'url(#g)', 'stroke="#f3f5f6" stroke-width="7" stroke-linejoin="round"')}<g transform="translate(194 -3) scale(.76)"><path d="M112 92A34 34 0 1 0 114 146V122H92M126 90H176M151 90V152" fill="none" stroke="#fff" stroke-width="12"/></g>`,
    // one dial and its reflection
    mirror: `560x190|<defs>${chrome}${lin('w', '#ffffff', '#aeb6be', 1)}${lin('s', '#5b6d7e', '#1d262e', 1)}</defs>${wings('url(#w)', '#0c1016')}` + [0, 1].map((r) => `<g transform="${r ? 'translate(560 0) scale(-1 1)' : ''}"><path d="M275 12A78 78 0 0 0 275 168Z" fill="url(#s)" stroke="#f3f5f6" stroke-width="6" stroke-linejoin="round"/>${[110, 145, 180, 215, 250].map((a) => { const q = a * Math.PI / 180, f = (d) => `${(271 + d * Math.cos(q)).toFixed(1)} ${(90 + d * Math.sin(q)).toFixed(1)}`; return `<path d="M${f(52)}L${f(64)}" stroke="#fff" stroke-width="5"/>`; }).join('')}<path d="M268 98L230 60" stroke="#fff" stroke-width="7" stroke-linecap="round"/></g>`).join(''),
    // Cruiser: walnut, a black strip between chrome lines, fanned marks, the red needle
    cruiser: `<defs>${lin('cw', '#8a5230', '#43200e')}${lin('cc', '#ffffff', '#8b939b')}<clipPath id="c"><circle cx="120" cy="120" r="104"/></clipPath></defs><g clip-path="url(#c)"><path d="M0 0H240V240H0Z" fill="url(#cw)"/><path d="M0 34Q120 22 240 36M0 206Q120 218 240 204M0 54Q90 46 240 52M0 190Q150 184 240 190" fill="none" stroke="#2a1207" stroke-opacity=".6" stroke-width="4"/>`
        + `<path d="M0 70H240V170H0Z" fill="#0a0b0d"/><path d="M0 64H240V72H0ZM0 168H240V176H0Z" fill="url(#cc)"/>${[-3, -2, -1, 0, 1, 2, 3].map((i) => { const x = (y) => (120 + i * 30 * (300 - y) / 216).toFixed(1); return `<path d="M${x(84)} 84L${x(108)} 108" stroke="#efeadd" stroke-width="6" stroke-linecap="round"/>`; }).join('')}<path d="M157 84L143 168" stroke="#ff3a2c" stroke-width="8"/></g><circle cx="120" cy="120" r="104" fill="none" stroke="url(#cc)" stroke-width="6"/>`,
    // BMW's own cluster: just two dials
    off: `<g fill="none" stroke="#8a93a0" stroke-width="9" stroke-linecap="round"><path d="M98 164A52 52 0 1 1 98 92"/><path d="M142 164A52 52 0 1 0 142 92"/><path d="M62 128L82 106M178 128L158 106"/></g>`,
};
(async () => {
    const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 620, height: 260 } });
    fs.mkdirSync(OUT, { recursive: true });
    for (const id of Object.keys(LOGOS)) {
        const m = BIG.exec(LOGOS[id]), vw = m ? +m[1] : 240, vh = m ? +m[2] : 240, w = Math.round(vw * K), h = Math.round(vh * K);
        const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${vw} ${vh}">${LOGOS[id].replace(BIG, '')}</svg>`;
        await p.setContent(`<style>*{margin:0}svg{display:block}</style>${svg}`);
        if (process.argv[2]) await p.screenshot({ path: path.join(process.argv[2], id + '.png'), omitBackground: true, clip: { x: 0, y: 0, width: w, height: h } });
        const px = await p.evaluate(async ([s, w, h]) => {
            const i = new Image(); i.src = 'data:image/svg+xml;base64,' + btoa(s); await i.decode();
            const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.drawImage(i, 0, 0, w, h);
            const d = g.getImageData(0, 0, w, h).data; let t = ''; for (let k = 0; k < d.length; k += 8192) t += String.fromCharCode.apply(null, d.subarray(k, k + 8192)); return btoa(t);
        }, [svg, w, h]);
        fs.writeFileSync(path.join(OUT, id + '.json'), JSON.stringify({ w, h, z: zlib.deflateSync(Buffer.from(px, 'base64'), { level: 9 }).toString('base64') }));
    }
    await b.close();
})();
