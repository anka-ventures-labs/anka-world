# Atum World

Atum World is the physical simulation foundation for the Atum ecosystem, built on Godot 4.7. Read the [standing rules](AGENTS.md), then the [playbook](PLAYBOOK.md). [Lessons](LESSONS.md) and [sources](SOURCES.md) come from the places made so far. `python3 starter/new.py "Name" FOLDER` starts another. Public source, all rights reserved. See LICENSE. The first consumer is Wanderlust. The engine runs independently of its games and of browser tooling.

## Run the lab

Set GODOT to the path of a Godot 4.7.2 executable or have godot on PATH, then run `tests/run.sh`. The tests use Python 3 to check the output JSON and run headless with no external content or network. The hosted Linux job verifies the engine download against the release digest before execution.

## Consume a revision

Copy the complete `addons/anka_world` tree from one reviewed Git commit into a game's Godot project. Pin the commit and keep the copy reproducible. Load modules by their res:// paths. No editor plugin, singleton, browser or game assets are needed.

Each folder of `addons/anka_world` is a module. [Its page](addons/anka_world/README.md) names them all in three layers, basics, things and systems, and says which may need which. `python3 tests/circles.py` holds to that, and `--who` shows who needs whom.

`addons/anka_world/underfoot.gd` says what may be asked of ground, by plants, ears, feet and wheels, which of it a ground must answer and what holds where it leaves something out. A place that brings its own begins there.

- `vehicles/chassis.gd` integrates sprung pitch, roll, heave and eye offsets. Supply seconds, signed metres per second, yaw in radians and centre-of-mass lever in metres. Vehicle forward is −Z. The caller owns tyres, contact and body position. Derived from the studio's Wanderlust chassis at fbd168e.
- `vehicles/drive.gd` is how a car answers pedal, wheel and handbrake. It proposes a pose on flat ground, -Z forward, and `streets/driver.gd` takes it through a town.
- `vehicles/car.gd` opens a whole car from its folder and `streets/fleet.gd` draws traffic with such cars. See [vehicles](addons/anka_world/vehicles/README.md) and, for rain and wet ground, [weather](addons/anka_world/weather/README.md).
- `dressing/bodywork.gd` dresses a car, a petrol pump or a charging post from a data sheet, `vehicles/cabin.gd` the inside of a car, `windscreen.gd` its rain and blades, `surroundings.gd` its reflections. `tools/vehicles/` builds such models from photographs and published sizes, see its README.
- `vehicles/contact.gd` and `vehicles/way_back.gd` decide what happens when a driven car touches something and how a stranded one gets back to its lane. Metres, seconds, yaw in radians, −Z forward, flat ground. The caller says which poses are clear.
- `lab/frame.gd` records camera pose, image size, display luma percentiles and clipping. Use the same camera, scale, exposure and time when comparing versions. Display codes cannot establish physical illumination or visual quality.
- `lab/flashes.gd` finds spots that light up for one moment, from a row of pictures of an eye that stands still while wind and leaves go on.

## Contributing from a game

1. Start with a playable case. Keep inputs, regional assets, story, tuning and game-specific adapters in the game.
2. Isolate reusable mechanics, shaders or production tools here. Keep original assets portable. Record source, rights, scale, coordinate frame and conversion for any contributed asset. Private references and uncleared source material stay out.
3. Exercise two distinct contexts. Record the costs, limitations, affected API and migration. A visual change needs in-motion evidence in a game and a lower-cost path.
4. Review and test the engine change. Upgrade the consuming game with a separate pinned revision and run its integration suite. Other games keep their pins until validated.

The visual standard is credible natural light, materials and motion against real-world references. Historical renderers can explain past work but do not set the acceptance threshold.

Measure a local capture folder independently of the game. The command reads PNG, JPEG and WebP files without changing them.

```sh
godot --headless --no-header --path . --script res://tests/measure.gd -- /absolute/path/to/captures
```

## Native lighting

[Atmosphere and lighting](addons/anka_world/lighting/README.md) supplies
solar geometry, single scattering, sky, cloud lighting and exposure for
Forward+. The two headless fixtures vary latitude and aerosol load. The
rendered test uses synthetic cloud decks and no external content. The
consumer supplies place, weather, time and any photographic inputs.

## Compare matched renders

Each build writes a JSON object keyed by pose ID. Include `calls` and
`lab` from the draw counter and Frame.camera_record, plus `hour`, `rain`
and `tier` where applicable. Compare the same tier and simulation tick.

```sh
godot --headless --no-header --path . --script tests/compare.gd -- /path/a/metrics.json /path/b/metrics.json
```

The lab reports candidate minus baseline in display codes and draw calls.
It rejects blank or flat frames, different view sets, changed conditions
and camera drift above 1 mm or 0.00001 per direction component. These
diagnostics do not replace visual inspection, motion tests or real references.

## Offscreen study viewport

For dedicated lab processes, call `Capture.attach(get_tree().root)` once
from a deferred setup, parent the study scene to the returned SubViewport,
then `await Capture.draw(get_tree())` before reading its texture. It shares
the root world, copies antialiasing and scale settings and samples 1280×720
without presenting a window frame. The render loop stays manual until exit.
Do not attach it in gameplay. Headless tests cover configuration only.
A real rendering device and independent pixel checks are still required.

Time frames with `lab/pace.gd`, not with forced draws. With the render loop
off, Godot 4.7 draws a second whole frame whenever GPU resources wait to be
freed. In `tests/anka_pace.gd` 36 forced frames drew 72 times. `Pace.measure`
draws each frame once and returns mean, median, p95 and worst milliseconds.
Compare means, since views that refresh in turn alternate short and long
frames. The test needs a graphics device.

## Environment field

[Environment](addons/anka_world/environment/README.md) computes local sky exposure and canopy shade. The consumer supplies meshes, canopy extents, regional tuning and sun direction. Test material conversion and data registration with tests/run.sh. Use tests/anka_environment_views.gd for separate GPU verification.

## Near vegetation

[Vegetation](addons/anka_world/vegetation/README.md) builds multi-plane shrubs and grass from atlas regions and places instanced ground cover using environment heights and an exclusion mask. The game supplies species, recipes, placements and surface roles. See tests/anka_vegetation_views.gd for synthetic Metal tests.

## Shore surfaces

[Shore](addons/anka_world/shore/README.md) bakes tileable sand relief and places tide deposits using the shared environment field. Supply the datum, layers and local masks from the game. Shading does not change collision height.

## Weather shelter

`weather/shelter.gd` accepts up to eight static yaw-oriented roofs for a
local scene. Supply the floor transform, full XZ span, ceiling height and
a sound attenuation weight. Call bind after adding the roofs. The matching
shader include tests world-space rain positions while amount samples sound
shelter at a listener position. This is a flat-roof approximation. No walls,
diffraction or measured reverberation are modelled.

## Streets

[Open country](tools/landscape/README.md) makes hills, coasts, bridges and what grows there from surveys and photographs, as far as one sees. [Onward](addons/anka_world/onward/README.md) joins stretches of it to a long road, driven without a stop.

[Streets](addons/anka_world/streets/README.md) shows a town that [tools/streets](tools/streets/README.md) made from OpenStreetMap: roads with kerbs, paint and
crossings, buildings in their outlines, ground for a walker, and lanes with traffic that gives way, on either side of the road. The consumer supplies the box, regional
rules, measured widths and heights, finishes and house fronts.

## Architectural openings

[Architecture](addons/anka_world/architecture/README.md) consumes metric façade records for window and door detailing, glass and plaster finishes, and entrance lighting. No game assets or locations are needed by the synthetic fixture.

## Display

[Sharp pictures on dense panels](addons/anka_world/display/README.md) with a
lower-resolution 3D pass.

## People

[Skin, hair, eyes and garments](addons/anka_world/people/README.md) for
skinned characters with painted atlases. `tools/person_maps.py` prepares
their textures and needs numpy and Pillow. The suite skips its test, and
says so, where they are missing.

## Handling

[Doors, curtains with sheers and ties, seats and things to pick up](addons/anka_world/handling/README.md)
for rooms built elsewhere. The host keeps its own prompts and keys.

## Walking

[A body on foot](addons/anka_world/walking/README.md): keys, a tap on the floor
that finds its way round furniture and through open doors, low steps and an
eye that moves with the feet. The [grid](tools/walking/grid.py) for the way is
made ahead with numpy. The suite skips its test, and says so, where numpy is
missing.

## Measuring

[A tape and furniture that fits](addons/anka_world/measuring/README.md): what a
finger points at, the distance between two such points, and whether a piece
has room, clears every door and can be reached. The
[surfaces](tools/measuring/surfaces.py) are made ahead with numpy. The suite
skips its test, and says so, where numpy is missing.

## Weapons

[Bullets, actions and recoil](addons/anka_world/weapons/README.md) from
published dimensions and measured drag. The host decides what a hit does.
[Gun models](tools/weapons/README.md) are dressed from openly licensed ones:
parts named, brands off, surfaces repainted.
[Things that break](addons/anka_world/breaking/README.md): panes, crates,
brick walls and slabs come apart where they are hit. It needs Jolt.
[People who are hit](addons/anka_world/reacting/README.md) step, fall and get up.

## The view out of a window

[Neighbours, roads and the land to the horizon](tools/outlook/README.md) for a
room that is high up, drawn from numbers into one atlas, and the
[script and shaders](addons/anka_world/outlook/README.md) that light it by the
hour. It needs numpy and Pillow when a view is made. The suite skips its test,
and says so, where they are missing.

## Room light

[Baked light](tools/roomlight/README.md) with every bounce, for rooms that a
browser or a phone must show. It needs numpy, Pillow and embreex when a room
is baked. [Shaders](addons/anka_world/roomlight/README.md) read it and mix the
reflections of L-shaped rooms, and a check looks for steps and dark edges. The
suite skips its test, and says so, where embreex is missing.

## Furnished rooms

[Interior](tools/interior/README.md) draws rooms from a description in
numbers: walls, openings, joinery, furniture and small things, with doors,
seats, blocks and floors as data. It needs numpy when a room is made and
nothing at run time. The suite skips its test, and says so, where numpy or
Pillow is missing.

## Closed solids

[Solids](tools/solids/README.md) makes vessels, basins and handles a player
can look into, and checks that nothing shows through. It needs numpy when a
model is built and nothing at run time. The suite skips its test, and says
so, where numpy is missing.

## Props, water, cabins, cameras and keys

[Props](addons/anka_world/props/README.md) built from published dimensions,
[water](addons/anka_world/water/README.md) with boats that ride it, light
through [cabin glass](addons/anka_world/interior/README.md), a
[follow camera](addons/anka_world/camera/README.md) for rooms and the
[prompts and key lists](addons/anka_world/interface/README.md) over them.
