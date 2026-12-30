'use strict';
/**
 * pictures.js - the ready-made pictures of the "picture" widgets (dial faces; tools/gen_dials.py makes them):
 * hud/pictures/<name>_<theme>.json, or <name>.json when it is the same in every colour. Each is
 * { w, h, ch (3 RGB, 4 RGBA), z }: z is base64 of the PNG way of packing pixels (a filter byte per row, zlib).
 * Kept only as long as it takes to send it: a rebuild reads it again. Plain Node 8 (the car's 8.16.2).
 */
const zlib = require('zlib');
const data = require('./hud_data');

function read(w, theme) {
    let p = data.json('pictures/' + w.picture + '_' + theme + '.json');
    if (!p || !p.z) p = data.json('pictures/' + w.picture + '.json');
    if (!p || !p.z) throw new Error('picture "' + w.picture + '" is missing from hud/pictures');
    return p;
}

/** The picture's pixels as straight RGBA: { w, h, rgba }. A widget packed in a sheet needs them w x h exactly. */
function load(w, theme) {
    const p = read(w, theme);
    if (!w.own && (p.w !== w.w || p.h !== w.h)) throw new Error('picture "' + w.picture + '" is ' + p.w + 'x' + p.h + ', its widget ' + w.w + 'x' + w.h);
    return unpack(p, 'picture "' + w.picture + '"');
}

/** The pixels of { w, h, ch, z } as straight RGBA. */
function unpack(p, what) {
    const ch = p.ch, row = p.w * ch;
    const src = zlib.inflateSync(Buffer.from(p.z, 'base64'));
    if (src.length !== (row + 1) * p.h) throw new Error(what + ': wrong size');
    const out = Buffer.alloc(p.w * p.h * 4, 255);
    let was = Buffer.alloc(row), now = Buffer.alloc(row), s = 0, o = 0;
    for (let y = 0; y < p.h; y++) {
        const f = src[s++];
        for (let i = 0; i < row; i++) {
            const a = i >= ch ? now[i - ch] : 0, b = was[i], c = i >= ch ? was[i - ch] : 0;
            let k = 0;
            if (f === 1) k = a;
            else if (f === 2) k = b;
            else if (f === 3) k = (a + b) >> 1;
            else if (f === 4) {
                const q = a + b - c, pa = Math.abs(q - a), pb = Math.abs(q - b), pc = Math.abs(q - c);
                k = pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
            }
            now[i] = (src[s++] + k) & 255;
        }
        for (let i = 0; i < row; i += ch, o += 4) {
            out[o] = now[i]; out[o + 1] = now[i + 1]; out[o + 2] = now[i + 2];
            if (ch === 4) out[o + 3] = now[i + 3];
        }
        const t = was; was = now; now = t;
    }
    return { w: p.w, h: p.h, rgba: out };
}

/** The image layer's own size for an "own" picture (smaller than its widget: stretched, smoothly). */
function layer(w, theme) {
    const p = read(w, theme);
    return { iw: p.w, ih: p.h, sampling: p.w === w.w && p.h === w.h ? 'nearest' : 'bilinear' };
}

module.exports = { load, layer, unpack };
