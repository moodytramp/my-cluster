#!/usr/bin/env node
'use strict';
/**
 * shrink_pictures.js [most] [name...] - makes hud/pictures and hud/previews smaller, so the app takes less room in the car.
 * Every picture is packed again the way it was (PNG's row filters, zlib; shared/pictures.js reads it as before), but a value may
 * end up to `most` (2) of 255 away from its own (1 where it is dark) when that makes the row's differences plainer: smooth light then packs far better.
 * Fully clear and fully solid stay exactly that, and the colour of a fully clear pixel, which nobody sees, is dropped.
 * The menu's previews get the same packing, up to 3 of 255.
 * With 0 every colour stays exactly as it was drawn (how the pictures are now): larger than with 2, still smaller than unpacked.
 * A picture done once says so ("e") and is left alone. Run it after any generator that writes pictures.
 */
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const DIR = path.join(__dirname, '..', 'apps', 'my_cluster', 'hud', 'pictures');

const DARK = 90;
function unpack(p) {
    const row = p.w * p.ch, ch = p.ch, src = zlib.inflateSync(Buffer.from(p.z, 'base64')), out = Buffer.alloc(row * p.h);
    for (let y = 0, s = 0; y < p.h; y++) {
        const f = src[s++], o = y * row;
        for (let i = 0; i < row; i++) {
            const a = i >= ch ? out[o + i - ch] : 0, b = y ? out[o + i - row] : 0, c = y && i >= ch ? out[o + i - row - ch] : 0;
            out[o + i] = src[s++] + guess(f, a, b, c);
        }
    }
    return out;
}
function guess(f, a, b, c) {
    if (f === 0) return 0;
    if (f === 1) return a;
    if (f === 2) return b;
    if (f === 3) return (a + b) >> 1;
    const q = a + b - c, pa = Math.abs(q - a), pb = Math.abs(q - b), pc = Math.abs(q - c);
    return pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
}

/** One row under filter f: its differences into d, what the car will see into r. Returns how costly it looks. */
function rowOf(f, px, o, row, ch, was, most, d, r) {
    let cost = 0, run = 0;
    for (let i = 0; i < row; i++) {
        const v = px[o + i], a = i >= ch ? r[i - ch] : 0, b = was[i], c = i >= ch ? was[i - ch] : 0, g = guess(f, a, b, c), alpha = ch === 4 && (i & 3) === 3;
        let e = v - g;
        if (ch === 4 && !alpha && px[o + (i | 3)] === 0) e = 0;                       // a clear pixel's colour
        else if (!(alpha && (v === 0 || v === 255))) {
            const m = alpha || v < DARK ? 1 : most, step = 2 * m + 1, k = Math.round(e / step) * step;      // dark light shows its steps: 1 there
            if (g + k >= 0 && g + k <= 255 && Math.abs(k - e) <= m && !(alpha && (g + k === 0 || g + k === 255))) e = k;
        }
        r[i] = g + e; d[i] = e & 255;
        if (e) { cost += 3 + Math.log2(1 + Math.abs(e)) * 2; run = 0; } else if (++run < 4) cost += .7;
    }
    return cost;
}
function pack(px, w, h, ch, most) {
    const row = w * ch; let best = null;
    for (const set of [[1, 2, 3, 4], [2], [1], [4], [1, 2]]) {
        const out = Buffer.alloc((row + 1) * h); let was = Buffer.alloc(row), s = 0;
        for (let y = 0; y < h; y++) {
            let top = null;
            for (const f of set) { const d = Buffer.alloc(row), r = Buffer.alloc(row), cost = rowOf(f, px, y * row, row, ch, was, most, d, r); if (!top || cost < top.cost) top = { cost, f, d, r }; }
            out[s] = top.f; top.d.copy(out, s + 1); s += row + 1; was = top.r;
        }
        const z = zlib.deflateSync(out, { level: 9, memLevel: 9 }); if (!best || z.length < best.length) best = z;
    }
    return best;
}

if (require.main === module) {
    const args = process.argv.slice(2), most = /^\d+$/.test(args[0]) ? +args.shift() : 2; let was = 0, now = 0, n = 0;
    for (const file of fs.readdirSync(DIR)) {
        if (args.length && !args.some((a) => file.startsWith(a))) continue;
        const p = JSON.parse(fs.readFileSync(path.join(DIR, file))); if (!p.z || p.e !== undefined) continue;
        const px = unpack(p), z = pack(px, p.w, p.h, p.ch, most).toString('base64'); was += p.z.length; n++;
        if (z.length < p.z.length) { now += z.length; if (!process.env.DRY) fs.writeFileSync(path.join(DIR, file), JSON.stringify({ w: p.w, h: p.h, ch: p.ch, z, e: most })); } else now += p.z.length;
    }
    const PRE = path.join(DIR, '..', 'previews');
    for (const file of fs.readdirSync(PRE)) {
        if (args.length && !args.some((a) => file.startsWith(a))) continue;
        const q = JSON.parse(fs.readFileSync(path.join(PRE, file))); let did = 0;
        for (const size of Object.keys(q)) {
            const p = q[size]; if (!p.z || p.ch) continue;
            let px = zlib.inflateSync(Buffer.from(p.z, 'base64')), ch = 4, solid = true;
            for (let i = 3; i < px.length; i += 4) if (px[i] !== 255) { solid = false; break; }
            if (solid) { const t = Buffer.alloc(px.length / 4 * 3); for (let i = 0, o = 0; i < px.length; i += 4) { t[o++] = px[i]; t[o++] = px[i + 1]; t[o++] = px[i + 2]; } px = t; ch = 3; }
            const near = most && 3, z = pack(px, p.w, p.h, ch, near).toString('base64'); was += p.z.length; now += z.length; n++; did = 1; q[size] = { w: p.w, h: p.h, ch, z, e: near };
        }
        if (did && !process.env.DRY) fs.writeFileSync(path.join(PRE, file), JSON.stringify(q));
    }
    console.log(n + ' pictures: ' + Math.round(was / 1024) + ' KiB, now ' + Math.round(now / 1024) + ' KiB');
}
module.exports = { unpack, pack };
