'use strict';
/** Renders SVG files to PNGs of the same name beside them, see-through where nothing is drawn: node tools/svg_png.js a.svg ... (needs Playwright with Chromium) */
const fs = require('fs');
const { chromium } = require('playwright');
(async () => {
    const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 720 } });
    for (const f of process.argv.slice(2)) {
        const s = fs.readFileSync(f, 'utf8'), m = /width="(\d+)" height="(\d+)"/.exec(s);
        await p.setContent(`<style>*{margin:0}svg{display:block}</style>${s}`);
        await p.screenshot({ path: f.replace(/svg$/, 'png'), omitBackground: true, clip: { x: 0, y: 0, width: +m[1], height: +m[2] } });
    }
    await b.close();
})();
