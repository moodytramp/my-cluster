'use strict';
/**
 * HUD colour themes. Layouts name colour *roles* ("fg", "dim", "arc", ...) and
 * the active theme fills them in, so every layout works in every theme.
 *
 * HUD rule (Nov 7 2026, from road photos: greys were hard to see even at night): the HUD is a projector, so a dim or
 * see-through colour comes out faint on the glass. Every HUD role is opaque and no lit colour is darker than
 * about 70 % brightness; only "track" (the unlit part of a bar) stays partly see-through, at 96..110 of 255.
 *
 * Colours are [r, g, b, a] 0-255. On the HUD, black is see-through glass, so a
 * theme only ever adds light. Dark blue is the weakest colour on a HUD in sun;
 * M's mid blue is kept brighter than the paint-chip M blue for that reason.
 *
 * bar: the shift bar's three zones. lowColor up to midAt, midColor up to the
 * red zone, highColor from there. midAt: 'shift' = where the shift zone starts
 * (redline - 1500), or a fraction of the bar (M climbs light blue -> blue at 50%).
 */
const THEMES = {
    classic: {
        name: 'Classic',
        fg: [243, 246, 250, 255], dim: [200, 208, 220, 255], track: [243, 246, 250, 96], arc: [243, 246, 250, 255],
        glow: 0.35, stripe: false,
        bar: { low: [243, 246, 250], mid: [255, 154, 60], high: [255, 75, 62], midAt: 'shift' },
        rev: { from: [185, 192, 204], to: [243, 246, 250] },
    },
    m: {
        name: 'M',
        fg: [243, 246, 250, 255], dim: [170, 205, 255, 255], track: [80, 150, 255, 110], arc: [79, 180, 255, 255],
        glow: 0.4, stripe: true,
        bar: { low: [79, 180, 255], mid: [51, 102, 255], high: [232, 38, 45], midAt: 0.5 },
        rev: { from: [51, 102, 255], to: [110, 170, 255] },
    },
    night: {
        name: 'Night',
        fg: [255, 179, 71, 255], dim: [235, 165, 70, 255], track: [255, 179, 71, 96], arc: [255, 179, 71, 255],
        glow: 0.3, stripe: false,
        bar: { low: [255, 179, 71], mid: [255, 179, 71], high: [255, 75, 62], midAt: 'shift' },
        rev: { from: [205, 135, 55], to: [255, 179, 71] },
    },
    // Cluster theme (a layout's own "theme"). The cluster is an LCD, not glass: black is solid black there,
    // and it covers BMW's gauges under it. Extra roles: bg (the screen), panel (box inside), line (box
    // frame), head (box header strip), ink (text on a header), accent (a highlighted header).
    // The car brightens dark tints (Nov 5 2026: a navy backdrop came out light steel blue), so until that curve
    // is measured every large area (bg, panel, well) is pure black in all the cluster themes.
    gt3: {
        name: 'GT3',
        fg: [244, 244, 244, 255], dim: [150, 154, 160, 255], track: [255, 255, 255, 26], arc: [244, 244, 244, 255],
        glow: 0, stripe: false,
        bar: { low: [57, 222, 72], mid: [255, 196, 0], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [57, 222, 72], to: [57, 222, 72] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [205, 208, 214, 255], head: [226, 228, 232, 255],
        ink: [12, 12, 14, 255], accent: [255, 196, 0, 255], well: [0, 0, 0, 255], wellLine: [70, 74, 80, 255],
    },
    // Sport (layout sport.json): BMW's Live Cockpit Sport view, blue speed and red revs round the map.
    // Extra roles: sblue / spink (the speed and rpm scale numbers), sred (the rpm caption).
    sportdash: {
        name: 'Sport',
        fg: [244, 247, 252, 255], dim: [150, 170, 205, 255], track: [70, 80, 100, 255], arc: [60, 215, 255, 255],
        glow: 0, stripe: false,
        bar: { low: [60, 215, 255], mid: [60, 215, 255], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [224, 26, 56], to: [224, 26, 56] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [60, 215, 255, 255], head: [226, 228, 232, 255],
        ink: [12, 12, 14, 255], accent: [60, 215, 255, 255], well: [0, 0, 0, 255], faint: [96, 110, 135, 255],
        sblue: [120, 170, 245, 255], spink: [236, 140, 140, 255], sred: [235, 60, 70, 255],
    },
    // M cluster look (layout m.json, after design/photos/ref-m8-cluster.png): black, white numbers with a chrome
    // fade, M red needles and setup bars. Extra roles: redTrack, chrome (bottom of a chrome fade), grey / grey2
    // (the dim gear number's fade), faint.
    mdash: {
        name: 'M',
        fg: [238, 241, 246, 255], dim: [132, 140, 152, 255], track: [104, 110, 120, 255], arc: [226, 36, 44, 255],
        glow: 0, stripe: false,
        bar: { low: [226, 36, 44], mid: [226, 36, 44], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [226, 36, 44], to: [226, 36, 44] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [196, 202, 212, 255], head: [226, 228, 232, 255],
        ink: [12, 12, 14, 255], accent: [226, 36, 44, 255], well: [0, 0, 0, 255], redTrack: [90, 16, 20, 255],
        chrome: [182, 188, 198, 255], grey: [160, 166, 176, 255], grey2: [104, 110, 122, 255], faint: [96, 104, 118, 255],
    },
    // Vector (layout vector.json, design/gen_vector.py): black with grey bracket lines, white numbers, coloured rings.
    vector: {
        name: 'Vector',
        fg: [238, 241, 246, 255], dim: [140, 148, 160, 255], track: [40, 43, 50, 255], arc: [238, 241, 246, 255],
        glow: 0, stripe: false,
        bar: { low: [238, 241, 246], mid: [238, 241, 246], high: [242, 31, 36], midAt: 'shift' },
        rev: { from: [242, 31, 36], to: [242, 31, 36] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [128, 135, 148, 255], head: [226, 228, 232, 255],
        ink: [12, 12, 14, 255], accent: [242, 31, 36, 255], well: [0, 0, 0, 255], faint: [96, 104, 118, 255],
    },
    // Minimal (layout minimal.json): white on black, nothing but the speed, the gear and a fuel line.
    minimal: {
        name: 'Minimal',
        fg: [240, 243, 248, 255], dim: [128, 134, 146, 255], track: [44, 48, 56, 255], arc: [240, 243, 248, 255],
        glow: 0, stripe: false,
        bar: { low: [240, 243, 248], mid: [240, 243, 248], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [240, 243, 248], to: [240, 243, 248] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [70, 74, 82, 255], head: [226, 228, 232, 255],
        ink: [12, 12, 14, 255], accent: [240, 243, 248, 255], well: [0, 0, 0, 255],
    },
    // Track (layout track.json): the race-dash frame of GT3 with amber headers, tyres and temps round a big gear.
    track: {
        name: 'Track',
        fg: [244, 244, 244, 255], dim: [150, 154, 160, 255], track: [255, 255, 255, 30], arc: [244, 244, 244, 255],
        glow: 0, stripe: false,
        bar: { low: [57, 222, 72], mid: [255, 196, 0], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [57, 222, 72], to: [57, 222, 72] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [205, 208, 214, 255], head: [255, 176, 0, 255],
        ink: [12, 12, 14, 255], accent: [226, 228, 232, 255], well: [0, 0, 0, 255],
    },
    // Drag (layout drag.json): a full-width shift bar, the 0-60 timer, green for go.
    drag: {
        name: 'Drag',
        fg: [244, 246, 250, 255], dim: [140, 148, 160, 255], track: [255, 255, 255, 30], arc: [80, 230, 110, 255],
        glow: 0, stripe: false,
        bar: { low: [80, 230, 110], mid: [255, 205, 0], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [80, 230, 110], to: [80, 230, 110] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [190, 196, 206, 255], head: [226, 228, 232, 255],
        ink: [12, 12, 14, 255], accent: [80, 230, 110, 255], well: [0, 0, 0, 255], go: [80, 230, 110, 255],
    },
    // Rally (layout rally.json): a sweeping rev arc over a huge gear, a G-meter, rally yellow.
    rally: {
        name: 'Rally',
        fg: [246, 246, 246, 255], dim: [160, 164, 170, 255], track: [255, 255, 255, 34], arc: [255, 210, 0, 255],
        glow: 0, stripe: false,
        bar: { low: [246, 246, 246], mid: [255, 210, 0], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [246, 246, 246], to: [255, 210, 0] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [205, 208, 214, 255], head: [255, 210, 0, 255],
        ink: [12, 12, 14, 255], accent: [255, 210, 0, 255], well: [0, 0, 0, 255],
    },
    // Retro (layouts retro80s.json, HUD retro.json): an 80s digital dash, amber seven-segment digits over their
    // unlit 8s, green-amber-red bar graphs. Kept bright enough for the HUD rule above.
    retro: {
        name: 'Retro',
        fg: [255, 178, 36, 255], dim: [226, 156, 40, 255], track: [255, 170, 40, 100], arc: [80, 255, 120, 255],
        glow: 0, stripe: false,
        bar: { low: [80, 255, 120], mid: [255, 178, 36], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [80, 255, 120], to: [255, 178, 36] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [255, 178, 36, 255], head: [80, 255, 120, 255],
        ink: [12, 12, 14, 255], accent: [80, 255, 120, 255], well: [0, 0, 0, 255],
        green: [80, 255, 120, 255], ghost: [255, 170, 40, 40],
    },
    // Cruise (layouts cruise.json): calm and quiet for the highway, soft white and a cool teal, no reds until needed.
    cruise: {
        name: 'Cruise',
        fg: [228, 234, 242, 255], dim: [176, 188, 204, 255], track: [255, 255, 255, 100], arc: [120, 212, 222, 255],
        glow: 0, stripe: false,
        bar: { low: [120, 212, 222], mid: [228, 234, 242], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [120, 212, 222], to: [120, 212, 222] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [96, 110, 126, 255], head: [120, 212, 222, 255],
        ink: [12, 12, 14, 255], accent: [120, 212, 222, 255], well: [0, 0, 0, 255],
    },
    // Dyno (layout dyno.json, Nov 8 2026): readout tiles in BMW M's colours: near-black tiles with an M light-blue
    // strip, bars light blue -> dark blue -> red (bar1, bar2, hot), a tile goes M red (warn) over its warning limit
    dyno: {
        name: 'Dyno',
        fg: [242, 245, 250, 255], dim: [150, 164, 184, 255], track: [255, 255, 255, 28], arc: [0, 150, 224, 255],
        glow: 0, stripe: false,
        bar: { low: [0, 150, 224], mid: [40, 92, 200], high: [226, 39, 46], midAt: 'shift' },
        rev: { from: [0, 150, 224], to: [0, 150, 224] },
        bg: [0, 0, 0, 255], panel: [14, 17, 23, 255], line: [46, 56, 72, 255], head: [0, 150, 224, 255],
        ink: [12, 12, 14, 255], accent: [0, 150, 224, 255], well: [0, 0, 0, 255],
        bar1: [0, 150, 224, 255], bar2: [40, 92, 200, 255], warn: [226, 39, 46, 255],
    },
    // Ribbon (layout ribbon.json, Nov 13 2026): calm and premium. One ribbon of light under the hood line fills with the
    // revs (cool white, warming to amber, red at the top), a huge thin speed, thin side columns. Extra roles: gear (the
    // gear number), ribbon (the line's gradient), greeting (the {{holiday}} text). holidays: true = the holiday
    // editions below (ribbon_<key>, shared/holidays.js) replace it while the "holiday" setting picks one.
    ribbon: {
        name: 'Ribbon',
        fg: [244, 241, 234, 255], dim: [107, 122, 140, 255], track: [29, 39, 51, 255], arc: [201, 180, 138, 255],
        glow: 0, stripe: false,
        bar: { low: [159, 211, 255], mid: [255, 196, 107], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [159, 211, 255], to: [255, 196, 107] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [107, 122, 140, 255], head: [201, 180, 138, 255],
        ink: [12, 12, 14, 255], accent: [201, 180, 138, 255], well: [0, 0, 0, 255], gear: [233, 215, 173, 255],
        ribbon: { stops: [[159, 211, 255], [255, 255, 255], [255, 196, 107], [255, 90, 60], [255, 42, 42]], at: [0.55, 0.8, 0.93, 1] },
        holidays: true,
        deco: 0,
        greeting: '',
    },
    ribbon_xmas: {
        name: 'Ribbon · Christmas',
        fg: [246, 241, 230, 255], dim: [127, 154, 136, 255], track: [29, 39, 51, 255], arc: [232, 194, 90, 255],
        glow: 0, stripe: false,
        bar: { low: [255, 58, 58], mid: [255, 211, 107], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [255, 58, 58], to: [255, 211, 107] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [127, 154, 136, 255], head: [232, 194, 90, 255],
        ink: [12, 12, 14, 255], accent: [232, 194, 90, 255], well: [0, 0, 0, 255], gear: [232, 194, 90, 255],
        ribbon: { stops: [[255, 58, 58], [47, 220, 106], [255, 211, 107], [79, 163, 255], [255, 26, 26]], at: [0.5, 0.8, 0.86, 1] },
        bulbs: true,
        wire: [31, 58, 42],
        deco: 1,
        decoColors: [[255, 255, 255], [255, 255, 255], [255, 255, 255]],
        greeting: 'MERRY CHRISTMAS',
    },
    ribbon_thanks: {
        name: 'Ribbon · Thanksgiving',
        fg: [251, 238, 221, 255], dim: [160, 138, 112, 255], track: [29, 39, 51, 255], arc: [224, 135, 58, 255],
        glow: 0, stripe: false,
        bar: { low: [201, 162, 74], mid: [255, 154, 60], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [201, 162, 74], to: [255, 154, 60] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [160, 138, 112, 255], head: [224, 135, 58, 255],
        ink: [12, 12, 14, 255], accent: [224, 135, 58, 255], well: [0, 0, 0, 255], gear: [224, 135, 58, 255],
        ribbon: { stops: [[201, 162, 74], [255, 217, 160], [255, 154, 60], [224, 69, 31], [255, 42, 26]], at: [0.5, 0.8, 0.93, 1] },
        deco: 5,
        decoColors: [[224, 135, 58], [201, 80, 42], [217, 164, 65]],
        greeting: 'HAPPY THANKSGIVING',
    },
    ribbon_newyear: {
        name: 'Ribbon · New Year',
        fg: [255, 248, 232, 255], dim: [154, 146, 126, 255], track: [29, 39, 51, 255], arc: [242, 207, 114, 255],
        glow: 0, stripe: false,
        bar: { low: [185, 162, 106], mid: [255, 210, 74], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [185, 162, 106], to: [255, 210, 74] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [154, 146, 126, 255], head: [242, 207, 114, 255],
        ink: [12, 12, 14, 255], accent: [242, 207, 114, 255], well: [0, 0, 0, 255], gear: [242, 207, 114, 255],
        ribbon: { stops: [[185, 162, 106], [255, 244, 214], [255, 210, 74], [255, 106, 58], [255, 42, 42]], at: [0.5, 0.8, 0.93, 1] },
        deco: 4,
        decoColors: [[242, 207, 114], [255, 255, 255], [217, 176, 74]],
        greeting: 'HAPPY NEW YEAR',
    },
    ribbon_july4: {
        name: 'Ribbon · Fourth of July',
        fg: [244, 246, 255, 255], dim: [125, 140, 171, 255], track: [29, 39, 51, 255], arc: [255, 75, 75, 255],
        glow: 0, stripe: false,
        bar: { low: [58, 107, 255], mid: [255, 128, 128], high: [255, 42, 42], midAt: 'shift' },
        rev: { from: [58, 107, 255], to: [255, 128, 128] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [125, 140, 171, 255], head: [255, 75, 75, 255],
        ink: [12, 12, 14, 255], accent: [255, 75, 75, 255], well: [0, 0, 0, 255], gear: [255, 75, 75, 255],
        ribbon: { stops: [[58, 107, 255], [255, 255, 255], [255, 128, 128], [255, 51, 51], [255, 26, 26]], at: [0.5, 0.8, 0.93, 1] },
        deco: 3,
        decoColors: [[255, 75, 75], [111, 149, 255], [255, 255, 255]],
        greeting: 'FOURTH OF JULY',
    },
    // Halo (layouts halo*.json): one slim glowing rev curve over a large speed, black and open. The three share one
    // layout; the drive mode picks the colours (inComfort / inSport / inEco).
    // Blades (layout blades.json, tools/gen_blades.py): traced from a photo of the real cluster in its sport look
    blades: {
        name: 'Blades', modes: true,
        fg: [226, 227, 242, 255], dim: [128, 130, 142, 255], track: [70, 71, 80, 255], arc: [240, 44, 36, 255], glow: 0, stripe: false,
        bar: { low: [226, 227, 242], mid: [240, 44, 36], high: [255, 60, 46], midAt: 'shift' }, rev: { from: [226, 227, 242], to: [240, 44, 36] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [226, 227, 242, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
        accent: [240, 44, 36, 255], needle: [240, 44, 36, 255], fill: [120, 120, 138, 92], lit: [226, 227, 242, 255], dial: [196, 197, 220, 255],
    },
    halo: {
        name: 'Halo', modes: true,
        fg: [255, 255, 255, 255], dim: [142, 149, 163, 255], track: [32, 36, 44, 255], arc: [74, 155, 255, 255],
        glow: 0, stripe: false,
        bar: { low: [74, 155, 255], mid: [234, 243, 255], high: [255, 69, 58], midAt: 'shift' },
        rev: { from: [74, 155, 255], to: [234, 243, 255] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [74, 155, 255, 255], head: [226, 228, 232, 255],
        card: [17, 20, 27, 255], ink: [12, 12, 14, 255], accent: [74, 155, 255, 255], well: [0, 0, 0, 255],
        ribbon: { stops: [[74, 155, 255], [150, 196, 255], [234, 243, 255], [255, 69, 58], [255, 69, 58]], at: [0.42, 0.826, 0.834, 1] },
    },
    halo_sport: {
        name: 'Halo Sport',
        fg: [255, 255, 255, 255], dim: [163, 145, 143, 255], track: [44, 31, 30, 255], arc: [255, 55, 95, 255],
        glow: 0, stripe: false,
        bar: { low: [255, 55, 95], mid: [255, 179, 64], high: [255, 69, 58], midAt: 'shift' },
        rev: { from: [255, 55, 95], to: [255, 179, 64] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [255, 55, 95, 255], head: [226, 228, 232, 255],
        card: [28, 18, 19, 255], ink: [12, 12, 14, 255], accent: [255, 55, 95, 255], well: [0, 0, 0, 255],
        ribbon: { stops: [[255, 55, 95], [255, 115, 80], [255, 179, 64], [255, 69, 58], [255, 69, 58]], at: [0.42, 0.826, 0.834, 1] },
    },
    halo_eco: {
        name: 'Halo Eco',
        fg: [255, 255, 255, 255], dim: [139, 156, 149, 255], track: [28, 41, 36, 255], arc: [47, 184, 166, 255],
        glow: 0, stripe: false,
        bar: { low: [47, 184, 166], mid: [185, 245, 220], high: [255, 69, 58], midAt: 'shift' },
        rev: { from: [47, 184, 166], to: [185, 245, 220] },
        bg: [0, 0, 0, 255], panel: [0, 0, 0, 255], line: [47, 184, 166, 255], head: [226, 228, 232, 255],
        card: [15, 25, 22, 255], ink: [12, 12, 14, 255], accent: [47, 184, 166, 255], well: [0, 0, 0, 255],
        ribbon: { stops: [[47, 184, 166], [112, 214, 192], [185, 245, 220], [255, 69, 58], [255, 69, 58]], at: [0.42, 0.826, 0.834, 1] },
    },
};
THEMES.blades_eco = Object.assign({}, THEMES.blades, { name: 'Blades (Eco Pro)', modes: false, accent: [40, 140, 255, 255], arc: [40, 140, 255, 255], needle: [40, 140, 255, 255] });
THEMES.prism = {
    name: 'Prism', modes: true,
    fg: [244, 246, 248, 255], dim: [150, 155, 165, 255], track: [28, 33, 42, 255], arc: [255, 52, 38, 255], accent: [255, 150, 60, 255],
    glow: 0, stripe: false, bar: { low: [255, 52, 38], mid: [255, 150, 60], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [255, 52, 38], to: [255, 150, 60] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [13, 18, 27, 255], line: [244, 246, 248, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [214, 40, 24, 190],
};
THEMES.prism_sport = {
    name: 'Prism (Sport)',
    fg: [244, 246, 248, 255], dim: [150, 155, 165, 255], track: [28, 33, 42, 255], arc: [255, 150, 20, 255], accent: [255, 214, 90, 255],
    glow: 0, stripe: false, bar: { low: [255, 150, 20], mid: [255, 214, 90], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [255, 150, 20], to: [255, 214, 90] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [13, 18, 27, 255], line: [244, 246, 248, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [214, 112, 10, 190],
};
THEMES.prism_eco = {
    name: 'Prism (Eco Pro)',
    fg: [244, 246, 248, 255], dim: [150, 155, 165, 255], track: [28, 33, 42, 255], arc: [30, 130, 255, 255], accent: [90, 210, 255, 255],
    glow: 0, stripe: false, bar: { low: [30, 130, 255], mid: [90, 210, 255], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [30, 130, 255], to: [90, 210, 255] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [13, 18, 27, 255], line: [244, 246, 248, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [24, 98, 214, 190],
};
THEMES.facet = {
    name: 'Facet', modes: true,
    fg: [244, 246, 250, 255], dim: [150, 160, 190, 255], track: [28, 33, 48, 255], arc: [60, 170, 255, 255], accent: [255, 32, 58, 255],
    glow: 0, stripe: false, bar: { low: [60, 170, 255], mid: [255, 32, 58], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [60, 170, 255], to: [255, 32, 58] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [8, 12, 40, 255], line: [244, 246, 250, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail_left: [50, 180, 255, 255], trail_right: [255, 40, 70, 255],
};
THEMES.facet_sport = {
    name: 'Facet (Sport)',
    fg: [244, 246, 250, 255], dim: [150, 160, 190, 255], track: [28, 33, 48, 255], arc: [255, 32, 58, 255], accent: [255, 32, 58, 255],
    glow: 0, stripe: false, bar: { low: [255, 32, 58], mid: [255, 32, 58], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [255, 32, 58], to: [255, 32, 58] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [8, 12, 40, 255], line: [244, 246, 250, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail_left: [255, 70, 70, 255], trail_right: [255, 40, 70, 255],
};
THEMES.facet_eco = {
    name: 'Facet (Eco Pro)',
    fg: [244, 246, 250, 255], dim: [150, 160, 190, 255], track: [28, 33, 48, 255], arc: [60, 170, 255, 255], accent: [60, 170, 255, 255],
    glow: 0, stripe: false, bar: { low: [60, 170, 255], mid: [60, 170, 255], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [60, 170, 255], to: [60, 170, 255] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [8, 12, 40, 255], line: [244, 246, 250, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail_left: [50, 180, 255, 255], trail_right: [50, 140, 255, 255],
};
THEMES.nova = {
    name: 'Nova', modes: true,
    fg: [243, 238, 254, 255], dim: [177, 152, 225, 255], soft: [215, 197, 252, 255], track: [34, 20, 61, 255], arc: [142, 90, 246, 255], accent: [182, 148, 249, 255],
    glow: 0, stripe: false, bar: { low: [142, 90, 246], mid: [189, 158, 250], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [142, 90, 246], to: [189, 158, 250] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [16, 8, 33, 255], line: [222, 207, 252, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [188, 156, 252, 240], thin: [189, 158, 250, 190], dash: [93, 64, 150, 255], amber: [255, 150, 60, 255], amber_off: [128, 66, 34, 255],
};
THEMES.nova_sport = {
    name: 'Nova (Sport)',
    fg: [254, 238, 241, 255], dim: [225, 152, 167, 255], soft: [252, 197, 208, 255], track: [61, 20, 29, 255], arc: [246, 90, 121, 255], accent: [249, 148, 169, 255],
    glow: 0, stripe: false, bar: { low: [246, 90, 121], mid: [250, 158, 176], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [246, 90, 121], to: [250, 158, 176] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [33, 8, 13, 255], line: [252, 207, 216, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [252, 156, 175, 240], thin: [250, 158, 176, 190], dash: [150, 64, 81, 255], amber: [255, 150, 60, 255], amber_off: [128, 66, 34, 255],
};
THEMES.nova_eco = {
    name: 'Nova (Eco Pro)',
    fg: [238, 243, 254, 255], dim: [152, 174, 225, 255], soft: [197, 213, 252, 255], track: [20, 33, 61, 255], arc: [90, 137, 246, 255], accent: [148, 179, 249, 255],
    glow: 0, stripe: false, bar: { low: [90, 137, 246], mid: [158, 186, 250], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [90, 137, 246], to: [158, 186, 250] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [8, 16, 33, 255], line: [207, 220, 252, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [156, 185, 252, 240], thin: [158, 186, 250, 190], dash: [64, 90, 150, 255], amber: [255, 150, 60, 255], amber_off: [128, 66, 34, 255],
};
['', '_sport', '_eco'].forEach((m) => { THEMES['nova2' + m] = Object.assign({}, THEMES['nova' + m], { name: THEMES['nova' + m].name.replace('Nova', 'Nova V2'), edge: [6, 4, 14, 235] }); });
['', '_sport', '_eco'].forEach((m) => { THEMES['nova3' + m] = Object.assign({}, THEMES['nova' + m], { name: THEMES['nova' + m].name.replace('Nova', 'Nova V3') }); });
THEMES.echo = {
    name: 'Echo', modes: true,
    fg: [240, 252, 254, 255], dim: [152, 198, 205, 255], soft: [194, 238, 244, 255], track: [47, 19, 57, 255], arc: [61, 220, 245, 255], accent: [119, 231, 248, 255],
    glow: 0, stripe: false, bar: { low: [66, 217, 240], mid: [137, 231, 245], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [66, 217, 240], to: [137, 231, 245] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [8, 29, 33, 255], line: [209, 244, 250, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [116, 233, 251, 240], trail2: [218, 126, 252, 240], wave: [227, 156, 252, 255], wave_off: [111, 50, 133, 255],
};
THEMES.echo_sport = {
    name: 'Echo (Sport)',
    fg: [254, 245, 240, 255], dim: [205, 168, 152, 255], soft: [244, 209, 194, 255], track: [57, 19, 28, 255], arc: [245, 116, 61, 255], accent: [248, 158, 119, 255],
    glow: 0, stripe: false, bar: { low: [240, 118, 66], mid: [245, 170, 137], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [240, 118, 66], to: [245, 170, 137] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [33, 16, 8, 255], line: [250, 221, 209, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [251, 156, 116, 240], trail2: [252, 126, 155, 240], wave: [252, 156, 178, 255], wave_off: [133, 50, 70, 255],
};
THEMES.echo_eco = {
    name: 'Echo (Eco Pro)',
    fg: [240, 246, 254, 255], dim: [152, 175, 205, 255], soft: [194, 216, 244, 255], track: [19, 57, 52, 255], arc: [61, 141, 245, 255], accent: [119, 175, 248, 255],
    glow: 0, stripe: false, bar: { low: [66, 141, 240], mid: [137, 184, 245], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [66, 141, 240], to: [137, 184, 245] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [8, 19, 33, 255], line: [209, 227, 250, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [116, 175, 251, 240], trail2: [126, 252, 235, 240], wave: [156, 252, 240, 255], wave_off: [50, 133, 122, 255],
};
THEMES.orbit = {
    name: 'Orbit', modes: true,
    fg: [250, 251, 254, 255], dim: [164, 177, 193, 255], soft: [204, 217, 234, 255], track: [60, 36, 2, 255], arc: [110, 147, 196, 255], accent: [164, 188, 218, 255], danger: [255, 59, 48, 255],
    glow: 0, stripe: false, bar: { low: [110, 147, 196], mid: [164, 188, 218], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [110, 147, 196], to: [164, 188, 218] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [12, 19, 29, 255], line: [219, 228, 240, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [81, 126, 184, 255], trail2: [190, 207, 228, 255], song: [251, 193, 106, 255],
};
THEMES.orbit_sport = {
    name: 'Orbit (Sport)',
    fg: [250, 251, 254, 255], dim: [208, 157, 149, 255], soft: [250, 197, 189, 255], track: [61, 33, 0, 255], arc: [240, 89, 66, 255], accent: [245, 152, 137, 255], danger: [255, 59, 48, 255],
    glow: 0, stripe: false, bar: { low: [240, 89, 66], mid: [245, 152, 137], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [240, 89, 66], to: [245, 152, 137] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [38, 8, 3, 255], line: [251, 214, 208, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [237, 56, 29, 255], trail2: [248, 180, 170, 255], song: [255, 184, 102, 255],
};
THEMES.orbit_eco = {
    name: 'Orbit (Eco Pro)',
    fg: [250, 251, 254, 255], dim: [148, 181, 209, 255], soft: [187, 221, 251, 255], track: [6, 55, 49, 255], arc: [61, 159, 245, 255], accent: [134, 195, 249, 255], danger: [255, 59, 48, 255],
    glow: 0, stripe: false, bar: { low: [61, 159, 245], mid: [134, 195, 249], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [61, 159, 245], to: [134, 195, 249] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [2, 22, 39, 255], line: [207, 231, 252, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [22, 140, 243, 255], trail2: [168, 212, 250, 255], song: [117, 240, 223, 255],
};
// Orbit V2: the same colours
['', '_sport', '_eco'].forEach((m) => { THEMES['orbit2' + m] = Object.assign({}, THEMES['orbit' + m], { name: THEMES['orbit' + m].name.replace('Orbit', 'Orbit V2') }); });
THEMES.cruiser = {
    name: 'Cruiser', modes: true,
    fg: [243, 239, 228, 255], dim: [168, 164, 154, 255], track: [44, 46, 48, 255], arc: [80, 170, 226, 255], accent: [115, 187, 232, 255], danger: [255, 59, 48, 255], needle: [255, 58, 44, 255],
    glow: 0, stripe: false, bar: { low: [80, 170, 226], mid: [145, 202, 237], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [80, 170, 226], to: [145, 202, 237] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [18, 21, 24, 255], line: [223, 228, 233, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [30, 125, 184, 255], trail2: [62, 162, 224, 255],
};
THEMES.cruiser_sport = {
    name: 'Cruiser (Sport)',
    fg: [243, 239, 228, 255], dim: [168, 164, 154, 255], track: [44, 46, 48, 255], arc: [235, 82, 71, 255], accent: [239, 117, 108, 255], danger: [255, 59, 48, 255], needle: [255, 74, 40, 255],
    glow: 0, stripe: false, bar: { low: [235, 82, 71], mid: [242, 147, 140], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [235, 82, 71], to: [242, 147, 140] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [18, 21, 24, 255], line: [223, 228, 233, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [193, 33, 21, 255], trail2: [233, 65, 53, 255],
};
THEMES.cruiser_eco = {
    name: 'Cruiser (Eco Pro)',
    fg: [243, 239, 228, 255], dim: [168, 164, 154, 255], track: [44, 46, 48, 255], arc: [90, 216, 157, 255], accent: [123, 224, 177, 255], danger: [255, 59, 48, 255], needle: [255, 58, 44, 255],
    glow: 0, stripe: false, bar: { low: [90, 216, 157], mid: [152, 231, 194], high: [255, 69, 58], midAt: 'shift' }, rev: { from: [90, 216, 157], to: [152, 231, 194] },
    bg: [0, 0, 0, 255], clear: [0, 0, 0, 0], panel: [18, 21, 24, 255], line: [223, 228, 233, 255], head: [226, 228, 232, 255], ink: [12, 12, 14, 255], well: [0, 0, 0, 255],
    trail: [41, 174, 112, 255], trail2: [73, 212, 147, 255],
};
Object.assign(THEMES, require('./dial_themes'));
['vertex', 'vertex_sport', 'vertex_eco'].forEach((k) => { THEMES[k].blade = [92, 96, 104, 255]; });      // Vertex V2's right blade without a cover
// every theme: the shift-point red, used by "hot" (the gear and SHIFT at the shift point, the rev bar past it)
Object.keys(THEMES).forEach((k) => { THEMES[k].hot = [255, 42, 42, 255]; });

// Redline layout (after cauliflowermossgrape's Redline app): rev bar segments ramp rev.from -> rev.to up to
// the shift point; the shift lights run green -> yellow -> red in every theme; grade badges by verdict.
const LIGHTS = { green: [47, 210, 122], yellow: [255, 194, 26], red: [255, 42, 42], blue: [40, 110, 255] };
const VERDICT = {
    'SPOT ON': [47, 210, 122, 255], EARLY: [255, 194, 26, 255], LATE: [255, 138, 26, 255],
    LIMITER: [255, 42, 42, 255], 'COLD REV': [61, 139, 255, 255], COLD: [61, 139, 255, 255],
};

// The M tricolour stripe: light blue, dark blue, red (brightened for the HUD).
const M_STRIPE = [[79, 180, 255, 255], [47, 91, 216, 255], [232, 38, 45, 255]];

/** A colour from a role name ("fg") or a literal [r,g,b,a]. */
function color(theme, c) {
    if (Array.isArray(c)) return c;
    return theme[c] || theme.fg;
}

module.exports = { THEMES, M_STRIPE, LIGHTS, VERDICT, color };
