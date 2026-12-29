'use strict';
/**
 * The emblems the home-screen widget shows, one per theme: original drawings (no car maker's badge), written as SVG here
 * and packed into apps/my_cluster/hud/logos/<theme>.json ({ w, h, z: deflated RGBA rows }, as hud/previews).
 *   node tools/make_logos.js [folder for a PNG of each]      (needs Playwright with Chromium)
 */
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const { chromium } = require('playwright');
const N = 260;                          // px, for the widget's picture of 768 x 512
const OUT = path.join(__dirname, '..', 'apps', 'my_cluster', 'hud', 'logos');
const P = (r, a) => [120 + r * Math.cos(a * Math.PI / 180), 120 + r * Math.sin(a * Math.PI / 180)].map((v) => v.toFixed(2)).join(' ');
const arc = (r, a, b) => `M${P(r, a)}A${r} ${r} 0 ${Math.abs(b - a) > 180 ? 1 : 0} ${b > a ? 1 : 0} ${P(r, b)}`;
const ticks = (r0, r1, a, b, n, c, w) => Array.from({ length: n }, (_, i) => a + (b - a) * i / (n - 1)).map((q) => `<path d="M${P(r0, q)}L${P(r1, q)}" stroke="${c}" stroke-width="${w}"/>`).join('');
const lin = (id, a, b, v) => `<linearGradient id="${id}" x1="0" y1="0" x2="${v ? 0 : 1}" y2="${v ? 1 : 0}"><stop stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;
const chrome = '<linearGradient id="m" x1="0" y1="0" x2=".6" y2="1"><stop stop-color="#fff"/><stop offset=".45" stop-color="#9aa2aa"/><stop offset=".55" stop-color="#5c636b"/><stop offset="1" stop-color="#d5dade"/></linearGradient>';
const mirror = (g) => g + `<g transform="translate(240 0) scale(-1 1)">${g}</g>`;
const disc = (fill, r) => `<circle cx="120" cy="120" r="${r || 106}" fill="${fill}" stroke="url(#m)" stroke-width="7"/>`;
const LOGOS = {
    // two blades, back to back, with three cuts of colour between them
    blades: `<defs>${lin('r', '#ff4a32', '#7d0a08', 1)}</defs>` + mirror('<path d="M96 14L44 104Q38 116 43 128L84 226H108L72 128Q68 117 74 106L112 14Z" fill="url(#r)"/><path d="M96 14L44 104Q38 116 43 128L84 226" fill="none" stroke="#fff" stroke-width="7" stroke-linejoin="round"/>')
        + '<path d="M112 84L126 84L112 156L98 156Z" fill="#fff"/><path d="M134 84L148 84L134 156L120 156Z" fill="#ff3b28"/>',
    halo: `<defs>${lin('b', '#3f8cff', '#dff0ff')}<filter id="g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="9"/></filter></defs>`
        + `<path d="M20 128A118 118 0 0 1 220 128" fill="none" stroke="#3f8cff" stroke-width="16" filter="url(#g)" opacity=".8"/><path d="M20 128A118 118 0 0 1 220 128" fill="none" stroke="url(#b)" stroke-width="13" stroke-linecap="round"/><circle cx="120" cy="138" r="15" fill="#fff"/><path d="M72 180H168" stroke="#8a93a0" stroke-width="8" stroke-linecap="round"/>`,
    aura: `<defs>${lin('a', '#7a5cff', '#5fe0ff')}<radialGradient id="c"><stop stop-color="#8f7bff" stop-opacity=".75"/><stop offset="1" stop-color="#2a3cff" stop-opacity="0"/></radialGradient></defs><circle cx="120" cy="120" r="88" fill="url(#c)"/><path d="${arc(96, 130, 410)}" fill="none" stroke="url(#a)" stroke-width="19" stroke-linecap="round"/><circle cx="120" cy="120" r="24" fill="#fff"/>`,
    dualglass: `<defs>${lin('a', '#6f6bff', '#a9a6ff', 1)}${lin('b', '#5fd0ff', '#2a7bd8', 1)}</defs><circle cx="82" cy="120" r="68" fill="url(#a)" fill-opacity=".55" stroke="#c9c7ff" stroke-width="5"/><circle cx="158" cy="120" r="68" fill="url(#b)" fill-opacity=".55" stroke="#c5ecff" stroke-width="5"/><path d="M120 64A68 68 0 0 1 120 176A68 68 0 0 1 120 64Z" fill="#fff" fill-opacity=".85"/>`,
    meridian: `<g fill="none" stroke="#a7b0bb" stroke-width="6"><circle cx="120" cy="120" r="100"/><ellipse cx="120" cy="120" rx="48" ry="100"/><path d="M20 120H220M34 70H206M34 170H206"/></g><path d="M120 62L164 172L120 148L76 172Z" fill="#4d9bff" stroke="#0c0d0f" stroke-width="9" stroke-linejoin="round" paint-order="stroke"/>`,
    // half dials cut from straight lines that meet in a point
    vertex: `<defs>${lin('r', '#ff3a2c', '#5a0706', 1)}</defs>` + mirror('<path d="M108 24H66L20 92L108 220V172L58 92L82 58H108Z" fill="url(#r)"/><path d="M108 24H66L20 92L108 220" fill="none" stroke="#fff" stroke-width="7" stroke-linejoin="round"/>') + '<path d="M120 84L136 108L120 132L104 108Z" fill="#fff"/>',
    // a yellow rev counter with a red needle at the top end
    tifosi: `<defs>${chrome}${lin('y', '#ffe14a', '#f0a800', 1)}</defs>${disc('url(#y)')}${ticks(76, 94, 150, 390, 7, '#17130a', 8)}<path d="${arc(85, 350, 390)}" fill="none" stroke="#d8160f" stroke-width="18"/><path d="M112 130L186 62L128 138Z" fill="#d8160f"/><circle cx="120" cy="134" r="19" fill="#17130a"/><path d="M84 178H107V190H84Z" fill="#009246"/><path d="M108 178H132V190H108Z" fill="#fff"/><path d="M133 178H156V190H133Z" fill="#ce2b37"/>`,
    // the flat engine: pistons that punch away from each other
    boxer: `<defs>${chrome}${lin('k', '#23272c', '#08090a', 1)}${lin('o', '#ffd98a', '#c0862a', 1)}</defs>${disc('url(#k)')}`
        + [84, 120, 156].map((y) => `<path d="M58 ${y}H182" stroke="#8b929a" stroke-width="7"/><rect x="38" y="${y - 14}" width="34" height="28" rx="5" fill="url(#o)"/><rect x="168" y="${y - 14}" width="34" height="28" rx="5" fill="url(#o)"/>`).join('') + '<rect x="104" y="58" width="32" height="124" rx="10" fill="#e02a1c"/><circle cx="120" cy="84" r="7" fill="#fff"/><circle cx="120" cy="120" r="7" fill="#fff"/><circle cx="120" cy="156" r="7" fill="#fff"/>',
    grandtourer: `<defs>${chrome}${lin('g', '#1c6a4d', '#06241a', 1)}</defs>${disc('url(#g)')}<circle cx="120" cy="120" r="88" fill="none" stroke="#d9c48a" stroke-width="3"/>${ticks(72, 84, 0, 330, 12, '#d9c48a', 5)}<path d="M112 92A34 34 0 1 0 114 146V122H92M126 90H176M151 90V152" transform="translate(120 120) scale(.84) translate(-117 -120)" fill="none" stroke="#f4efdf" stroke-width="13"/>`,
    // one dial and its reflection
    mirror: `<defs>${chrome}${lin('s', '#7f8b96', '#2e353c', 1)}</defs>` + mirror(`<path d="M112 28A92 92 0 0 0 112 212Z" fill="url(#s)" stroke="url(#m)" stroke-width="7" stroke-linejoin="round"/>${[100, 130, 160, 190, 220, 250].map((a) => { const q = a * Math.PI / 180, f = (r) => `${(106 + r * Math.cos(q)).toFixed(1)} ${(120 + r * Math.sin(q)).toFixed(1)}`; return `<path d="M${f(60)}L${f(76)}" stroke="#fff" stroke-width="6"/>`; }).join('')}<path d="M104 128L52 84" stroke="#fff" stroke-width="8" stroke-linecap="round"/>`),
    strip: `<defs><clipPath id="c"><circle cx="120" cy="120" r="104"/></clipPath></defs><g clip-path="url(#c)"><path d="M0 0H240V240H0Z" fill="#efe0bd"/><path d="M0 96H240V124H0Z" fill="#f2b134"/><path d="M0 124H240V152H0Z" fill="#ec7a24"/><path d="M0 152H240V180H0Z" fill="#c2401f"/><path d="M0 180H240V240H0Z" fill="#5b2a1c"/>${[52, 86, 120, 154, 188].map((x, i) => `<path d="M${x} 48V${i % 2 ? 70 : 82}" stroke="#2a2320" stroke-width="7"/>`).join('')}<path d="M138 30L146 214" stroke="#17120f" stroke-width="9"/></g><circle cx="120" cy="120" r="104" fill="none" stroke="#2a2320" stroke-width="3"/>`,
    // BMW's own cluster: just two dials
    off: `<g fill="none" stroke="#8a93a0" stroke-width="9" stroke-linecap="round"><path d="M98 164A52 52 0 1 1 98 92"/><path d="M142 164A52 52 0 1 0 142 92"/><path d="M62 128L82 106M178 128L158 106"/></g>`,
};
(async () => {
    const b = await chromium.launch(), p = await b.newPage({ viewport: { width: N, height: N } });
    fs.mkdirSync(OUT, { recursive: true });
    for (const id of Object.keys(LOGOS)) {
        const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${N}" height="${N}" viewBox="0 0 240 240">${LOGOS[id]}</svg>`;
        await p.setContent(`<style>*{margin:0}svg{display:block}</style>${svg}`);
        if (process.argv[2]) await p.screenshot({ path: path.join(process.argv[2], id + '.png'), omitBackground: true });
        const px = await p.evaluate(async ([s, n]) => {
            const i = new Image(); i.src = 'data:image/svg+xml;base64,' + btoa(s); await i.decode();
            const c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); g.drawImage(i, 0, 0, n, n);
            const d = g.getImageData(0, 0, n, n).data; let t = ''; for (let k = 0; k < d.length; k += 8192) t += String.fromCharCode.apply(null, d.subarray(k, k + 8192)); return btoa(t);
        }, [svg, N]);
        fs.writeFileSync(path.join(OUT, id + '.json'), JSON.stringify({ w: N, h: N, z: zlib.deflateSync(Buffer.from(px, 'base64'), { level: 9 }).toString('base64') }));
    }
    await b.close();
})();
