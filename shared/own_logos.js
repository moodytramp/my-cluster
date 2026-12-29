'use strict';
/**
 * own_logos.js - emblems of the owner's own for the home-screen widget (widget.js), in place of the app's. A USB stick
 * with a folder my-cluster-logos holding <theme>.json (as hud/logos: { w, h, z }) is copied into <data>/logos once each
 * time it is plugged in; the files stay in the car, the stick can go. A file that can't be drawn is left out.
 */
const fs = require('fs'), path = require('path'), zlib = require('zlib');

const FOLDER = 'my-cluster-logos', EVERY_MS = 10000;
const MAX_W = 620, MAX_H = 260, MAX_BYTES = 1024 * 1024;

/** The picture in a file's text: { w, h, px }, or null when it is none or too big for the widget. */
function parse(text) {
    try {
        const p = JSON.parse(text);
        if (!(p.w > 0 && p.w <= MAX_W && p.h > 0 && p.h <= MAX_H)) return null;
        const px = zlib.inflateSync(Buffer.from(p.z, 'base64'), { maxOutputLength: p.w * p.h * 4 + 1 });
        return px.length === p.w * p.h * 4 ? { w: p.w, h: p.h, px } : null;
    } catch (e) { return null; }
}

/** Where USB sticks are mounted. */
function sticks() {
    try {
        return fs.readFileSync('/proc/mounts', 'utf8').split('\n').map((l) => l.split(' ')[1] || '').filter((m) => /^\/media\/usb\d*$/.test(m));
    } catch (e) { return []; }
}

class OwnLogos {
    /** ids: the themes; changed(): a logo was copied. find: for the tests. */
    constructor(dataDir, ids, log, changed, find) {
        this.dir = path.join(dataDir, 'logos'); this.ids = ids; this.log = log; this.changed = changed;
        this.find = find || sticks;
        this.seen = [];
    }
    start() {
        this.look();
        const t = setInterval(() => this.look(), EVERY_MS);
        if (t.unref) t.unref();
    }
    look() {
        const now = this.find();
        now.filter((m) => this.seen.indexOf(m) < 0).forEach((m) => this.copy(path.join(m, FOLDER)));
        this.seen = now;
    }
    copy(from) {
        let n = 0;
        this.ids.forEach((id) => {
            try {
                const f = path.join(from, id + '.json');
                if (!fs.existsSync(f)) return;
                const text = fs.statSync(f).size <= MAX_BYTES ? fs.readFileSync(f, 'utf8') : '';
                if (!parse(text)) { this.log.warn('own logo ' + id + ': not a picture the widget can show'); return; }
                if (!fs.existsSync(this.dir)) fs.mkdirSync(this.dir);
                const to = path.join(this.dir, id + '.json');
                fs.writeFileSync(to + '.tmp', text);
                fs.renameSync(to + '.tmp', to);
                n++;
            } catch (e) { this.log.warn('own logo ' + id + ': ' + e); }
        });
        if (n) { this.log.info('own logos: ' + n + ' copied from the USB stick'); this.changed(); }
    }
    /** { w, h, px } or null. */
    get(id) {
        try { return parse(fs.readFileSync(path.join(this.dir, id + '.json'), 'utf8')); } catch (e) { return null; }
    }
}

module.exports = { OwnLogos, parse, FOLDER };
