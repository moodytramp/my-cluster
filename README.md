# My Cluster

Twenty-three cluster themes for BMW iDrive 7 (MGU), drawn with the engine of [Cluster Themes by bimmer-lab](https://github.com/bimmer-lab/apps). Only these twenty-three are in it.

Blades, Halo, Aura, Dual Glass, Meridian, Vertex, Prism, Facet, Nova, Nova V2, Orbit, Tifosi, Boxer, Grand Tourer, Mirror and Cruiser. Each one changes its colours with the drive mode (Comfort, Sport, Eco Pro). A widget for the iDrive home screen shows the theme on now and opens the app with a tap.

![All themes in Comfort](docs/themes.png)

**Checked on a computer only, not yet on a car.** A theme can fail on a real cluster and leave it black. Try each one parked first, and never rely on it for the speed or a warning.

## Install

1. In the MGU Store, uninstall Cluster Themes if you have it. Both apps draw on the same screen.
2. Install **cluster-render** from the source `robertnisipeanu/idrive-apps`.
3. In Settings, Add source, enter `moodytramp/my-cluster` and install **My Cluster**.
4. Parked, open the app, choose a theme and start it. Every theme is off until you do.

If the cluster stays black: do not drive, stop the app, switch the car off and leave it locked for several minutes.

## Good to know

- The scales are for a diesel: red line from 5000, 6000 at the top, 260 km/h. The numbers on the dials are part of the pictures, so the unit settings do not change them.
- Aura, Dual Glass, Meridian, Vertex, Prism, Nova V2 (in the middle), Halo, Orbit, Boxer and Blades (on the left) show a map only with Waze on Cluster installed and "map in theme" on. Without it they show readings there.
- Halo, Vertex, Prism, Orbit, Boxer and Blades show the song playing and its album cover on the right, as the head unit reports them. Not every source sends a cover: then a note takes its place.
- The app cannot read cruise control, the odometer or the average consumption. The themes show other values in those places.

## Changing a theme

The dial themes Aura, Dual Glass, Meridian, Tifosi, Grand Tourer and Mirror are made by `tools/gen_dials.py`, Boxer by `tools/gen_boxer.py`, Halo by `tools/gen_halo.py`, Vertex and Prism by `tools/gen_map_themes.py`, Facet by `tools/gen_facet.py`, Orbit by `tools/gen_orbit.py`, Cruiser by `tools/gen_cruiser.py`, Nova and Nova V2 by `tools/gen_nova.py` with the numerals of `tools/make_nova_font.py`, Blades by `tools/gen_blades.py` with the numerals of `tools/make_blade_font.py`. How the engine works: [docs/DEVELOPING.md](docs/DEVELOPING.md).

## Licence and credits

MIT, see [LICENSE](LICENSE). The app and its engine are by bimmer-lab; the build kit is by cauliflowermossgrape; cluster-render is by Robert Nisipeanu; the typeface is Barlow (SIL Open Font License). Details: [NOTICE](apps/my_cluster/NOTICE). Not connected with BMW or any other car maker.
