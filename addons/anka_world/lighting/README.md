# anka_world lighting

Sun, sky, ambient light and exposure for Godot 4.7 Forward+ from one clear-sky model. No dependency on a game, its data, its origin or JavaScript. Y is up. Metres and seconds outside, kilometres inside the atmosphere model. Region data is a plain Dictionary with a version number.

| File | Role |
| --- | --- |
| `atmosphere.gd` | RefCounted clear-sky model and solar geometry. Runs headless. The tested reference. |
| `sky_lut.gdshader` | The same model on the GPU. Writes a 192 × 48 half-float table: sun panel, moon panel. |
| `sky.gdshaderinc` | Table lookup, sun and moon discs, stars, cloud decks and aerial perspective for sky and spatial shaders. |
| `air.gdshaderinc` | The air between the eye and what lies far off: `FOG = anka_air(at, CAMERA_POSITION_WORLD)` in any spatial shader that the rig has bound. |
| `sky.gdshader` | Ready-made sky with level ground below the horizon, lit by the rig. The profile's `land` is its reflectance. |
| `clock.gd` | The time at a latitude and season. It passes faster than in life and slower while the sun is low, and `next()` goes on to the next light worth seeing. |
| `light_rig.gd` | Node3D that owns the Sky, Environment, DirectionalLight3D and the table's SubViewport. |
| `foot.gd`, `foot.gdshader` | The dark at the foot of cars, posts, trunks, booths and benches, on whatever ground is there: read from the depth on the screen, one draw for all. Vehicles, planted trees and the posts of `finish/` have it by themselves. |

## Use

```gdscript
const Rig := preload("res://addons/anka_world/lighting/light_rig.gd")
var rig := Rig.new()

func _ready():
	add_child(rig)
	rig.setup({"atmosphere": {"aerosol_depth": 0.1}})
	var world := WorldEnvironment.new()
	world.environment = rig.environment
	add_child(world)

func _process(_delta):
	rig.sun_direction = Rig.Atmosphere.sun_direction(latitude, hour, declination)
	rig.cover = overcast        # 0 to 1
	rig.haze = low_haze         # 0 to 1
	rig.sun_access = 1.0        # share of the disc terrain leaves visible
	rig.time = seconds          # cloud drift
	rig.update_light()          # every frame, cheap
	if sky_should_change:
		rig.update_sky()        # refreshes the radiance cubemap
```

`sun_direction` has X east, Y up and Z south. Rotate it if a region's axes differ. `update_light()` solves the model again only when the sun, haze or cover has moved. `update_sky()` redraws the table only when the sun or haze has moved, and otherwise just advances the clouds. A place whose light never changes calls both once.

`even_sky`, false unless a place says so, is how matt surfaces get the light of the sky. The renderer's quick way is wrong for them. Patches in the open, over land that sends back a fifth, against the sum of what can be seen from there:

| | level | upright | downwards | upright of the level one |
|---|---|---|---|---|
| closed sky, should | 0.53 | 0.26 | 0.10 | 0.49 to 0.50 |
| closed sky, quick | 0.56 | 0.22 | 0.11 | 0.39 |
| closed sky, `even_sky` | 0.51 | 0.27 | 0.11 | 0.52 |
| low sun, facing it: should, quick, even | | 1.5, 2.2, 1.6 | | |

White fronts under cloud come out a fifth too dark in the quick way, and no paint mends that. New places take `rig.setup({"even_sky": true})`. After a leap in time, seven pictures go by until surfaces have the new light, and none when the light is set once at the start.
On a processor that draws in software the whole of it took a third of the quick way, 109 ms instead of 299 to 324. No real card has been asked. The sky that polished things mirror has half the edge.
`land` is what the ground around sends back. `finish.land()` reckons it from the tones and the room of what lies in a town.

`rig.depth("full")` adds shade where things meet and light that they throw at each other, out of what is on the screen. Nobody has it unasked, but `finish.sky()` asks for its places. `"both"` adds a finer second shade, `"light"` and `"none"` have nothing. Call `rig.aboard(true)` while
the eye sits where light is worked out in another way, as car.gd does. It fades with `rig.day` and is off by night. What is behind the eye or hidden throws nothing, so shade changes a little at the rim of the picture. Glass and other clear things get none.

`bounce_day` is the light that sunlit surroundings send back into the shade. Under cloud the rig dims it and turns it grey.

A region that draws open water, surveyed ridge lines or anything else at the horizon writes its own `sky()` around the include and passes that shader as the second argument of `setup()`. Other materials that include `sky.gdshaderinc` call `rig.bind(material)` once, are held only as long as somebody else holds them, and then read the same sky through `anka_sky()`, `anka_atmosphere()` and `anka_aerial()`.

`set_clouds(low, high)` takes two fair-weather decks seen from below, either of which may be null. Each drifts over the viewer with its own wind and height, and cloud forms and dissolves on the way, so the sky is never one picture sliding past. Sunlight reaches each deck through the air at its own height. Low cloud goes grey while high cloud is still lit from under the horizon, which is what makes a violet afterglow.

Make a deck from any HDR sky photograph with `tools/cloud_deck.py`, which flattens the dome and stores cover, shade and core in red, green and blue. Keep it lossless: the chroma blocks of a lossy WebP or JPEG speckle the edges.

`set_overcast()` takes an equirectangular image of a full deck. Without one an overcast sky is the plain grey of the CIE standard overcast sky. Without fair-weather decks a clear sky is cloudless.

The clouds move on one global shader value, `anka_cloud_clock`. Declare it in `project.godot`, or shaders that load before the rig will not compile:

```ini
[shader_globals]
anka_cloud_clock={"type": "float", "value": 0.0}
```

`overcast_gain`, 1.3 unless a place says otherwise, is how much brighter a closed sky is shown than the metered light of that hour alone. It changes nothing by sun and nothing by night. A camera opens further than our 1.3: set it where photographs of the
place under a closed sky are at hand, `rig.setup({"overcast_gain": 2.0})`, and never by one alone, for each phone exposes in its own way. In ten pictures of Ocean Park in Hanoi the road had 0.09 to 0.54 of white. Take the middle of the road
and of a white wall over all of them. If one gain cannot fit both, the colours of the place are off, and not its light.

`glow_meter` lets the exposure heed a sunset as a camera pointed at it would. At 0 the ground alone sets it. At 1 the colour stays and the land goes darker.

## Haze

Clear air is what the defaults are for. Over a city or a plain with an aerosol depth above 0.2 they draw a sky that is far too dark and too blue, because light that haze scatters more than
once is only guessed. Ask for the real thing:

```gdscript
rig.setup({"distance": 1.0, "land": Vector3(0.17, 0.17, 0.13), "atmosphere": {"scattering": 2, "aerosol_depth": 0.55, "aerosol_angstrom": 1.34,
	"aerosol_albedo": 0.84, "mie_anisotropy": 0.65, "mie_height": 0.8, "ground": Vector3(0.17, 0.17, 0.13)}})
```

- `scattering` 2 follows light through air, haze and off the land as often as it goes, solved at nine heights at once. It costs 0.2 s when the place opens, on one core of a server, and nothing afterwards.
- `aerosol_angstrom` is how much more haze takes from blue than from red. City smoke has 1.2 to 1.6. AERONET gives it beside the depth, the albedo and the asymmetry.
- `mie_height` in km: a shallow layer of the same depth is thicker at the ground. One sees 3.9 times `mie_height / aerosol_depth` kilometres.
- `distance` 1 draws the same air between the eye and everything else, as Godot's fog. That has one density for all colours and one colour for the whole picture: that of the horizon where
  the eye looks, so set `rig.toward = -camera.global_basis.z` each frame. A material of your own that reaches the horizon, such as wide fields, does it exactly: include `sky.gdshaderinc`, call `rig.bind(material)`, and
  `FOG = anka_distance((INV_VIEW_MATRIX * vec4(VERTEX, 0.0)).xyz, length(VERTEX))`.

`tests/sky_photons.py` counts photons one by one for the same air. With the sun at 32° and a depth of 0.45 the default model has 0.3 of the red and 0.5 of the green low in the sky at right angles to the sun. Scattering 2
is within 15 % everywhere outside the glow of the sun, and within 5 % on the mean. At a depth of 0.55 it is within 21 % of the count with the sun at 32° or 12°. Within some 45° of the sun and near the horizon it is up to 28 % too dark. With the sun
at 4° red at the horizon is up to 45 % too bright, but there the count, over flat land, is no judge either. Twilight was not compared.

## Units

Radiance is display referred. A white surface facing the sun has the radiance of the sun's `light_energy`, and the sky is in the same units, so the ratio between sunlight and skylight is the model's. `adaptation` then scales both the way an eye or camera would as the light falls, without touching local lamps. The profile keys and their defaults are documented where they are declared in `light_rig.gd` and `atmosphere.gd`.

## What is modelled and what is not

Rayleigh and aerosol single scattering with a spherical planet shadow, ozone as a thin shell, a tinted second-order term, an optional shallow haze layer, exposure adaptation, a fixed moon and procedural stars. Aerosol optical depth is the one number worth taking from a measurement for a new region.

Not modelled: volumetric cloud or cloud shadow on the ground, light shafts, refraction at the horizon, moon phase or motion, date-accurate stars, altitude above a few hundred metres, and physical light units. The solar disc is far dimmer than the real one so glow filters keep working. Under full overcast the directional light is off.

## Checks

In the source repository, `godot/tests/anka_lighting.gd` runs the model and the rig for two data-only regions without a renderer. `godot/tests/anka_lighting_views.gd` renders both regions in an empty project that contains only this addon.

A sky shader that reads `POSITION` has its radiance cubemap rebuilt every frame the camera moves. Pass eye height as a uniform, as `sky.gdshader` does.

## Twilight response

The optional profile setting `twilight: 2` blends sky and fill energy separately over a logarithmic light meter. It affects all consumers of the daylight fraction, including stars and moonlight. Use a positive night meter. At zero ambient energy the rig retains the night sky fraction. The default remains version 1 until validation in motion. Run tests/anka_dusk.gd for clear equinox and hazy winter sweeps.

## Indoors

`local_level` is daylight where the eye is as a share of daylight outside, one by default. Below one, exposure opens by the same adaptation rule that follows the hour, and fades out at night when the lamps set the level everywhere. `environment/room.gd` supplies it. `sun_light()` and `sky_light()` report the light after `update_light()` for anything that solves its own bounce.

## The dark at the foot of things

`foot.gdshader` reads the depth on the screen. Drawn and compared: MSAA off and 4x, 4x at 0.67 of the size, a mirror's own small picture, a wet road with screen reflections, and the browser's renderer, where it does not know the sun.

**Not proven: MSAA 2x.** The driver that draws in software showed no dark at all there, and its edges were as without MSAA, so it may have no 2x. Before a place ships 2x, look at a parked car on a real card, by day under a closed sky. The road under it has to be nearly black, as with 4x, and no light line one pixel wide may run along its sills, its tyres or the kerb. If the dark is missing, take 4x or none.
