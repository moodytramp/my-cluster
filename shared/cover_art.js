'use strict';
/**
 * cover_art.js - the album cover of the song playing, for the "cover" widget (Halo V2). Two sources, read only:
 *  - HmiMediaState.coverArt: the head unit's own, for whatever plays, in pieces (cover_chunks.js);
 *  - MediaPlayer, one instance per source (Bluetooth, CarPlay, Android Auto, USB): the cover as a file. Subscribed
 *    with the first cover widget only. It also names the song, for when HmiMediaState doesn't.
 * Which cover belongs to the song showing: one that came with it (its track id, or up to EARLY_MS before its title),
 * or the file of the player that plays a song of that title. Until it is there the last one stays, HOLD_MS at most.
 * The reading of MediaPlayer's fields and the car's stand-in picture are from Afterglow by cauliflowermossgrape
 * (players.js, media.js; MIT, NOTICE). The log gets sizes and error codes, never titles.
 */
const crypto = require('crypto');
const { CoverAssembler } = require('./cover_chunks');
const { decodeSteps, run } = require('./cover_decode');

const MP = 'de.bmw.infotainment.entertainment.mediaplayer.MediaPlayer';
const PLAYERS = ['ExternalDeviceBtA', 'ExternalDeviceBtB', 'CarPlayMedia', 'AndroidAutoProjected', 'ExternalDeviceUsbFrontA'];
const MAX_BYTES = 2 * 1024 * 1024;
const EARLY_MS = 3000, HOLD_MS = 6000;
// a new song's file may still hold the last song's picture for ~2 s: read again
const READ_AT = [0, 2500, 5500];
const DECODED_MS = 3000;
const NO_VALUE = 0xFFFFFFF0;
// the car's own "no picture yet" (a grey square), written into the file for 1-3 s at a song change
const STAND_IN = { bytes: 11800, sha1: 'e93b171d8c10e5a3e4b38e3f9e925f367af257d9' };
const KEY = { 0: 'ITEM_ID', 3: 'TITLE', 5: 'ARTIST', 7: 'ALBUM', 9: 'ALBUM_ARTIST', 17: 'COVER_FILE' };
const STATE = { 1: 'PLAY', 2: 'STOP', 3: 'PAUSE', 4: 'PLAY', 5: 'PLAY' };

const sha1 = (b) => crypto.createHash('sha1').update(b).digest('hex');
const str = (x) => (typeof x === 'string' ? x.replace(/\0/g, '').trim() : '');
const plain = (x) => str(x).toLowerCase().replace(/\s+/g, ' ');

function keyName(k) {
    if (typeof k === 'number' || /^\d+$/.test(String(k))) return KEY[Number(k)] || null;
    return typeof k === 'string' ? k.trim().toUpperCase().replace(/^.*[.:]/, '') : null;
}
function valueOf(v) {
    if (typeof v === 'string' || typeof v === 'number') return v;
    if (!v || typeof v !== 'object') return null;
    if (typeof v.stringValue === 'string' && v.stringValue !== '') return v.stringValue;
    if (typeof v.numeric === 'number') return v.numeric;
    if (v.id !== undefined && v.id !== null) return Buffer.isBuffer(v.id) ? v.id.toString('hex') : String(v.id);
    return v.value === undefined ? null : valueOf(v.value);
}
/** currentItemMetadata ([{ key, value }]) -> { title, artist, album, item, file } or null */
function parseItems(v) {
    if (!Array.isArray(v)) return null;
    const o = {};
    v.forEach((x) => {
        if (!x || typeof x !== 'object') return;
        const k = keyName(x.key !== undefined ? x.key : x.type), val = k ? valueOf(x.value) : null;
        if (val !== null && val !== '' && o[k] === undefined) o[k] = val;
    });
    return { title: str(o.TITLE), artist: str(o.ARTIST) || str(o.ALBUM_ARTIST), album: str(o.ALBUM), item: o.ITEM_ID === undefined ? '' : String(o.ITEM_ID), file: str(o.COVER_FILE) };
}
/** playerState (a number or 'PLAYER_STATE_PLAY') -> 'PLAY' | 'PAUSE' | 'STOP' | '' */
function parseState(v) {
    if (typeof v === 'number' || /^\d+$/.test(String(v))) return STATE[Number(v)] || '';
    const m = /(PLAY|PAUSE|STOP|FORWARD|BACKWARD)$/.exec(String(v || '').trim().toUpperCase());
    return !m ? '' : /WARD$/.test(m[1]) ? 'PLAY' : m[1];
}

/** The same song by two of the car's names for it: one may be cut short or carry more ("Song", "Song (feat. X)"). */
function alike(a, b) {
    const n = (x) => str(x).toLowerCase().replace(/[\s.,;:!?'"()\[\]&/+-]+/g, '');
    const x = n(a), y = n(b);
    return !!x && !!y && (x === y || (x.length >= 4 && y.indexOf(x) === 0) || (y.length >= 4 && x.indexOf(y) === 0));
}

/** The rounded box's (n x m) coverage at a pixel, 0..1. */
function corner(x, y, n, m, r) {
    const dx = Math.max(r - x - 0.5, x + 0.5 - (n - r), 0), dy = Math.max(r - y - 0.5, y + 0.5 - (m - r), 0);
    return Math.max(0, Math.min(1, r + 0.5 - Math.hypot(dx, dy)));
}

/** The middle of a picture, cut to fill n x m, as straight RGBA with round corners: averaged down, or smoothed up. */
function* fitSteps(im, n, m, r) {
    const k = Math.min(im.w / n, im.h / m), x0 = (im.w - k * n) / 2, y0 = (im.h - k * m) / 2;
    const spans = (o0, max, n) => {
        const list = [];
        for (let i = 0; i < n; i++) {
            const a = k > 1 ? o0 + i * k : o0 + (i + 0.5) * k - 0.5, b = k > 1 ? a + k : a + 1, s = [];
            for (let p = Math.floor(a); p < b; p++) {
                const w = k > 1 ? Math.min(b, p + 1) - Math.max(a, p) : p === Math.floor(a) ? 1 - (a - p) : a - Math.floor(a);
                if (w > 1e-6) s.push([Math.max(0, Math.min(max - 1, p)), w]);
            }
            list.push(s);
        }
        return list;
    };
    const xs = spans(x0, im.w, n), ys = spans(y0, im.h, m), d = im.data, out = Buffer.alloc(n * m * 4);
    for (let y = 0, o = 0; y < m; y++) {
        for (let x = 0; x < n; x++, o += 4) {
            let R = 0, G = 0, B = 0, W = 0;
            for (let j = 0; j < ys[y].length; j++) {
                const row = ys[y][j][0] * im.w, wy = ys[y][j][1];
                for (let i = 0; i < xs[x].length; i++) {
                    const p = (row + xs[x][i][0]) * 4, w = wy * xs[x][i][1];
                    R += d[p] * w; G += d[p + 1] * w; B += d[p + 2] * w; W += w;
                }
            }
            out[o] = Math.round(R / W); out[o + 1] = Math.round(G / W); out[o + 2] = Math.round(B / W);
            out[o + 3] = r ? Math.round(255 * corner(x, y, n, m, r)) : 255;
        }
        if (y % 8 === 7) yield;
    }
    return out;
}

/** What shows without a cover: a rounded tile with two joined notes on it. */
function placeholder(n, r, tile, ink) {
    const out = Buffer.alloc(n * n * 4);
    const seg = (px, py, ax, ay, bx, by) => {
        const vx = bx - ax, vy = by - ay, h = Math.max(0, Math.min(1, ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)));
        return Math.hypot(px - ax - vx * h, py - ay - vy * h);
    };
    const head = (x, y, cx, cy) => { const u = (x - cx) * 0.94 - (y - cy) * 0.34, v = (x - cx) * 0.34 + (y - cy) * 0.94; return (Math.hypot(u / 1.3, v) - 0.05) * 1.1; };
    for (let y = 0, o = 0; y < n; y++) {
        for (let x = 0; x < n; x++, o += 4) {
            const u = (x + 0.5) / n, v = (y + 0.5) / n;
            const d = Math.min(seg(u, v, 0.43, 0.37, 0.43, 0.645) - 0.0125, seg(u, v, 0.64, 0.325, 0.64, 0.60) - 0.0125,
                seg(u, v, 0.43, 0.375, 0.64, 0.33) - 0.0175, seg(u, v, 0.43, 0.395, 0.64, 0.35) - 0.0175, head(u, v, 0.378, 0.645), head(u, v, 0.588, 0.60));
            const a = Math.max(0, Math.min(1, 0.5 - d * n));
            for (let c = 0; c < 3; c++) out[o + c] = Math.round(tile[c] + (ink[c] - tile[c]) * a);
            out[o + 3] = Math.round(255 * corner(x, y, n, n, r));
        }
    }
    return out;
}

/** The cover px (null: none, the tile's colour) in a mask's shape: alpha the shape, red how bright the cover is, green the tile. */
function masked(px, mask, tile) {
    const out = Buffer.alloc(mask.length);
    for (let o = 0; o < mask.length; o += 4) {
        for (let c = 0; c < 3; c++) out[o + c] = Math.round(px ? px[o + c] * mask[o] / 255 : tile[c] * mask[o + 1] / 255);
        out[o + 3] = mask[o + 3];
    }
    return out;
}

class CoverArt {
    /** o: { signals, log, text (folds a title as the page shows it), fs, now } */
    constructor(o) {
        this.signals = o.signals || null; this.log = o.log; this.text = o.text || str;
        this.fs = o.fs || require('fs'); this.now = o.now || Date.now;
        this.asm = new CoverAssembler({ maxBytes: MAX_BYTES });
        this.hmi = null;            // { id, bytes, track, at }
        this.file = null;           // { id, bytes, tkey }
        this.song = { key: '', title: '', album: '', track: null, fresh: false, at: -1e9 };
        this.players = {};          // instance -> { meta, state, playAt, elapsed, total, at, moved }
        this.reading = null;        // { tkey, was, album, timers }
        this.shown = {};            // size -> { id, px }: the cover as each widget shows it
        this.decoded = null;        // { id, im, timer }: the last one decoded, kept DECODED_MS for the other widgets
        this.title = ''; this.titleAt = -1e9;      // what image() was last asked for
        this.busy = ''; this.bad = {};
        this.subs = null; this.logged = 0;
        this.fileErr = ''; this.badWhy = '';       // for info(): why the file wasn't read, the picture not usable
    }

    _note(m) { if (this.logged++ < 12) this.log.info('cover: ' + m); }

    /** HmiMediaState.coverArt */
    onHmi(v) {
        const r = this.asm.push(v);
        if (!r) return;
        if (r.none) { this.hmi = null; this._note('the head unit has none'); return; }
        if (r.tooBig) { this.hmi = null; this._note('too big'); return; }
        if (this._standIn(r.bytes)) return;
        this._note(r.bytes.length + ' bytes from the head unit');
        this.hmi = { id: sha1(r.bytes), bytes: r.bytes, track: v.trackId === undefined ? null : v.trackId, at: this.now() };
    }

    _standIn(b) { return b.length === STAND_IN.bytes && sha1(b) === STAND_IN.sha1; }

    /** The song showing (hud.js, on each metadata value). */
    setSong(title, artist, album, track) {
        const s = this.song, key = title + '\u0001' + artist, t = track === undefined ? null : track;
        if (key === s.key) { s.track = t; if (album) s.album = album; return; }
        // the artist came after the title: still the same song, and so is a cover that came with it
        if (title && title === s.title && (!artist || !s.artist)) { s.key = key; s.artist = artist || s.artist; s.track = t; if (album) s.album = album; return; }
        const same = !!(album && album === s.album && artist === s.artist);
        this.song = { key, title, artist, album, track: t, fresh: t !== null && t !== s.track, at: this.now(), same };
        this._files();
    }

    /** Subscribe the players: once, with the first cover widget. */
    start() {
        if (this.subs || !this.signals || !this.signals.watch) return;
        this.subs = [];
        PLAYERS.reduce((p, inst) => p.then(() => {
            if (!this.subs) return null;
            const on = (f) => (v) => { try { f(v); } catch (e) { this._note('player value: ' + (e && e.name)); } };
            const s = this.players[inst] = { meta: null, state: '', playAt: 0, elapsed: 0, total: 0, at: 0, moved: 0 };
            return Promise.resolve(this.signals.watch(MP, inst, {
                currentItemMetadata: on((v) => { const m = parseItems(v); if (m) { s.meta = m; this._files(); } }),
                currentItemTime: on((v) => {
                    const e = Number(v && v.elapsed), t = Number(v && v.total);
                    if (!(e >= 0 && e < NO_VALUE && t > 0 && t < NO_VALUE)) { s.total = 0; return; }
                    s.at = this.now();
                    if (e / 1000 !== s.elapsed) s.moved = s.at;
                    s.elapsed = e / 1000; s.total = t / 1000;
                }),
                playerState: on((v) => { s.state = parseState(v); if (s.state === 'PLAY') s.playAt = this.now(); this._files(); }),
            }, this.log)).then((sub) => {
                if (this.subs) this.subs.push(sub); else if (sub && sub.shutdown) sub.shutdown();
            });
        }).catch((e) => this._note('player ' + inst + ': ' + (e && e.name))), Promise.resolve());
    }

    stop() {
        (this.subs || []).forEach((s) => { try { if (s && s.shutdown) Promise.resolve(s.shutdown()).catch(() => {}); } catch (e) { /* gone */ } });
        this.subs = null;
        if (this.reading) this.reading.timers.forEach(clearTimeout);
        this.reading = null;
    }

    /** The player that plays (the latest to start), or null. */
    _playing() {
        return Object.keys(this.players).map((i) => this.players[i]).filter((s) => s.meta && s.meta.title && s.state === 'PLAY')
            .reduce((a, s) => (!a || s.playAt > a.playAt ? s : a), null);
    }

    /** Whose cover file to read: the player that plays; a car that doesn't say so: the one with the song showing. */
    _source() {
        const all = Object.keys(this.players).map((i) => this.players[i]).filter((s) => s.meta && s.meta.title);
        return this._playing() || all.find((s) => alike(this.text(s.meta.title), this.song.title)) || null;
    }

    /** The playing player's song as hud.js keeps it: { title, artist, elapsed, total, at, moved }, or null. */
    playing() {
        const s = this._playing();
        return s ? { title: this.text(s.meta.title), artist: this.text(s.meta.artist), elapsed: s.elapsed, total: s.total, at: s.at, moved: s.moved } : null;
    }

    /** Read the playing song's cover file, again as READ_AT says. */
    _files() {
        const s = this._source();
        if (!s || !s.meta.file || s.meta.file.charAt(0) !== '/') return;
        const m = s.meta, tkey = [m.title, m.artist, m.item, m.file].join('\u0001'), was = this.reading;
        if (was && was.tkey === tkey) return;
        if (was) was.timers.forEach(clearTimeout);
        const job = this.reading = { tkey, album: m.album, title: this.text(m.title), was: this.file ? this.file.id : '', timers: [] };
        const sameAlbum = !!(was && m.album && was.album === m.album);
        const done = (code) => { this.fileErr = code || ''; if (code) this._note('file not read (' + code + ')'); };
        READ_AT.forEach((ms, i) => {
            const h = setTimeout(() => this.fs.stat(m.file, (e, st) => {
                if (this.reading !== job) return;
                if (e || !st.isFile() || !st.size || st.size > MAX_BYTES) { done(e ? e.code : 'size'); return; }
                this.fs.readFile(m.file, (e2, bytes) => {
                    if (this.reading !== job) return;
                    if (e2 || !bytes.length) { done(e2 ? e2.code : 'empty'); return; }
                    if (this._standIn(bytes)) return;
                    const id = sha1(bytes);
                    if (id === job.was && !sameAlbum && i < READ_AT.length - 1) return;      // maybe still the last song's
                    if (!this.file || this.file.id !== id) this._note(bytes.length + ' bytes from the player');
                    done('');
                    this.file = { id, bytes, title: job.title };
                });
            }), ms);
            if (h.unref) h.unref();
            job.timers.push(h);
        });
    }

    /** The cover of the song named title: { id, bytes }, null: none, undefined: may still come (keep the last). */
    _pick(title) {
        if (!title) return null;
        const h = this.hmi, s = this.song, f = this.file, mine = plain(s.title) === plain(title);
        if (h && mine) {
            const known = h.track !== null && s.track !== null && s.fresh;
            if (known ? h.track === s.track || h.at >= s.at : h.at >= s.at - EARLY_MS) return h;
        }
        if (f && alike(f.title, title)) return f;
        if (h && mine && s.same) return h;                                                    // the same album's
        return this.now() - this.titleAt < HOLD_MS ? undefined : null;
    }

    /** One line for the settings page: where the cover comes from, or what is missing. No titles. */
    info() {
        if (!this.subs) return 'Album cover: pick a theme with music to check it';
        const name = Object.keys(this.players).filter((i) => this.players[i].meta && this.players[i].meta.title);
        const src = this._source(), who = src ? name.find((i) => this.players[i] === src) : '';
        const c = this.title ? this._pick(this.title) : null, a = this.asm;
        const kb = (b) => Math.round(b / 1024) + ' KB';
        if (c) return 'Album cover: ' + (this.bad[c.id] ? 'came, but can\'t be read (' + this.badWhy + ')' : (c === this.hmi ? 'from the head unit' : 'from ' + (who || 'the player')) + ', ' + kb(c.bytes.length));
        const hmi = a.total && !a.done ? 'head unit sent ' + kb(a.filled) + ' of ' + kb(a.total) : this.hmi ? 'head unit has another song\'s' : 'head unit sends none';
        const file = !src ? (name.length ? 'no player plays this song' : 'no player has a song') : !src.meta.file ? who + ' names no picture' : this.fileErr ? who + '\'s can\'t be opened (' + this.fileErr + ')' : who + '\'s is on its way';
        return 'No album cover: ' + (this.title || this.song.title ? '' : 'no song title; ') + hmi + ', ' + file;
    }

    /** The cover for the song named title, n x m with corners r: { id, px } or null. Decodes in the background. */
    image(title, n, m, r) {
        if (title !== this.title) { this.title = title; this.titleAt = this.now(); }
        const c = this._pick(title), size = [n, m, r].join(':');
        if (c === null) return null;
        const last = this.shown[size] || null;
        if (c === undefined || (last && last.id === c.id)) return last;
        if (this.bad[c.id]) return null;
        if (!this.busy) {
            this.busy = c.id;
            const t0 = this.now();
            const have = this.decoded && this.decoded.id === c.id ? this.decoded.im : null;
            (have ? Promise.resolve(have) : run(decodeSteps(c.bytes), 6)).then((im) => {
                if (!have) {
                    if (this.decoded) clearTimeout(this.decoded.timer);
                    const timer = setTimeout(() => { this.decoded = null; }, DECODED_MS);
                    if (timer.unref) timer.unref();
                    this.decoded = { id: c.id, im, timer };
                }
                return run(fitSteps(im, n, m, r), 6).then((px) => {
                    this.shown[size] = { id: c.id, px };
                    this._note(im.w + 'x' + im.h + ' ready in ' + (this.now() - t0) + ' ms');
                });
            }).catch((e) => { this.bad = { [c.id]: true }; this.badWhy = (e && e.kind) || (e && e.name) || ''; this._note('not usable (' + ((e && e.kind) || (e && e.name)) + ')'); }).then(() => { this.busy = ''; });
        }
        return last;
    }
}

module.exports = { CoverArt, MP, placeholder, masked, alike, parseItems, parseState, fitSteps };
