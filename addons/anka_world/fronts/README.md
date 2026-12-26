# fronts

Fronts and roofs for every building of a town, from outlines and heights alone: balconies, recessed windows, rooms behind the glass that light up at night, shops, party
walls, tiled roofs, tanks and plant rooms. Metres, y up. No style, colour, name or place is in here: they are data. `tools/fronts` makes the records.

```gdscript
const Fronts := preload("res://addons/anka_world/fronts/fronts.gd")

func _ready():
	fronts = Fronts.new()
	add_child(fronts)
	fronts.setup(styles, "res://data/fronts", scans)     # styles: the dictionary that the records were made with. scans: environment/scanned.gd, or null
	fronts.fill(camera.position)                         # everything near, at once

func _process(_dt):
	fronts.follow(camera.position)                       # builds the next section on another thread, drops far ones

func new_hour():
	fronts.light(rig.sky_light() + rig.sun_light() * 0.25, rig.sun_direction, 0.5, 1.0)    # the share of rooms with a lamp on, and how far the lights on the outside are up
```

A town by `streets/town.gd` draws plain walls and roofs in the same places. Take the finishes `wall` and `roof` out of each section that `came`, or both will flicker.
Feet and cars keep the town's outlines: balconies stop nobody.

## How it works

| File | Is |
| --- | --- |
| `fronts.gd` | What is shown where |
| `cells.gd` | One cell as geometry: a wall, its opening, frame, glass, slab, rail. Also the bodies on roofs |
| `cell.gdshader`, `clear.gdshader` | Draw those cells. Rails are blended, everything else is solid |
| `shell.gdshader` | Draws a whole strip as one quad and works out each cell, with the depth of its opening |
| `front.gdshaderinc` | Paint, scanned skins, grime, rooms and shops behind glass |

A wall is cut into upright **strips**, each one **kind** of cell repeated up some storeys. A record of 20 numbers holds a strip: place, kind, palette, storeys, size and a
seed. It serves twice. The whole town is always there as one quad a strip, 2 triangles, with parallax rooms. Within `near` metres across the ground (110 unless set)
the strips are cells of real geometry, about 60 to 200 triangles each. Both shaders measure the distance to the foot of the strip, so exactly one of the two is
drawn, also in the shadow pass. Windows, curtains and lamps come from the same seed on both sides and stay when somebody comes closer.

Every point of a cell is a share of its size plus metres. So a kind has one mesh for every width and height, and a frame stays 5 cm wide.

## Styles

One dictionary, usually a JSON file:

- `skins`: how a finish reflects. `metres`, `rough`, `metal`, and with `scan` a surface of `tools/polyhaven.py`, `own` being the share of its own colour that shows and `mean` its mean linear colour, so that paint keeps the colour that was measured. At most 12.
- `palettes`: for each slot a colour (sRGB as a hex text) and a skin. Slots: `wall accent trim frame rail base roof sign door louvre glass clear deck plant steel light led led b`. Glass, clear and the lights name no skin. Glass says what share it mirrors seen straight on: 0.12 for two plain panes, 0.3 for a coated curtain wall. `lived` from 0 to 1 is how many of its rooms ever have a light on, `age` from 0 to 1 how long rain has run down its paint, `flood` how strongly lamps on the ground shine up it at night in the colour of `light`. `like` takes over from another palette.
- `kinds`: cells. `left right sill head` cut the opening, `deep` sets it back, `out` hangs a balcony in front, `rail` is `glass`, `bars`, `solid` or `balusters`, `back` is `glass`, `louvre`, `shutter` or `blind`, which is a plain wall. `cheeks` 0 leaves out the side walls of the opening, for a recess behind pillars that runs on from cell to cell. `courses` cuts grooves across the wall every so many metres, `flutes` up a pilaster, and `panel` sets a framed lattice under the window. `pleat` with `pleat_high` folds a `blind` cell into sails of `wall` and `accent`. `proud` moves the whole cell out of the wall, for piers and bays. `line` and `line_top` are strips of light along its left edge and its top, `led_wide` and `led_high` the spacing of points of light on glass, every second row half a step aside. They shine by the last number of `light()`. `pleat` folds a blind wall like sails. `cells.gd` lists the rest with what is usual. With `body` a kind is a thing on a roof: `box`, `hip` (`inset` 0 is a gable), `shed`, `lean` (a roof with one slope, up from its front, on walls that are there already), `canopy`, `tank`.
  For classical fronts a kind may also have:

| Words | Make |
| --- | --- |
| `pilaster`, `pilaster_out`, `capital`, `plinth` | A flat pillar on the left edge of the cell, half of it in the cell before. Give two neighbours the same and it is whole |
| `ribs`, `rib`, `rib_wide` | So many flat pillars in the middle of the cell, under one capital |
| `course_at`, `course_high`, `course_out`, `course_slot` | A band across the wall. With `course_out` over 0.5 and `arms` it is a sheet of steel over the shops, on brackets |
| `cornice`, `cornice_out`, `dentil` | Three steps under the head of the cell, with teeth. A balcony of the storey above may stand on it |
| `surround`, `crown`: `flat`, `triangle`, `arch`, `crown_high` | A frame of stone round the opening, and what lies on it |
| `lights`, `lights_up` | Thin bars that cut each pane into so many small lights across, and the window into so many up |
| `slats` | Metres between the grooves of a `shutter`, 0.08 for a rolling one. 0.5 makes the sections of a garage door, and more than the door is high a plain leaf |
| `quoin` | Corner stones, long and short by turns |
| `awning`, `awning_drop` | Cloth over a shop in the stripes of slot 27, on arms |
| `rail: "iron"`, `bracket` | Bellied bars every 0.13 m, and stones under the slab |
| `body: "cone"` | The pointed roof of a round house, from the middle of its square to a circle that fills it |
| `body: "mansard"`, `"dormer"` | A steep roof with `inset` below and `inset_deep` above, and a window in it. In `roof` of a style `"every": 3.0` sets one for each three metres of the front |

  Near by these are geometry with a shadow. As a strip far off they are drawn into the quad, with the shade below them, at no cost in triangles. `dry_coast` has `palazzo` as an example.
- `styles`: see `tools/fronts/README.md`.

A `room` deeper than 7 m is drawn as a shop or an office, less as a home. `shelves` is the share of them with goods.

## Weather, hours, shops

Off until a place asks, so that older ones look as they did:

```gdscript
fronts.weather(1.0, streaks)                         # streaks under sills and roofs, dirty feet, joints, mended render. A wet city up to 2
for mat in fronts.materials(): still.bind(mat)       # environment/field.gd or still.gd: where the ground lies, how high the house is, how much sky it sees
fronts.across(13.0, 9.0, Color("b9ae98"))            # panes mirror a street 13 m away, and goods stand behind shop windows
fronts.goods("res://assets/goods/shops")             # what stands behind panes: shelves and shop fronts by trade. Before signs()
fronts.signs(["CAFE", {"say": "Bakery", "under": "since 1998", "trade": "bakery", "font": "lobster", "look": "letters"}], Fronts.Boards.fonts(FOLDER))   # boards.gd says what else an entry may hold
fronts.open_shops(0.85, 0.3)                         # the share of shutters that are up now, and of bills on blind walls
glow = Glow.new(); add_child(glow); glow.setup(fronts)   # fronts/glow.gd: lit windows light the street. glow.follow(camera.position, cut) each frame after light()
```

- `glow.gd` puts a lamp without a shadow behind each lit pane near the ground within `near` metres (55) of the eye, as strong and in the colour of what the pane shows. It throws light on cars, people and hedges as well as on the pavement.
  A picture shows a window far darker than it is beside a road by night, or it would be a white hole. `strength` makes up for that: 6 in the first place that has it. A shop is a kind whose `room` is deeper than 7 m; `lit` above 1 leaves more of its rooms lit than of the homes around.
- `"signs"` in the styles, the same list as `fronts.signs()` gets, has the baker look for another name where one would hang twice within `signs_sight` metres (40; more on an open road), or two shops of one trade side by side. With few names, or many shops, some still do.

- `fronts.rooms(daylight, tones, floors, homes, afar)`: how light rooms are by day, which share of lamps is warm, middling and white, which share of whole storeys is dark, how many lamps of a home burn beside those of `light()`, and how much a lit window
  gives beyond the size of a pixel. A window a kilometre off is smaller than one, so its light went missing and towers were black. A pack says all of it in `night` and `walls.daylight`.
- `fronts.boxes(outlines)`: past `shade` metres a house throws the shadow of a plain box, two triangles for each wall. `finish/` calls it with `footing.outlines`. With `together`, cells more than `tall` metres (24) over the ground leave it to the box near by as well.
  Their balconies throw none on the wall then, as past `shade`.
- `"true_colour": true` in the styles reads scans as what they are. **Without it walls with a scan come out too bright**, by about 1 + `own` in the case of pale plaster: their colours were divided by the mean in linear light
  without being linear. It stays off for places that chose their paint by eye with it. Turn it on in new ones.
- What the years do to a wall is said once, in `architecture/wall.gdshaderinc`, for this module and for buildings of their own.
- A `shutter` whose `room` is deeper than 7 m has a shop behind it when it is up.

## Walls that break

`breaks = true` before `setup()` is for `streets/ruins.gd`: `open(place, size)` leaves a stretch of wall out of the picture, 64 at the most, `seen(place, size)` says what colour it had and where its windows were, and `raze(outline)` takes a whole house away. The shaders then throw
pixels away, which costs a graphics card something everywhere, so it is off. What it costs was not measured.

## Limits

- Flat walls only. A leaning or curved wall needs its own model. `facet` folds panes into flat diamonds by their normals, which mirrors show and outlines do not.
- Beyond `near` a balcony that hangs out is drawn as if it were set in, and cornices and pilasters are light and shade on a flat wall: against the sky they have no outline.
- Signs are drawn once at the start, and without a list they are plain boards. The same word may hang twice in a street whose styles do not have the list.
- Goods, bills, mended render and the street in the panes are invented.
- A room behind glass is one cell wide, and its lamps throw light on the street with `glow.gd` only. They have no shadow, so a wall or a hedge does not stop it. A shop behind a shutter that is up throws none. About one room in three hundred is lit without its lamp, or the other way round, as compilers round the dice differently.
- Glass mirrors the sky, not the house across the street.
- A new set of kinds or palettes needs the records made again. `setup` says so.

## Checked

`tests/fronts.py` and `tests/anka_fronts.gd`: a terrace on a slope and a turned glass block with a yard, both invented. Strips cover the walls to a thousandth, look away
from their house, repeat byte for byte, have no window against a neighbour, every triangle of every kind shows its face at three sizes, and far sections go.
`glow.gd`: `tests/anka_fronts.gd` without a screen, and `tests/anka_glow_views.gd` with one, which looks straight at 426 panes of homes, shops and houses with dark storeys, and asks whether those that are drawn lit are those with a lamp, and as bright.
