'use strict';
/**
 * My Cluster (on the Cluster Themes engine): redraws the iDrive 7 instrument cluster (the 1920x720 "panel" target) through cluster-render.
 *
 * The center screen is the app's own page (shared/page.js, a canvas screen): the themes with their
 * pictures, which drive mode shows which, and the settings. Each choice is saved in the app's data/settings.json
 * by the kit; the shared engine (hud.js) listens and redraws at once. It keeps running after the page is
 * closed (OAP apps stay up in the background), so the page is only needed for changes. The kit's own
 * settings list stays one tap away (the bar's All settings).
 */
const mgu = require('./kit/mgu');
const HudApp = require('./hud');
const Page = require('./page');
const homeWidget = require('./widget');

/** The engine, started once: by background() when the car starts the app (app.json "autostart", issue #16), or by
 * start() when it was opened first. null when it failed (nothing drawn, but the app stays up: an exit here would
 * count as a crash on the car). */
function startHud(ctx) {
    try {
        const hud = new HudApp(ctx);
        hud.start();
        process.on('exit', () => { try { hud.stop(); } catch (e) { /* exiting anyway */ } });
        engine = hud;
        return hud;
    } catch (e) {
        ctx.log.error('Cluster failed to start: ' + (e && e.stack || e));
        return null;
    }
}

/** The home-screen widget (widget.js), started once: by background() when the car starts the app, else by start(). It
 * shows the theme picked also while "Start with the car" is off and the engine waits for the app to be opened. */
let engine = null, widgetOn = false;
function startWidget(ctx) {
    if (widgetOn || !ctx.widget || !ctx.spec.startWidget) return;
    widgetOn = true;
    try { homeWidget.start(ctx, () => homeWidget.current(ctx.settings, engine)); }
    catch (e) { ctx.log.error('widget: ' + (e && e.stack || e)); }
}

/** A theme picked in an older version and gone since (Overtake, Ribbon 70s): that choice goes back to its default, or to the theme it became. */
const BECAME = { prism3: 'prism2', strip: 'cruiser' };
function dropGone(settings) {
    ['hudLayout', 'inComfort', 'inSport', 'inEco', 'inHybrid', 'inElectric'].forEach((k) => {
        const s = settings.item(k);
        if (s && s.options && !s.options.some((o) => o[0] === settings.get(k))) settings.set(k, BECAME[settings.get(k)] || s.default);
    });
}

mgu.run({
    background(bg) {
        dropGone(bg.settings);
        startWidget(bg);
        // "Start with the car" off: nothing drawn until the app is opened (start() then starts the engine)
        if (bg.settings.get('autoStart') === false) { bg.log.info('Start with the car is off: waiting to be opened'); return null; }
        return startHud(bg);
    },
    start(ctx) {
        startWidget(ctx);
        const hud = ctx.background || startHud(ctx);
        if (!hud) return;
        const page = new Page(ctx, hud, {
            title: ctx.spec.title, what: 'cluster',
            look: { name: 'Themes', style: 'hero', tags: { blades: 'sport blades', halo: 'rev curve · calm', halo2: 'map + music', aura: 'rings + map', dualglass: 'with map', meridian: 'full map', vertex: 'angular dials', vertex2: 'song', prism: 'hexagon + map', prism2: 'map + song', prismvector: 'no map', facet: 'blue + red', nova: 'light tunnel', nova2: 'map in frame', nova3: 'map in center', echo: 'map + wave', orbit: 'map + orbit', orbit2: 'floating dial', tifosi: 'yellow rev dial', boxer: 'five round dials', grandtourer: 'green', mirror: 'mirrored dials', cruiser: '1960s + song' } },
            tabs: ['look', 'map', 'alerts', 'settings'],
            settings: ['units', 'tempUnits', 'pressureUnits', 'powerUnits', 'clock', 'timeZone', 'tankLitres', 'redline', 'shiftBefore', 'coldGuard', 'nightDim', 'cameraNotch', 'keepStrip', 'autoStart', 'demo'],
            // the drive mode check's candidates this app's app.json listens to (issue #8; shared/hud.js modeDiagLines)
            modeCheck: ['HMI', 'MDrive', 'Engine', 'Sport2'],
        });
        page.start();
        // a tap on the widget opens the app (the kit): on the Themes tab
        if (ctx.widget) ctx.widget.onTap(() => page.showFirst());
    },
});
