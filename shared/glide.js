'use strict';
/**
 * How a needle moves between the car's readings. The car sends the revs 10 to 20 times a second and the speed about as
 * often; a needle put straight on each one jumps. Here every new reading starts a straight glide from where the needle is
 * to it, over a little longer than the time between readings, so the next one comes while the needle still moves: it
 * neither stops between readings nor runs ahead of the car. A big change (a gear shift, a blip) is caught up quickly.
 * The idea and its times are those cruzen991/Cluster and vucko-adv/apps (Zeiger) report as best in a car; no code taken.
 *
 *   const g = new Glide(); g.see(0.4, now); g.at(now + 20) -> 0..1
 */
const STRETCH = 1.15, MIN_MS = 50, MAX_MS = 400, JUMP = 0.1;
const SAME = 0.0004;                // a change this small (0.1 degree of a dial) is the same reading

class Glide {
    constructor() { this.to = null; this.from = 0; this.t0 = 0; this.ms = 0; this.seen = 0; }
    /** The car's value now, 0..1 of the scale. The first one is taken as it is. */
    see(v, now) {
        if (this.to === null) { this.from = this.to = v; this.t0 = this.seen = now; return; }
        if (Math.abs(v - this.to) < SAME) return;
        const here = this.at(now), gap = now - this.seen;
        this.ms = Math.abs(v - here) >= JUMP ? MIN_MS : Math.max(MIN_MS, Math.min(MAX_MS, gap * STRETCH));
        this.from = here; this.to = v; this.t0 = this.seen = now;
    }
    at(now) {
        if (this.to === null) return 0;
        const f = this.ms > 0 ? Math.max(0, Math.min(1, (now - this.t0) / this.ms)) : 1;
        return this.from + (this.to - this.from) * f;
    }
}
module.exports = Glide;
