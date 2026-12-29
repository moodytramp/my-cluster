'use strict';
/**
 * widget.js - the app's home-screen widget (app.json "startWidget"): the emblem and the name of the theme on the
 * cluster now. A tap opens the app on its Themes tab (the kit opens it, page.js picks the tab).
 *
 * The big widget is a picture (the HMI crops a share of every edge and fades them: startWidget.safe); the small one
 * shows no picture, only the layout's text lines. Drawn again only when the theme changes, and once in a while in
 * case the head unit missed one: each picture is a PNG encoded on the app's own thread.
 */
const { Canvas } = require('./kit/canvas');
const data = require('./hud_data');
const { OwnLogos, parse } = require('./own_logos');

const AGAIN_MS = 60000;
const MODES = { comfort: 'Comfort', sport: 'Sport', eco: 'Eco Pro' };

/** { w, h, px } the emblem of theme `id`: the owner's (own_logos.js), else the app's (hud/logos, tools/make_logos.js). */
function logo(id, own) {
    const p = own && own.get(id);
    if (p) return p;
    try { return parse(JSON.stringify(data.json('logos/' + id + '.json'))); } catch (e) { return null; }
}

/** now: { id, name, note } of the theme (id 'off': BMW's own cluster) */
function draw(spec, now, own) {
    const k = spec.scale || 1, W = Math.round(spec.size[0] * k), H = Math.round(spec.size[1] * k);
    const cv = new Canvas(W, H).clear([0, 0, 0, 0]), p = logo(now.id, own);
    // the emblem with the name under it, together in the middle of what the HMI shows
    const lh = p ? p.h : 0, top = Math.round((H - lh - 38 * k) / 2);
    if (p) {
        const x0 = Math.round((W - p.w) / 2);
        for (let y = 0; y < p.h; y++) cv.d.set(p.px.subarray(y * p.w * 4, (y + 1) * p.w * 4), ((top + y) * W + x0) * 4);
    }
    cv.text(now.name, W / 2, top + lh + 32 * k, 26 * k, '#ffffff', { font: 'bold', align: 'center' });
    return cv;
}

/** Start it: ctx = the kit's (widget, spec, settings, dataDir, log), get() as above. */
function start(ctx, get) {
    const widget = ctx.widget, spec = ctx.spec.startWidget, shown = {};
    let cached = null, key = null;
    const again = () => { Object.keys(shown).forEach((k) => delete shown[k]); };
    const themes = (ctx.settings.item('hudLayout').options || []).map((o) => o[0]);
    const own = new OwnLogos(ctx.dataDir, themes, ctx.log, () => { key = null; again(); });
    own.start();
    widget.onChange(again);
    widget.loop(1, (inst) => {
        const now = get(), k = now.id + '|' + now.name + '|' + now.note + '|' + inst.big;
        const was = shown[inst.spawnId], t = Date.now();
        if (was && was.k === k && t - was.at < AGAIN_MS) return null;
        shown[inst.spawnId] = { k, at: t };
        const small = !inst.big;
        widget.set(inst.spawnId, 'Title', small ? 'My Cluster' : '', 'Text');
        widget.set(inst.spawnId, 'TextRecordings', small ? now.name : '', 'Text');
        widget.set(inst.spawnId, 'TextCam', small ? now.note : '', 'Text');
        if (small) return null;
        if (key !== k) { cached = draw(spec, now, own); key = k; }
        return cached;
    });
}

/** The theme the driver picked for now, from the engine (hud.js), or from the settings while it is not running. */
function current(settings, hud) {
    const id = (hud && hud._chosenName()) || settings.get('hudLayout') || 'off';
    const s = settings.item('hudLayout'), o = s && (s.options || []).find((x) => x[0] === id);
    const mode = hud && settings.get('byMode') === true && MODES[hud.driveMode];
    return { id, name: id === 'off' ? "BMW's own" : o ? o[1] : String(id), note: mode ? 'in ' + mode : '' };
}

module.exports = { start, current, draw };
