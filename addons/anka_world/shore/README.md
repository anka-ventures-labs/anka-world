# Atum World shore

Loose dry sand that looks walked on and blown over, and what the last tides
left on the beach, for any coast whose ground is a shader of the game's own.

The folder depends on the environment field in `../environment`, on the cell
hashes in `../vegetation/vegetation.gdshaderinc` and on nothing else: no game
script, data file, asset, coordinate origin or region. A region adapter says
where the sand is, how high the last tide reached, where people come onto
the beach and what lies on it. Malibu's adapter is `godot/malibu/coast.gd`
in the Wanderlust repository, and its ground shader shows the include in
use.

Nothing here is an asset. The wrack is drawn once on the graphics card when
a place loads and kept in memory. So is the relief, unless a place brings
measured relief such as [assets/sand/beach](../../../assets/sand/beach),
which looks better and adds 1.4 MB.

## What it does

| Part | File | Purpose |
| --- | --- | --- |
| Relief | `sand_relief.gd`, `sand_heights.gdshader`, `sand_tread.gdshader`, `sand_ripple.gdshader` | Bakes two repeating squares: sand churned by feet, and wind ripples, from measured heights or drawn. Hands them to every bound material. |
| Sand | `sand.gdshaderinc` | Turns the squares into slope, height, shade and openness for a ground shader, and draws tyre ruts along a line the game supplies. |
| Strand | `strand.gd`, `strand.gdshader` | Draws layers of things in bands of height above a datum, on grids that travel with the eye. |
| Plates | `wrack_plate.gdshader` | Bakes a picture of tangled grass, kelp and broken pieces for flat layers to be cut from. |
| Flotsam | `flotsam.gd` | Generated meshes: a heap of sheets for wrack, a half shell, a piece of driftwood. |
| Bake | `bake.gd` | The draw-once-and-read-back both of the above use. |

## Relief

A beach people use is not smooth. Above the reach of the sea every step
leaves a bowl with a pushed-up rim, later steps land on earlier ones, and
wind and time soften what is left, so dry sand is a field of overlapping
hollows a hand deep with a few crisp prints on top. Where nobody walks, wind
that is strong enough draws ripples a few centimetres apart across its own
direction, and they fork and die out. Value noise shows neither.

`sand_tread.gdshader` draws the first. Steps come in short runs, left and
right alternating about a line, each run with its own heading; a share of
runs follow a preferred direction, which is how a beach is walked along
more than across. A step overwrites what it lands on. Old steps are wide,
shallow and soft, fresh ones narrow and sharp. The square repeats, so its
mean slope is zero. It stores slope in red and green, height in blue and how
much sky a point sees in alpha, in half floats.

`sand_ripple.gdshader` draws the second as wave trains of whole wavelengths
that interfere, which is what makes real ripples fork, with crests sharper
than troughs.

```gdscript
const Relief := preload("res://addons/anka_world/shore/sand_relief.gd")

var relief := Relief.new()
add_child(relief)
relief.setup({"tread_size": 1024})        # any DEFAULTS key
relief.bind(ground_material)              # a material that includes sand.gdshaderinc
# every frame until relief.settling() is false
relief.update()
```

| Key | Default | Meaning |
| --- | --- | --- |
| `tread_size`, `tread_tile` | 1024, 9.6 m | Texels across the trodden square and the metres it covers. |
| `trails`, `tread_seed` | 340, 7 | Runs of steps on the square, and the seed that places them. |
| `along_share`, `along_spread` | 0.55, 0.5 | Share of runs that follow the square's long direction, and how far they stray from it in radians. |
| `ripple_size`, `ripple_tile` | 512, 2.4 m | Texels across the ripple square and the metres it covers. |
| `ripple_waves`, `ripple_height`, `ripple_seed` | 32, 0.0045 m, 3 | Crests across the square, their height and seed. |
| `height_range` | 0.16 m | Height the blue channel spans. |
| `detail` | 1.0 | 0 leaves out parallax and the shadow a print casts: the economy path. |

### Measured relief

```gdscript
relief.setup(Relief.scanned("res://assets/sand/beach", line))
```

The drawn squares are a good stand-in and look drawn beside a scan: no two
real footprints are alike, ripples fork, and a car has been there. `scanned`
takes both squares from a folder that [relief.py](../../../tools/measuring/relief.py)
made. The second argument is a `PackedVector2Array` of points along the
beach on the ground plane, from one end to the other. The road behind it
will do. The sand is then laid in stretches of a few metres that keep their
distance from this line: ruts run with the shore and round its bends, and
as each stretch starts somewhere else in the square, nothing comes back at
even steps. The line may lean up to 80 degrees from the straight way between
its ends. One that turns back on itself is refused, and the sand lies as it
was drawn. It should not bend more tightly than the beach is wide.
`facing(along(line), at)` gives the distance along and off the line for any
place. The third argument is the most texels across, 1024 for a light
profile.

Leave out `anka_sand_ruts` where the scan has ruts of its own.

| Key | Default | Meaning |
| --- | --- | --- |
| `tread_heights`, `tread_span` | none, 0.16 m | A grey picture in place of the drawn square, and the metres its range spans. |
| `ripple_heights`, `ripple_span` | none, 0.16 m | The same for ripples. |
| `shore` | none | The points of the line. Without it two copies lie as before: one straight, one turned 125 degrees. |
| `trade` | 6 m | With a shore, how much of it shows one stretch before the next. `scanned` sets 0.4 of the square. |

`measure(texture, across)` reads a square back as numbers (mean slope,
steepest slope, relief in metres, least openness) and `stats()` reports the
profile and the time the bake took. A headless run has no graphics card: the
squares are level and `settling()` is false at once.

## Sand in a ground shader

```glsl
#include "res://addons/anka_world/shore/sand.gdshaderinc"

AnkaSand sand = anka_sand(world.xz, trodden, rippled, wind, sun, to_eye, near);
```

`trodden` and `rippled` are 0 to 1 and are the game's to decide: how much of
each this point of ground has. `wind` is the unit direction the wind blows
toward on the ground plane, `sun` and `to_eye` are unit world vectors and
`near` fades the costly part out with distance. The result:

| Field | Meaning |
| --- | --- |
| `slope` | Rise per metre along world x and z, to add to the ground's own normal. |
| `height` | Metres above the lowest point of the relief. |
| `open` | Share of the sky the point sees, for ambient light. |
| `shade` | 1 in sun, toward 0 where a rim stands between the point and the sun. |
| `crest` | 1 on ripple crests, where coarse dark grains gather. |

The square would show as a grid if it were laid once. Two copies are laid,
turned and scaled against each other, and the ground trades between them
over a few metres, so no two prints line up along a beach. With a `shore`
they follow it instead, see above. One parallax step
moves the lookup against the view so near prints have depth. `shade` comes
from two taps toward the sun.

A print's shadow is best applied by turning the normal away from the sun by
`1 - shade` and not by darkening the colour or the ambient term: the shadow
then keeps its skylight, as a real one does, and goes blue at a low sun
without anyone painting it.

Also in the include:

- `anka_sand_patch(at, scale)`: value noise from 0 to 1, for lines people
  will look at. The strand uses the same function, so a tide line in the
  ground shader and the things lying on it agree.
- `anka_sand_drift(at, scale)`: three crossing swells, a third of the cost,
  for "here rather than there".
- `anka_sand_ruts(across, along, gauge, fresh, pixel)`: a pair of tyre ruts
  along the line `across = 0`, with tread on a fresh pair. The game supplies
  the line. Returns depth and slope across and along it.

World positions are best kept within a few kilometres of the origin, as a
game that rebases its world does.

## Strand

A tide sorts what it leaves by height: kelp and eelgrass in a line where the
last high water stopped, their broken pieces and chips of shell along it,
pebbles lower down where the backwash drops them, older grey heaps and
driftwood where a storm threw them. A layer is therefore a band of height
above a datum, not a list of places.

```gdscript
const Strand := preload("res://addons/anka_world/shore/strand.gd")
const Flotsam := preload("res://addons/anka_world/shore/flotsam.gd")

var strand := Strand.new()
add_child(strand)
strand.setup({"datum": still_water_height})
var tangle := strand.add_plate({"seed": 11})
var material := strand.add_layer({
	"id": "wrack", "mesh": Flotsam.wrack({"seed": 4}), "plate": tangle,
	"spacing": 2.3, "radius": 34.0,
	"params": {"band": Vector2(1.6, 0.13), "density": 0.6, "size": Vector2(0.7, 2.6)},
})
field.bind(material)          # the environment field supplies ground height
# every frame
strand.update(camera.global_position)
strand.weather(seconds, storm, rain)
```

Each layer is one `MultiMesh` whose instances are slots in a grid round the
eye. The shader turns a slot into whatever the whole-number cell under it
holds, so nothing is stored per place, nothing is rebuilt as the eye moves
and the same thing lies in the same spot whenever the player returns. A slot
with nothing in it collapses to a point before any costly work.

Layer parameters, all uniforms of `strand.gdshader`:

| Parameter | Meaning |
| --- | --- |
| `band` | Height above the datum of the band's middle, and its half width, in metres. |
| `wander` | How far the middle strays in metres of height, and over how many metres of beach. Give the tide line's own figures to lie on it. |
| `density`, `patch_scale`, `patchiness` | Share of cells filled, and how it gathers in drifts. |
| `size`, `size_bias`, `shape` | Least and greatest size in metres, how strongly small ones outnumber large, and stretch and flatness. |
| `sink`, `align`, `comb` | How deep an instance sits, how far it tilts with the ground, and how strongly long things lie along the line the water left them on. |
| `tone_a`, `tone_b`, `rough`, `backlight` | Colour range and surface. |
| `wet_line`, `wet_tone` | Height below which an instance is wet, and what that does to its colour. |
| `sway` | How much wind moves its loose ends. |
| `map`, `map_shift`, `cutoff` | A texture for solid things, or with `plate` the baked picture and its alpha cut. |

`setup` keys: `datum`, `reach` (scales every radius, for an economy
profile) and `shadows`. `counts()` reports layers, slots and the triangles
they would hold if every slot were filled.

## Plates and flotsam

Wrack is thousands of thin crossing strands. As geometry that is either too
many triangles or too few strands to read as a tangle. `add_plate(recipe)`
bakes a picture of one heap instead: curved strands of eelgrass, wide kelp
blades with floats at the root, broken pieces and shell chips thinning
toward the rim, each a circular arc so nothing is straight. `Flotsam.wrack`
builds the low mound of flat sheets the picture is laid on, each sheet
showing it turned a different way, so the eye sees depth and no repeat. One
sheet lying flat is the scatter of broken pieces.

`Flotsam.shell` and `Flotsam.driftwood` are solid meshes about one unit
across. The same recipe and seed always build the same mesh. Faces are wound
clockwise, which is the engine's front.

## Tests

Both need only a project that has `res://addons/anka_world`.

- `godot/tests/anka_shore.gd`, headless: nothing in the folder reaches
  outside the addon or names a place, every shader parses, another game's
  ground shader can include the sand, meshes are repeatable, bounded and
  face the light, and the relief and the strand keep their books in two
  profiles.
- `godot/tests/anka_shore_views.gd`, on a graphics card: two made-up places
  that differ in origin, datum, slope, wind, seeds, square sizes and reach.
  It reads the baked squares as numbers, checks that the squares meet
  themselves at their edges, that trodden and rippled ground differ from
  level ground and from each other, that an unbound material draws level
  sand, and that what the strand draws lies inside its band and nowhere
  else.

## Limits

- The relief is light and shade, not shape: the ground's surface, its
  collision and where a foot lands are unchanged.
- One trodden square serves a whole place. Two turned copies hide the repeat
  on a beach; a much larger open flat seen from high above would show it.
- Ripples keep one wavelength. Real ones lengthen with wind and grain.
- Ruts follow a line the game computes. Nothing here drives a vehicle.
- A plate is one heap seen from above. From a hand's height above the sand
  the sheets can be told apart.
- The strand reads ground height from the environment field, so it draws
  only where the field has been captured.
