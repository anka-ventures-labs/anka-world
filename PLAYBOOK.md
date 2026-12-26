# Atum World · building another world

**Every meaningful improvement should become reusable wherever physically appropriate.** Each project consumes a tested foundation and returns better systems, assets, recipes or tests. Success means another authorized team can reproduce the result from authorized inputs, then change location or era without copying a game.

This playbook is for studio projects and other consumers authorized by the rights holder. The [license](LICENSE) applies. The current modules cover parts of it. Generating a finished world from a location and date alone remains a goal.

The [standing rules](AGENTS.md) hold in every place without being repeated. Read them first, then the [lessons](LESSONS.md) and the [sources](SOURCES.md).

## 0. Start the place

```sh
git -C atum-world fetch origin
python3 atum-world/starter/new.py "Name of the place" FOLDER
```

That gives a small game that already has what every place needs: light from its latitude, a clock, rain, somebody to walk, keys with their hints and a full guide, photographs, saves, a slot
for music, tests, fixed views and a Mac app. With a mapped town and the shared car and sounds it also has traffic, a car to get into, self-driving, and everything can be heard. It carries a pinned copy of the
engine, of `tools/` and of these rules, so a new session needs no briefing. Its `AGENTS.md` says what to read and which checks to run.

| Tool, in a place under `atum/tools/play/` | Does |
| --- | --- |
| `engine.py`, at the root of a place | Pins a commit of the engine, takes a newer one, notices edits to the copy |
| `check.py` | Runs a list of Godot tests in a copy with its own user folder, several parts side by side if wanted. Catches silent script errors and hangs |
| `verify_views.py` | Refuses captured views that are blank, flat, missing, repeated or not what was recorded |
| `compare_views.py` | Says how far a change moved each fixed view, shows those side by side, and fails if one moved that should not |
| `store.py` | Large data of a place outside Git: `put` packs it into a folder, such as one of a cloud drive, `get` brings the same bytes back, `check` compares. Only the list with the hashes is in Git |
| `package_mac.py` | A signed Mac app with everybody's credits and licences beside it, and a list of files it would lack |
| `stream/serve.mjs` | Runs the game here and lets somebody play it in a browser on your private network, on a phone too. The quickest way to have a build looked at |

A place started before 24 December 2026 takes the new `engine.py` once by hand after its next upgrade: `cp atum/tools/play/engine.py engine.py`. From then on
it renews itself. The starter's own files are yours and do not change by themselves: compare your `game/` with `starter/place/game/` of the newer engine and take over what you want.

### Assets, ready to use

```sh
python3 engine.py add ENGINE assets/cars/model_y                                 # a car, 40 recorded sounds, cloud decks: see assets/README.md
python3 atum/tools/polyhaven.py find pavement                                    # any scanned surface, thing or sky, with its true size
python3 atum/tools/polyhaven.py get game/assets/scans pavement_02 asphalt_02 boulder_01
python3 atum/tools/scan_model.py game/assets/scans game/assets/rocks boulder_01      # a scanned model of 60,000 triangles or more, made light
godot --headless --path game --import
```

```gdscript
var scans := preload("res://addons/anka_world/environment/scanned.gd").open("res://assets/scans")
kerb.material_override = scans.surface("pavement_02")     # laid out at the size it was scanned
```

A trial place had the car standing between a plaster and a brick wall on cracked asphalt within a few minutes. A library scan is a stand-in until a
photograph of the real street says that it looks like this.

### Real streets

```sh
cd atum && npm ci --prefix tools/streets
python3 -m tools.streets.fetch ../sources/map SOUTH WEST NORTH EAST
echo '{"side": "left"}' > ../sources/map/rules.json
python3 -m tools.streets.build ../sources/map ../game/data/town ../sources/map/rules.json
```

With `python3 engine.py add ENGINE assets/cars/model_y` and `assets/sounds/everyday` there is a car at the kerb, traffic, and sound.

The starter then stands in the mapped town: streets with kerbs, pavements, paint and crossings, buildings in their outlines, a ground to walk on, and
lanes for traffic. Tried on parts of Naples, Malibu, London, Saigon and Amsterdam. The map gives the plan. Widths, heights and every house front still have to
be measured from photographs: [tools/streets](tools/streets/README.md) says in which order and where the numbers go, and
[streets](addons/anka_world/streets/README.md) how to show, walk and drive it.

### Not here yet

These work in Wanderlust (Malibu) and are on their way here. Until a row is gone, do not write a second one from nothing: read the first, and move
the general part here with the place that needs it. Say so in a pull request first, since several projects build here.

| Need | Where it works today | What must change on the way |
| --- | --- | --- |
| Parking in a bay with the rear camera, turning round in a narrow road, battery and charging | `godot/malibu/motor.gd`, `parking.gd`, `road.gd`, `game.gd` | Bays are written into the one road |
| Ground under shoes baked from any drawn mesh, such as rocks or a pier | `godot/footing.gd` | Rows along one road. `streets/footing.gd` reads a grid, `walking/plant.gd` sets the shoes |
| People: bodies, clothes, captured clips, sitting, buying, getting in and out | `godot/people.mjs`, `boarding.mjs`, `godot/malibu/people.gd` | Seats and counters are written in the code. The bake needs Node |
| Plants and trees as shapes, café and pier props | `src/assets/trees/`, `godot/malibu/flora.gd`, `waterfront.gd` | Cut for one coast. Scanned plants are a `tools/polyhaven.py` away |

Nobody has made rows of narrow houses from photographs, overhead wires, street stalls or crowds on a pavement yet. Riders of motorbikes have lanes and manners in
`streets/traffic.gd`, but no bodies.

## 1. Define a small playable route

Choose two contrasting sites, a route between them and one everyday action. Specify the era, season, weather range, supported hardware and lower-cost tier. Record what should be seen, heard and felt at human and vehicle speeds. Establish the previous approved build and real-world reference set before changing the scene.

## 2. Assemble a versioned content pack in the consumer

Record these inputs alongside the game's build recipe. Keep a stable ID for each entity across rebakes.

| Input | Record |
| --- | --- |
| Geography and time | Geographic bounds, projection, local origin, units, vertical datum, road profiles, seasonal sun path, local clock and historical changes |
| Sources | Creator, source URL or private reference ID, date, license and permitted uses, attribution, checksum, spatial alignment and uncertainty |
| Subjects | Dimensions, pivots, material maps, interaction anchors, collision, animation, sound and level of detail |
| Rules | Traffic side, accessibility, language, culture, era, game-specific tuning and narrative |
| Reproduction | Engine SHA, Godot version, converter versions, ordered commands, deterministic seeds, asset digests and offline dependencies |

Label each input as local measurement, proxy, inference or reference only. Give derived assets their source chain. Keep private material and restricted photos out of shared repositories and builds. Contribute reusable assets only where distribution and reuse rights are documented.

## 3. Build from shared systems

The table goes by what a place wants. Every module in one line, and which may need which: `addons/anka_world/README.md`.

Copy the pinned addon as described in the [README](README.md). The stable Godot resource path remains `res://addons/anka_world/` across the repository rename. Run `GODOT=/absolute/path/to/godot tests/run.sh` from the engine root. Keep one geometry definition for the visible surface, contact, interaction and audio boundaries. Check the first playable route before filling out the district.

| System | Reuse | Supply per project |
| --- | --- | --- |
| Lighting | Solar geometry, atmospheric scattering, sky tables, exposure and ambient response | Regional air, cloud registration, time and weather inputs |
| Materials and environment | Surface response, canopy occlusion, foliage and ground shading | Local scans, palettes, material assignments, wear and placement |
| Rooms and canopies | Bounced light, lamps by day and night, and an eye that adapts at the door | One record per building type: boxes of air, lamp positions and levels, surface colours |
| People | Skin, hair, eyes and cloth shading, maps from a character's own textures, baked shade and garments cut to the body | Licensed characters, a map spec per character, clothing measurements and colours, animation and behaviour |
| Display | The whole panel on a Retina screen, with 3D drawn at one pixel a point and rebuilt by an upscaler | The window size in points and `allow_hidpi` in the project |
| Streets | Plan, kerbs, paint, crossings, building outlines, footing and lanes from the map, shown in sections, traffic that gives way, and the player's car by hand and by itself | The box, the driving side, regional rules, measured widths and heights, finishes, house fronts, a count of who drives |
| Lights and crossings | Masts, heads, walk signs and buttons in the sizes of a road authority, their timing, hundreds of street lamps, people who press the button and cross with recorded steps. See [streets](addons/anka_world/streets/README.md) | Where they stand and how far their arms reach, the speed of the road, the ways that people come |
| Houses and their fronts | Walls of cells with windows, garages, balconies, roofs and rooms behind the glass, thousands at once, names over the shops, light from lit windows on the street (`fronts/glow.gd`), and bodies with roofs out of a laser survey. See [fronts](addons/anka_world/fronts/README.md) and [tools/houses](tools/houses/README.md) | Outlines, points, an aerial photograph, a style for the place |
| Open country | Hills, coast, sea and roads graded into surveyed ground, an arch bridge and a rock shed from their measures, trees and scrub where a laser saw them, ranges as far as one sees, waterfalls, and the air before them. See [tools/landscape](tools/landscape/README.md) | The box, addresses of the surveys, which plants grow there, measures of the bridge, the sea's level and swell |
| Long roads | A road cut into stretches with all their plans written by a tool, read while one drives, and a world whose zero moves along so that nothing shakes. See [onward](addons/anka_world/onward/README.md) | The numbers of the road, the first stretch made with care, the ids of the others |
| Architecture | Frames, panes, entrance shadows and window emission | Footprints, storeys, occupancy and period details |
| Coast and vegetation | Shore shading, scanned sand, two beach plants, plant kits and cover recipes | Tides, surveyed shore, species, density and season |
| Car parks | Ground, kerbs, stalls and paint with their real slopes and stains, cars that stand in them, whole nearby and light further off | An outline over an aerial photograph, a survey if there is one, how full it is, the colours beside each other |
| Stones | Scanned boulders at measured places and sizes, wet up to the tide | Rows from a laser survey or a photograph, the ground, the tones of the local stone |
| Cars | A whole car from its folder: paint, glass, lamps, springs, cabin, mirrors, wipers and wet glass, contact and recovery, and traffic drawn with such cars. See [vehicles](addons/anka_world/vehicles/README.md) | Photographs and published sizes, a sheet of parts and finishes, paints that are common there, a number plate |
| Rain | Falling drops, ground and walls that get wet and dry, puddles, an overcast sky, roofs that shelter. See [weather](addons/anka_world/weather/README.md) | When and how hard it rains, which surfaces drain, roof geometry |
| Props, water and boats | Benches, lamps, sloops and packs from dimensions, hulls that ride the drawn waves, averaged ripples | Photographs and published sizes, moorings, wind and swell |
| Cabins, cameras and keys | Light through measured glass, a follow boom for rooms, prompts and key lists | Glass corners, wall tests, words and actions |
| Handling | Doors, sliding panels, curtains that hang free, are tied back or let daylight through, taps, seats and things to pick up, with the rules that keep them out of walls and walkers | The model's nodes, points and colliders, the prompts' look and the keys |
| Walking | A body moved by keys or by a tap on the floor, its way round things and through doors, low steps, jumps, shoes on uneven ground, gait and an eye that follows | Floors, blocks, the moving leaves, the start, the keys and where the eye looks |
| Measuring | What a finger points at, a tape that finds corners and straightens, and a verdict on furniture: room, doors, the open side and the way to it | The model's triangles by thing, floors, things, doors and panels, the pieces on offer, the words and the buttons |
| The view out of a window | Neighbours, trees, roads and the land or the roofs to the horizon for a room that is high up, drawn from a page of numbers, with true parallax and the light of the hour. See [tools/outlook](tools/outlook/README.md), which also says when to take the streets or the open country instead | Where the windows are and how high, boxes for the neighbours, what lies on the ground, and what differs from country to country: the side they drive on, cars, houses, roofs, leaves |
| Furnished rooms | Walls, openings, kitchens, bathrooms, furniture and small things from numbers: 88 kinds in many styles, with seats, doors, blocks, the walking grid and baked light. See [tools/interior](tools/interior/README.md) | A plan in metres, what stands where, finishes as class and colour, and what this place has that others do not |
| Baked room light | Sky, lamps in their colours and all bounces in two pictures per page, for browsers and phones, the shader that reads them, a check for steps and dark edges, and reflection boxes that mix in an L-shaped room | Surfaces with their colours, lamp places, the sky, which things move, and the pictures of the reflections |
| Weapons | 47 weapons and what they need: bullets, pellets, rockets and grenades with travel time, blasts lessened by cover, smoke that hides, single to automatic fire, every kind of action and reload, recoil, moving parts, flash and cases, how a gun is held, breathes and kicks, the picture through a scope, what a hit looks like on each surface, how a shot is heard near and far, swings of hand weapons that chain, strike and are parried, and two arms that hold and work all of it. Tools that dress open models | What a hit does, the stance, whose arms, keys, and the credit of every model shipped. [ROSTER.md](tools/weapons/ROSTER.md) says which are weak |
| Things that break | Panes, crates, brick walls, slabs and boards that come apart where they are hit, by blow, blast, fall or their own weight: `breaking`. Needs Jolt | What a thing is made of and where it is held, the materials of face and break, dust, sound and who gets hurt |
| People who are hit | They rock, step to catch themselves, fall, get up the way they lie, hold where it hurts, limp and die: `reacting`, with recorded get-ups and limps in `assets/walkers`. Needs Jolt | What a blow does to whom, a skeleton with humanoid bone names, clips if the shared ones do not suit, sound |
| Wrecks | Cars that are pushed in as crash tests measured it, with broken glass, lamps and tyres, and how they drive after that: `vehicles/wreck.gd`, `streets/wrecks.gd` | How strong each of your cars is, whether a car can die |
| Ruins | Houses of a town that lose walls, storeys or all of themselves to explosions and cars, with rooms behind the holes, walked and driven into: `streets/ruins.gd` | What the walls are, which houses stand on columns, who gets hurt |
| Blows | One way to tell whatever is hit, for bullets, blades, grenades and cars, one list of what things are made of, bodies for towns and cars, and what a car does to people and walls: `blow.gd`, `matter.json`, `weapons/lands.gd`, `streets/solid.gd`, `hulls.gd` and `bumps.gd` | What your houses are built of, how much somebody bears, what a hit counts for |
| Finishes | Paint, glass, trim, lamps, printed faces and seats, put on a model by the names of its parts. See [dressing](addons/anka_world/dressing/README.md) | A sheet that says what each finish is |
| Fixtures | A charging post and a petrol pump, and one script that stands such things in a place, with parts that come and go, pictures of the place's own and lamps that follow the night. See [assets](assets/README.md) | Where they stand, prices and names, who uses them |
| Closed solids | Cups, vases, basins, boards and handles as watertight meshes with a real inside, and a check that finds the ones without | Profiles, wall thickness and finishes |
| Sound | Banks made from recordings with their credits, continuous beds, passing cars timed to the drawn car, footsteps from the pose, outdoors heard through glass, surf along the real shore as loud as its waves are high, and birds that live somewhere | Licensed recordings and a recipe, levels in dB(A), and which event plays what |
| Quality lab | Camera measurements, capture records, image comparisons, and the exposure and white balance that photographs have ([look.py](tools/measuring/README.md)) | Route, reference frames, motion paths and acceptance criteria |

Start each visible thing from a photograph, a scan, a survey or a published dimension, and write the source beside the number. The first playtest of Malibu found that the parts players called odd (hovering boats, a sitter inside a bench, a plastic cabin, a still sky) were the parts made by eye. Compare drawn frames with photographs of the same kind of place before calling them finished.

### Street fixtures from photographs

Posts, pumps, machines and signs of a real make are the same everywhere, and people know them. Do not build one from boxes, and do not build one twice: look in
[assets](assets/README.md) first. For a missing one, two or three open photographs and one known length are enough, and it takes about an hour:

1. Find pictures of the **same model** at different places. Commons and Openverse have them under the street's or the shop's name, more often than under the maker's.
2. Mark corners at both ends of everything you want to know, solve ([tools/solids](tools/solids/README.md)), and flatten the faces into drawings.
3. Write the shape as rules over the measures, shade and pack it. What is printed or lit is one picture, made by a script, so that a place has its own prices and names.
4. Draw it through the solved cameras and lay it beside the photographs. Errors that no mark showed appear here.
5. Take depths and scale from a second source, and write down which of them is weak. A maker's name goes on a part of its own, so that it can be left out.

[recipes/forecourt](recipes/forecourt/README.md) is the example.

### The other cars on the road

```sh
python3 engine.py add ENGINE assets/cars/volvo_s90      # and it is in the traffic
python3 engine.py add ENGINE assets/people/rocketbox    # and people drive the cars
```

### People who stand about

```sh
python3 engine.py add ENGINE assets/people/lookout      # ten visitors with recorded motions
```

The starter stands them where `game/data/people.json` says. Take the places from a photograph as you do for parked cars (`tools/measuring/along.py`: `who` and `habits` in a mark go along), or
write down that you chose them. Those who talk stand about a metre apart and face each other. Whoever takes a picture faces what everybody comes for.

**A beach, a park, a market** has dozens of people and their things, and they are where they are for reasons nobody can invent. Read them off a photograph of a full day
([tools/measuring](tools/measuring/README.md)), let `tools/people/gathering.py` make a day of it, put it into `game/data/gathering.json` and add `assets/people/chairs` and `assets/people/lookout`. The starter fills and empties the place by the hour.

Every car folder beside the player's own joins the traffic, as often and in the colours that its sheet says. [assets](assets/README.md) lists what there is. For a car that is
missing, look for an openly licensed model and write a recipe: [tools/vehicles](tools/vehicles/README.md). Then add it to the engine, not to the place, so that the next place has it
too. `tools/vehicles/plates.py` draws the number plates of your country. Traffic is a large part of what tells one country from another: count what passes in a street video of the place before choosing.

### Rooms that one can enter

1. Measure or trace the plan. Room edges run along the middle of the walls. Write it down as [tools/interior](tools/interior/README.md) says, first without furniture, and walk through it.
2. Take each piece of furniture from a photograph: its kind and style from the [catalogue](tools/interior/CATALOG.md), then its measured size. What the catalogue lacks is an `assembly` or an archetype of its own, given back here.
3. Colours come last, from a photograph with something white in it. Get the scanned wood with `tools/polyhaven.py` before judging any.
4. Bake a draft, look at every room, and only then bake for the game.

The defaults are a neutral home of today. A café, a cabin or a house of 1900 looks wrong with them until its heights, skirtings, doors and finishes are its own.

### Rocks where they really are

Rocks are not decoration to scatter. An aerial photograph says where there are any, and a public laser survey of ten points a square metre shows each one. In Malibu
727 stones came out of 13 seconds of download, and they showed that 20 of the 23 reefs once spread evenly along the sand lay where there is no stone at all.

[tools/measuring](tools/measuring/README.md) has the steps, [stones](addons/anka_world/stones/README.md) lays them. The same points hold walls, kerbs, posts and steps.

### Hills and coasts

[tools/landscape](tools/landscape/README.md) has eleven steps from public surveys to a drive along a coast. The first, Bixby Creek, went from an empty folder to a car on the bridge within a day, and nothing of its ground was
drawn by hand. Do them in this order, because each stands on the one before: heights, roads over the photograph, bridges, colour, plants, hills beyond. Look at the
place beside photographs after every step, and drive through it as soon as there is a road.

### From one place to the next

A second place on the same road is not a second game. Make the first with care, write its line and style into `onward.json`, and let [onward.py](tools/landscape/README.md) write the plans of the next ones.
The step south from Bixby Creek, 4 km with a bridge of 1953 out of the national inventory, needed no measuring by hand. Then drive over the line both ways, by hand and by itself, on foot, and out of a saved game, and lay the two sides
beside each other in numbers: `tests/anka_onward.gd` shows how.

What people come to see stands on such a road too: an arch, a shed for falling rock, a waterfall. Each has its maker already (`bridge.py`, `gallery.py`, `falls.py`), which wants only its measures: from laser points what the sky sees, from the builders' own journal what it does not, and a
photograph to check against.

After every build lay a ruler down the whole road: `python3 -m tools.streets.profile` names each piece that is missing and each place steeper than a road can be. No picture from beside a bridge shows that its last metres dive.

### The sea along a coast

Give the swell its way, length and height out at sea, and run `tools/landscape/swell.py` over the whole road after the ground of a stretch is built: all of them are one sea. Then look from a height straight down at the coast, not only along the beach from the road: whether breakers lie along the shore or across it
one sees from above at once, and hardly from the sand. After a change of the swell or of the bed run it again.

### Water that falls

1. Fetch the laser points around it with `tools/measuring/lidar.py`. The edge, the foot and both heights are in them, and what people write about a fall is often rounded.
2. Measure how broad it is on a photograph from in front, with its height as the ruler, at five or six places from top to bottom. A photograph without a free licence may be looked at and measured, never packed.
3. Choose the flow so that the density comes out as on that photograph: white where nothing is seen through it, half clear at the foot of a thin one. Say in the plan that it is a guess, unless there is a gauge.
4. Run `falls.py` before `growth.py`, or bushes stand in the water. Then look from in front, from where visitors look, and from three steps away. The last one shows what the others hide.

### Sand, and what grows on it

1. Look at the beach from above, over several years: where feet and cars go, where nobody walks, where plants stand.
2. `assets/sand/beach` has scanned footprints, ruts and wind ripples in metres, and `shore/sand_relief.gd` lays them along the shore. Footprints belong where people walk, ripples
   to the quiet stretches. Another surface: `tools/measuring/relief.py`.
3. Ask iNaturalist what grows there, below the trees as well: within 2.5 km of Pfeiffer Big Sur people had recorded 404 redwoods, 214 redwood sorrels, 100 brackens and 67 western sword ferns. In Malibu nobody has ever seen the tall dune grass that stood on its dunes in the first version. Beach bur and sea rocket are in `assets/plants/beach`.
4. A plant that is missing: two or three CC0 or CC BY photographs in even light with bare ground beside the leaves, and `tools/sprigs.py`.

### Trees of a town

Palms, street trees and hedges make a place as much as its houses do, and a laser has seen every one of them.

1. `tools/measuring/canopy.py` with a step of one metre along the road. Ready-made sheets of heights are older and coarser, and at the foot of a bluff they bear trees that are earth.
2. Ask iNaturalist for the kinds, with `captive=any`, or it leaves out all that somebody has planted. Six to eight kinds do for a town. Look at photographs of each beside a door, and grow them with `tools/planting/grow.py` near the height that they have there.
3. `tools/landscape/growth.py` with `closed`, `cliff` 3 or more, `slender` for palms, `walls`, and `asphalt` for the photograph as it came. A place without a map folder gets one from `ways.drawn()`. Heights, places and greens are then measured. Which kind stands where is not, except
   that a palm is a palm and a tall tree a tall one: `share` deals the rest out by lot. Say so.
4. Take out the trees that were there before, all of them, and whatever belonged to them: collisions, shadows, crowns on another list. Let trunks beside the road stop a car.
5. Lay the found trees over the photograph as circles before building anything. Then look from the pavement: whether one stands in a wall, over a lane, in the air on a slope, and whether they are as bright as the scrub beside them.

It cannot tell a narrow tree under eight metres and less than two metres broad from nothing. What was felled or planted since the flight is as it was then.

### The width of a road

Measure it on an aerial photograph before building what stands beside it: `tools/measuring/along.py` pulls the road straight, and lines, lanes, kerbs, arrows and crossings can be read off with a ruler.
`tools/measuring/kerbside.py` then reads the cars parked along it. [How](tools/measuring/README.md#hundreds-of-cars-along-a-kerb). Where a game that is played already has the wrong width, write its rules in terms of the
road's own lanes and kerb first. Then only data changes. Its tests should not know numbers either.

### The surface of a road

A scanned square of asphalt repeats, and its one crack comes back every two metres. Patches, wheel lanes, tar over cracks and worn paint are what makes one road unlike another, and a photograph of 7 to 10 cm a pixel shows them.
After fires and storms NOAA flies such photographs and gives them away. Look there before settling for a national survey at 30 or 60 cm.

1. [`tools/streets/worn.py`](tools/streets/README.md) pulls the photograph straight, finds the road's real course by its painted lines, takes cars, their shade and the paint out, and writes how light the tar is as one grey sheet.
2. Read the markings again off the same straightened picture: where each dash begins, crossings, words, stop bars. A plan a few years old is wrong in more places than one would think.
3. Bind the sheet with `addons/anka_world/streets/worn.gd`. The stones come from a scan **without** cracks; whatever is dark in the sheet is there once.
4. Set the tone of lanes, paint, pavement and yards by their ratios in that photograph, all of them together. Lighten the lanes alone and the car park beside them is wrong.
5. Look at it in rain and by night as well, and at both ends, where the sheet is mirrored.

### Kerbs

What a driver sees beside the road for most of the way: the gutter, red paint where nobody may stop, and a dip before every drive.

1. [`tools/streets/kerbs.py`](tools/streets/README.md#its-kerbs) `--look` pulls both kerbs of the straightened photograph out into long sheets. Mark painted and lowered runs by eye. A lowered kerb steps back between two slanting wings.
2. Without `--look` it measures the ends and how much paint is left, and names what it cannot find. Leave those out instead of painting them.
3. `streets/kerb.gd` draws it from the road authority's own section ([kerb_standards.json](addons/anka_world/streets/kerb_standards.json)). Ask `height` for whoever walks and for whatever rolls on.
4. Then hold everything else against it: a yard whose way in is not where the kerb is lowered, a garage without a drop, a car parked at a red kerb. One of the two was a guess.

### Lights, lamps and who crosses

1. Find every mast, lamp and signal head on the same straightened picture. Each is a dot with a shadow that draws it: arms, heads, height ([shadow.py](tools/measuring/README.md#how-high-what-stands-there-is)).
2. Take the sizes from the road authority's standard drawings, which most publish, into `streets/signal_standards.json`. The shadow tells which drawing applies. Copy numbers, not drawings.
3. `streets/signals.gd` draws them, `streets/signal_clock.gd` times them, `roadside/lamps.gd` lights the road with hundreds of lamps, `people/crossers.gd` brings the people who make the light change.
4. Tell everything that drives: traffic, the car that drives by itself, and whatever frees a car that is stuck. A red light looks like being stuck.
5. Write down what the picture does not show: the symbol on a sign, the timing, whether a post without an arm has a button.

### Ordinary houses

A row of houses is what one drives past for most of a road, and copies of three models show at once. Nobody has to model them: a laser survey that anybody may use has seen
every roof. [tools/houses](tools/houses/README.md) turns outlines and points into bodies with the real heights, garages, gables and gaps, reads the colour of each roof off
an aerial photograph, and dresses them in styles of the place. Along Malibu's beach this replaced 18,700 pieces of invented houses by 120 measured ones and made the download
18 MB smaller. The walls between the roofs stay a guess: write the styles beside photographs of the place, and say in the credits which part is which.

1. Do the width of the road first. The houses begin where the pavement ends.
2. Look at the sheets before dressing anything. A wrong roof is seen there in a second, and in the game never.
3. Take the old houses out of everything that knew them: walls to bump into, shade on the ground, sound, gardens, the paths of people.
   In open country [`scattered.py`](tools/houses/README.md#houses-that-stand-alone-each-on-ground-of-its-own) does it for every house of a stretch, and the town's own boxes go by themselves.
   A game that already has its hills and its road needs no street map for it: a list of outlines will do. Along the hill side of Malibu that made 202 shops, inns and villas in 20 seconds.
4. Drive past in both directions, walk behind the houses, and look again at night.
   Shops want names, and a list of two dozen invented ones in six free fonts does for a town: give it to `fronts.signs()` and to the styles as `signs`, with `signs_sight` as far as one reads along the road. For the evening `fronts/glow.gd`, and `lit` over 1 for shops.

### Car parks and yards

Beside a road, a car park is most of what one sees, and an invented one looks wrong at once: too flat, too clean, stalls at right angles.

1. Draw the outline, the rows and the arrows over an aerial photograph with the place's own metres on it. Count the marks between two stalls far apart for their pitch.
2. Let `tools/streets/lot.py fit` lay smooth ground through the survey's points. Parked cars drop out by themselves.
3. Take photographs of three years or more for the stains. One year alone paints parked cars into the tar.
4. Read how light things are **beside each other**, pavement to tar, and set only one of them by eye.
5. Drive through it with pedals and wheel in a test, in at one end and out at the other. It finds the kerb that was not dropped and the railing that nobody took away.

A street of shops has a yard before every second one, and without them its houses stand in the bushes. For thirty at once use [`yards.py`](tools/streets/README.md#the-yards-of-a-whole-street):

1. Straighten the photograph along the road, with outlines of the measured houses on it, and read off corners in metres along and out. Three or four a yard are enough: the tool cuts out what stands there.
2. **Look at the kerb for the entrances.** If cars were surveyed along it, an entrance can only be where none stands: of 33 guessed from above, a third would have been parked over.
3. Lay the result over the photograph, and go on until it lies there.
4. Ask the photograph how light each finish and each yard is against the lanes: `tone`. By eye the tar came out half as light again as it is.
5. Take the game's own plants, fences and boxes out of the yards, but not the poles that carry wires. Then drive in at every entrance and walk in over the pavement, in a test.

### The height of the road over the sea

A plan can be right in every line and the place still look wrong, because its heights were guessed. In Malibu the outline of the coast was surveyed and the road stood 2.3 m
above the water. It is 4.3 to 7.8 m. With the real heights the pier had legs again, the bank was a bank and the beach had a slope.

`tools/measuring/ground.py` takes land and seabed out of a published height model. Do this before anything stands on the ground: afterwards umbrellas, waves and towels have to
follow, and each that keeps a height of its own will float.

### Cars from photographs

A car can be built from specifications and pictures, as scenery is. The first one, a Model Y in Malibu, was measured from 43 photographs under open licences, 23 of them with solved cameras, and the maker's published sizes. `tools/vehicles/` does the measuring and the modelling, and `addons/anka_world/dressing/` paints and glazes the result, and `addons/anka_world/vehicles/` lights and moves it. The tools' [README](tools/vehicles/README.md) gives the order of work.

1. **Collect.** Many cars, many angles: both sides, both ends, high, low, and at least two nearly head-on from far away, since only those fix sideways positions. Record URL and licence for each. Photographs are references. Keep them out of the repository and the build.
2. **Same state.** Check in every photograph whether doors, mirrors, suspension and trim are the same. Folded mirrors mixed with open ones, or a mid-year facelift, give shapes that match nothing.
3. **Cameras first.** Mark the same corners everywhere, add three or more published lengths, solve, and look at what misses. A photograph that is 10 mm out near the part you need is registered again on marks close to that part, or left out.
4. **Lines before surfaces.** Trace seams, creases and glass edges in several photographs and solve them in space. Then fit few large smooth sheets, cut panels from them, and let every panel keep its sheet's normals.
5. **Carve closed parts.** Mirrors, lamps and handles have outlines, not lines. Take outlines from all round.
6. **Check against numbers that were not used.** Overall width with the mirrors, door height, wheel size. Then draw the model through each photograph's own camera and compare at the same scale, corner by corner.
7. **Shut lines are holes.** A gap needs its published width after the edges are rounded, walls that go in, and a dark finish on those walls. Painted walls read as white lines.
8. **Shade is traced.** Bake how much sky each point sees, for the body and through the glass for the cabin. Turn screen-space bounce light off inside: against bright windows it leaves dark specks on dim linings.
9. **Look for daylight from inside.** Send rays from every place a head can be, with the doors and windows shut. Hand-made linings always leave a few slits, and a slit of road is the first thing a player sees.

A car that is hit should behave as people expect in a drive: see `vehicles/contact.gd` and `vehicles/way_back.gd`. Others are shoved aside, walls and rails are slid along, and a self-driving car plans its own way back into the lane. The game supplies what is solid and, as a last resort, a fade to a clear place.

Keep shared light state authoritative across surfaces. A different city should change atmospheric inputs and materials without a second sun clock. Gameplay, character motion and vehicle interiors still require consumer work. Extract each proven capability as its own module when it can run independently.

## 4. Prove equal or better quality

Run these checks in each consuming project using its build tools. The foundation does not supply a universal world generator.

1. Regenerate twice from clean inputs. Compare IDs, transforms, asset digests and route accessibility. Move or rotate a site and reorder the input to expose hidden assumptions.
2. Test the new region and a materially different earlier one. Walk, drive, stop, enter, interact, save and resume. Check foot and wheel contact, camera stability, braking, sound direction and transitions indoors.
3. Capture matched views in daylight, advancing twilight, darkness and weather. Hold camera, clock and motion constant across builds. Compare to local references. Inspect reflections, silhouettes, material scale, temporal stability, sound and perceived control. Record any degradation separately from aggregate scores.
4. Measure cold start, memory, package size, frame-time tails and stalls on target devices. Use `lab/pace.gd` offscreen. Before building on a large saving, confirm it with means and a second method. Stand still at a few places with leaves in sight and let `lab/flashes.gd` watch 60 moments at each: one wrong pixel makes a disc of light that no still picture shows. Verify lower-cost settings and offline packages in isolated profiles. Reject blank frames and renderer errors. Keep failed evidence separate from valid runs.
5. Require a playable review before promotion. Record the approved revision, exceptions and unresolved gaps. A successful model test alone cannot establish rendered or perceptual quality.

## 5. Return improvements upstream

For every change decide what travels. General equations, tools, portable recipes, rights-cleared assets and reusable regression fixtures belong upstream. Keep regional values and adapters with their game. If a capability stays local, record why and what second use would justify extracting it.

Prove the change in two contexts, including a synthetic fixture without game content. Document interfaces, migration, fallback, costs, provenance and limitations. Review it independently. Pin the exact candidate in the consumer, rebuild and verify in play. Before merging a consumer update verify the landed engine SHA and rerun if it changed. Keep older projects on their tested pins until they pass their own checks. Feed any newly discovered failure back into a regression and update this playbook.

### Handoff record

- Consumer, route, baseline and candidate revisions
- Reused modules and pack inputs, including measurements versus estimates
- Upstream change and tests, or local reason and extraction trigger
- Two-context evidence, performance, fallback and known regressions
- Consumer pin, package verification, rollback revision and next decision
