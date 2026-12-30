# My Cluster

Twenty-three cluster themes for BMW iDrive 7 (MGU), drawn with the engine of [Cluster Themes by bimmer-lab](https://github.com/bimmer-lab/apps). Only these twenty-three are in it.

Blades, Halo, Halo V2, Aura, Dual Glass, Meridian, Vertex, Vertex V2, Prism, Prism V2, Prism Vector, Facet, Nova, Nova V2, Nova V3, Echo, Orbit, Orbit V2, Tifosi, Boxer, Grand Tourer, Mirror and Cruiser. Each one changes its colours with the drive mode (Comfort, Sport, Eco Pro). A widget for the iDrive home screen shows the theme on now and opens the app with a tap.

![All themes in Comfort](docs/themes.png)

**Checked on a computer only, not yet on a car.** A theme can fail on a real cluster and leave it black. Try each one parked first, and never rely on it for the speed or a warning.

## Install

1. In the MGU Store, uninstall Cluster Themes if you have it. Both apps draw on the same screen.
2. Install **cluster-render** from the source `robertnisipeanu/idrive-apps`.
3. In Settings, Add source, enter `moodytramp/my-cluster` and install **My Cluster**.
4. Parked, open the app, choose a theme and start it. Every theme is off until you do.

If the cluster stays black: do not drive, stop the app, switch the car off and leave it locked for several minutes.

## Good to know

- The scales are for a diesel: red line from 5000, 6000 at the top, 260 km/h. Blades has torque to 400 Nm and power to 160 kW. The numbers on the dials are part of the pictures, so the unit settings do not change them.
- Aura, Dual Glass, Meridian, Vertex V2, Prism, Prism V2, Nova V2 and Nova V3 (in the middle), Halo V2, Echo, Orbit and Orbit V2 (on the left) show a map only with Waze on Cluster installed and "map in theme" on. Without it they show readings there.
- Halo V2, Vertex V2 and Prism V2 show the song playing and its album cover on the right, as the head unit reports them. Not every source sends a cover: then a note takes its place.
- The app cannot read cruise control, the odometer or the average consumption. The themes show other values in those places.

## Changing a theme

The eight dial themes are made by `tools/gen_dials.py`, Halo and Halo V2 by `tools/gen_halo.py`, Vertex V2, Prism, Prism V2 and Prism Vector by `tools/gen_map_themes.py`, Facet by `tools/gen_facet.py`, Echo by `tools/gen_echo.py`, Orbit by `tools/gen_orbit.py`, Orbit V2 by `tools/gen_orbit2.py`, Cruiser by `tools/gen_cruiser.py`, Nova, Nova V2 and Nova V3 by `tools/gen_nova.py` with the numerals of `tools/make_nova_font.py`, Blades by `tools/gen_blades.py` with the numerals of `tools/make_blade_font.py`. How the engine works: [docs/DEVELOPING.md](docs/DEVELOPING.md).

## Licence and credits

MIT, see [LICENSE](LICENSE). The app and its engine are by bimmer-lab; the build kit is by cauliflowermossgrape; cluster-render is by Robert Nisipeanu; the typeface is Barlow (SIL Open Font License). Details: [NOTICE](apps/my_cluster/NOTICE). Not connected with BMW or any other car maker.
