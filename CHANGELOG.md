# Change log

## Native foundation · 21 December 2026

Extracted the independent chassis response and added a camera and image measurement lab. Godot 4.7.2 on Apple Silicon passed the headless chart, camera and two chassis fixtures. No world content included.

The independent folder reader measured all 15 existing native capture frames using only the Godot executable. Output is anonymous display statistics keyed by filename.

M1 review follow-up. Standalone smoke now verifies the capture-folder CLI against a generated chart. The notice explicitly identifies the Anka World addon. No runtime changes.

## Atmosphere · 21 December 2026

Add a reusable CPU atmosphere model, GPU sky table, lighting rig and
two-region fixtures. Coefficients are Earth-like defaults, not site
measurements. The model omits multiple scattering, volumetric cloud
shadows and lunar phases. Keep the CPU and GPU equations in sync.

## Matched capture studies · 21 December 2026

Added headless comparisons of camera pose, weather, tier and image statistics. A real blank frame and synthetic pose and weather changes were rejected.

Offscreen lab support for locked displays. The headless viewport test verifies shared world, resolution, manual rendering and update mode. GPU validation remains with the game integration.

## Environment field · 21 December 2026

Added Fable’s reusable local occlusion, canopy and material conversion modules plus standalone fixtures. Regional data is excluded. Occlusion is approximate and does not simulate full indirect lighting.

## Near vegetation · 22 December 2026

Add deterministic plant assemblies, visibility ranges, debris recipes and masked ground cover. No game assets. The mask excludes registered static geometry only. Headless tests exercise data and shader loading.

Review correction. Use true 3D distances for the plant transition and actual cell bounds for culling. Check all corners after additional plants extend a cell.

## Coastal surface · 22 December 2026

Add procedural trampled and rippled sand and instanced shoreline deposits. No game data or additional assets. Includes headless and synthetic GPU checks.

## Weather shelter · 22 December 2026

Added small shared roof volumes for clipping rain and attenuating ambient sound. Headless checks exercise three rotations, overlapping rooms, a canopy, height and doorway falloff. GPU verification pending integration.

## Architecture · 22 December 2026

Integrated reusable native frame construction, pane and wall shading and entrance lights. See standalone tests for rotated and translated buildings. These are visual treatments without collision.

## Street lighting · 22 December 2026

Lit pane groups can now illuminate surrounding surfaces with spot or area lights. Entry lights optionally cast shadows within a supplied range. The standalone test covers two invented building recipes, rotation, radiance, grouping and distance limits. The cheaper spot approximation loses near-field accuracy. Shadowed glass is optional due to its cost.

## Coloured window emission · 22 December 2026

Encode the linear channel ratios once at the Light3D sRGB boundary. The peak energy stays linear. The two-recipe fixture now decodes all channels for both emitter types. It rejected the original dim, red-biased output and the full standalone suite passes after correction.

## Experimental twilight response · 22 December 2026

Opt-in logarithmic daylight response with independent sky and fill energy interpolation. Two synthetic climates exercise the CPU model. GPU appearance remains unverified.

The twilight regression now fails if either response reaches full day or night alone. Previously the test counted those samples without rejecting them.

## Atum World · 22 December 2026

Renamed the foundation and lab, preserving the addon path, rights and implementation. The world-building playbook describes reusable modules, per-project data, two-context checks and the upstream contribution cycle. Existing checkouts should update origin to https://github.com/anka-ventures-labs/atum-world.git.

The world-building playbook now identifies authorized consumers and assigns regeneration checks to their project tooling. No license or addon changes.

## Rooms and bounced light · 22 December 2026

Add `environment/bounce.gd`, a grid of light probes inside boxes of air,
traced on the GPU against a place's own meshes, and `environment/room.gd`,
which adds lamps and an adapting eye from one data record. The rendered
check holds two canopies to 0.85 to 0.99 of the form factor and a sealed
room to black. Godot's VoxelGI was tried first and gave about a quarter of
the light due.

`light_rig.gd` gains `local_level`, `sun_light()` and `sky_light()`; at the
default level nothing changes. `grounding.gd` now converts blended glass and
a masked detail layer. The lighting notes require lossless cloud decks.

## Hidden windows · 22 December 2026

The field, cover mask and room solver now wait for drawn frames through
`environment/drawn.gd`. Before, a window hidden during a redraw came back
with black ground until the sun moved a step, or for as long as the game was
paused. The rendered checks update 60 to 200 times without drawing first.

## People · 23 December 2026

Add skin, hair, eye and cloth shading for skinned characters, a tool that
derives the maps it needs from a character's own textures, a bake of shade
and curvature, and a cutter for skinned garments. Proven on made-up bodies
in two frames of reference and on seven characters in Wanderlust.
The red edge of shadows and the weight given back to distant hair are kept
mild, judged on lashes and eye sockets at portrait distance. Characters
loaded at runtime need generated tangents. See the module notes.

Review fixes for people, 23 December 2026. Rebuild character bakes for
version 2. A surface fingerprint and array lengths catch mismatched bakes
before shading. Even-width panels now straddle the centre. A flat or absent
skin sample no longer corrupts recoloured maps. Degenerate iris UVs and
directly opposed view and light vectors avoid undefined shader arithmetic.
The weave on a belt is measured round the body instead of assumed.
Regression cases cover the bake, panel, iris, tint and belt failures.

The character map test now reports the values it read when it fails, before and after the image is written. The map tool refuses numpy older than 2.3 on Python 3.14, where numpy overwrote its own inputs and returned empty skin masks. CI now installs 2.3.5.

Display, 23 December 2026. `display/panel.gd` fills a dense screen with sharp
pixels: the window takes the whole panel, 3D stays at one pixel a point and
MetalFX spatial, or FSR 1, rebuilds the rest. About 2 to 3 ms on a MacBook
Air M2. Nothing changes on ordinary screens.

## Honest frame times · 23 December 2026

`lab/pace.gd` times an offscreen study viewport by drawing each frame exactly
once. Forced draws could hide a second frame drawn by the main loop, which
made a harmless light in Wanderlust's mirrors look like an 8 ms cost. No
runtime change. Studies that timed `Capture.draw` across the main loop should
be measured again. Loops of forced draws ending in a readback were sound.

## Sharp picture review · 23 December 2026

Use Godot's fixed maximum backing scale on macOS. A 1x screen beside a
2x one otherwise opened at half size or rendered four times the 3D pixels
after a move. Keep repeated fits from adding a second listener, preserve
ordinary startup settings and avoid zero-sized narrow frames. Physical
mixed-display moves and Retina hardware still need a check.

Pace now averages the middle pair and uses nearest-rank p95. Existing
30-frame p95 values are maxima. Means are unchanged. The headless suite
including character maps passed. On the M2, Forward+ and Compatibility
kept the 1x window unchanged. Two Metal runs each matched 36 draws to
36 steps and node ticks for still, mixed and continuous texture churn.
The forced-only control drew 72 times both runs.

`display/panel.gd` turns on SMAA before the upscaler. Without it a player saw stair steps on every bright edge.

## Things people sit on, sail and look out of · 23 December 2026

`props/` holds a slatted bench, a caged lamp, a cruising sloop and the finishes they are painted in. `water/float.gd` lets a hull ride the waves that are drawn, and `water/vessels.gdshaderinc` lets the water mirror it. `camera/boom.gd` follows a person through rooms without jumping. `interior/windows.gdshaderinc` lights a cabin only through its glass.

`lighting/` gains two drifting cloud decks lit at their own height, `tools/cloud_deck.py` to make them from sky photographs, a stratospheric layer and far light for violet and blue twilight, and a meter that can heed a sunset. `people/refine.gd` rounds the parts of a character seen close up. `set_clouds()` now takes one or two decks from the tool instead of a photograph, frame and key.

## Water surface · 23 December 2026

Added `water/surface.gdshaderinc`: wind slope, ripples lost inside a pixel, mean Fresnel reflectance and a Cox and Munk sun mirror. Drawn in Malibu only so far.

## Hands and keys · 23 December 2026

`props/carry.gd` makes a half-litre bottle and a single-serve pouch in the hand's own frame. `vehicles/lens.gd` cuts a lamp's light out of the car's real lens. `interface/` draws keys, prompts and marks over things nearby. `tests/anka_craft.gd` checks these with the hulls, the follow boom and the tessellation, each in two unlike cases.

## Camera in tight rooms · 23 December 2026

`camera/boom.gd` now feels ahead of a turn, by as much as its easing lags, and tests the line to the shoulder eye instead of the one behind the head. It also feels 4° to either side: a post sliding straight across the view was not noticed until it arrived and moved the eye 0.30 m in one frame. In Malibu's café, turning at 1.0, 1.9 and 3.5 rad/s, frames with the eye behind a wall fell from 27, 13 and 12 to 0, 1 and 2 of 2,400. A fast spin beside a post can still show that post for a frame or two.

## Review follow-up · 23 December 2026

`camera/boom.gd` copes with an arm of no length. `vehicles/lens.gd` passes over holders without a mesh and surfaces that are not triangles. The glow meter's test compared a rig with itself without solving again, so it could not fail; it now does when the meter is taken out. It solves in between with the sun off the vertical, where a light has no up.

## Closed solids · 23 December 2026

`tools/solids/` makes cups, vases, basins, boards and handles as closed bodies, and `check()` finds the ones a player could see through. It comes from Mirasa's home kit (revision `9a282a1`), where a picked-up vase showed the room through its opening. `tests/solids.py` checks six solid and six hollow bodies, nineteen broken on purpose and five refused; `tests/solids.gd` opens a mug in Godot, looks into it and checks which way its faces turn. An independent review found four ways past the first version of the check; each is now a test. Mirasa still uses its own copy; moving it to this one is the next step. Darkness inside a vessel is not checked here.

## Handling · 23 December 2026

`handling/` opens doors, slides panels and sashes, draws curtains, runs taps, seats the walker and lets them pick things up. It comes from Mirasa's homes, without their screen, button and texture names: a host adds kinds of its own by extending the script. `tests/anka_handling.gd` plays two invented rooms. The second one is turned and raised, and showed that aiming only worked in rooms in line with the world. That is fixed. An independent review then found carried things reaching through walls, doors sweeping through a seated walker and a sliding panel's collider in the wrong place. A second look found a door stuck in someone who sat down in its way, things set down behind glass and curtains without a front. All are fixed, and each guard has a check that fails without it.

## Baked room light · 23 December 2026

`tools/roomlight/` bakes sky, lamps and every bounce into two pictures per page, and `addons/anka_world/roomlight/` shows them alike in Forward+ and in browsers. It comes from Mirasa's homes, without their finishes, group names and garden colours. `tests/roomlight.py` compares it with cases that have a known answer: open ground, white things in white fog, the exact share of a window, the falloff under a lamp and the light that a closed room keeps. The move itself changed no byte of two homes' drafts. On a Mac both renderers show the baked number within one step of 255; the pull request check has no graphics card and only reads the pages.

Review correction. An independent review found six faults: coloured sky and lamps lost energy, joints between unlike grids tore, light passed single sheets from behind without a word in the documentation, narrow lamps fell between samples, a moving group named `static` lost its light, and geometry far from the origin went black. A second one found that narrow lamps still vanished on grids that widen and on steep boards, that the smallest round lids stayed dark, and that fans were refused whose triangles start at another corner. All are fixed or documented and have a test. 48 lines were broken one at a time and each was noticed. Malformed shapes, normals, colours, lamps and page sizes are refused with a reason.

## Walking · 23 December 2026

`addons/anka_world/walking/` moves a body by keys or to a tapped point, and `tools/walking/` makes the grid it finds its way on. It comes from Mirasa's homes, whose momentum and gait came from Wanderlust. `tests/walking.py` compares the grid of two rooms and of a yard on three levels, cell by cell, with a walker written separately; `tests/anka_walking.gd` walks both at uneven frame rates and fails if the body is ever inside a block. A yard with a turned crate showed what level rooms with square walls had hidden: a way could cut the tip of a turned block, also of a door that stands ajar, and then stopped short as blocked. Now every step beside a turned block is tested along its length.

Review correction. An independent review found twelve faults. A tap's goal could slide along with a panel, a body on the threshold could pass through a door that shut on it, a search could cross a crack in the floor, someone could arrive at the foot of a step instead of on it, a door that opened while the walker asked for the reason still counted as shut, and the door that would have helped was not always the one named. Cracks and kerbs thinner than 25 mm counted at some frame rates only. All are fixed: floors are now compared between every two edges instead of at samples, and nothing is judged while a leaf moves. Farther than 1000 m from the origin the tool refuses.

A second review found nine more: near the tip of a turned door someone could still pass, the first cell of a way could lie across a crack, a walker arrived 2 mm below a step, a door that shut over the tapped point was not named, the grid could begin on the wrong floor, a way could end on an edge that was too high, a frame could search longer than its share, a walker set up without a grid kept the old step height, and no test noticed a step height written into the search. All are fixed. Since both reviews had found places nobody had thought of, `tests/walking.py` now also makes 30 random worlds off the grid, with steps, cracks, turned blocks and a door that shuts on the walker. More than 1,000 such worlds in the search for faults showed two more, both at the edges of steps: a walker could drift off an edge between two points of the way, and stop at the inner corner of an L-shaped step. Nobody but the author has checked this last round. 91 lines were broken one at a time and each was noticed.

## Recorded sound · 23 December 2026

`audio/` plays real recordings: banks that carry their credits, continuous beds, short sounds with distance, passing cars whose loudest moment meets the drawn car's nearest one, footsteps taken from the pose and one outdoor bus that closes behind glass. `tools/sound_bank.py` makes the bank from a recipe. Levels are written in dB(A), and a limiter catches the sum. Both have tests that need no recordings. Malibu is the first consumer, and its recordings stay with it.

## Cars from photographs · 23 December 2026

`tools/vehicles/` measures a car in ordinary photographs and builds it: camera solving with mirrored marks and published lengths, seams traced in several pictures, smooth body sheets, panels with true shut gaps, closed parts carved from outlines, sewn covers, wheels, traced shade and daylight, and one thinned GLB. `vehicles/bodywork.gd` dresses the result from a data sheet with layered paint, scanned trim and covers, real glass with sinking panes, lamps, rain, and blades that wipe it. `vehicles/surroundings.gd` photographs what stands round the car once, for its reflections. No car is named in the engine. A Tesla Model Y in Wanderlust is the first; `tests/vehicle_tools.py` and `tests/anka_vehicle.gd` use invented ones.

`vehicles/contact.gd` shoves cars aside, slides along walls and rounds posts. `vehicles/way_back.gd` plans the few arcs, ahead and astern, that bring a stranded car back into its lane. Both ask the game what is solid. A car hit square on also leaves to one side, so it is not ploughed along. Bodies are flat rectangles, so nothing rolls over or climbs.

`tools/vehicles/pack.py` takes `tone` per finish: how much the baked shading counts when a mesh is thinned. Light paint needs more of it, or each large triangle shows its own shade. Thinned corners more than 18° off their face take the face's direction, which keeps the light on tight shoulders smooth. `covered` finds corners that lie inside another part and shades them like their neighbours in the open, so a sun visor leaves no stain on the lining round it. Baked shades are clamped in the shaders, because multisampling reads past the corners of slivers and one such pixel glowed.

The tools need numpy, scipy, shapely, mapbox_earcut and meshoptimizer, and Blender for traced light. `tests/run.sh` skips their test and says so when these are missing.

`interior/windows.gd` works out each pane's plane and edges once, and `anka_window_pair()` lights a surface and its relief together. At the wheel of the Model Y a frame fell from 30.8 to 28.8 ms on an M2 at full quality, with the picture unchanged. Light copies for the car's shadow and mirrors were tried too: a fifth of the triangles saved 0.3 ms, so they were left out.

Review follow-up. `audio/passes.gd` forgets sources that have left or were silenced, and after a silence hears a car that is still on its way in. `tools/sound_bank.py` writes the recipe's SHA-256 into the bank and refuses gaps under 0.02 s, which it could search for ever.

## Starting another place · 23 December 2026

What Malibu taught is now written down and handed to every new place without a briefing.

- [AGENTS.md](AGENTS.md): the standing rules. Shared engines first, real photographs, video and data used and not looked at, improvements given back, evidence.
- [LESSONS.md](LESSONS.md) and [SOURCES.md](SOURCES.md): what went wrong and why, and where real things come from, with terms.
- `starter/new.py` writes a place that runs, walks, is photographed, tested and packaged, with a pinned copy of the engine, its tools and these rules.
- `tools/play/`: the pin, the test runner, the picture check and the Mac package, from Wanderlust. The pin tool is new in Python and also carries `tools/` and the rules. Wanderlust keeps its own version 1 pin.
- The playbook lists what still lives only in Wanderlust and what stops each part moving.

`tests/starter.py` starts a place from the working tree, edits, upgrades and downgrades its engine copy, and gives the runner and the picture check things they must refuse.

The first new place showed a pale strip under the horizon at night: `sky.gdshader` drew the land there with a constant. The rig now lights it
with the same sun, sky and moon, from the profile's `land` reflectance. A place with its own `sky()` is unchanged.

## Weapons · 23 December 2026

`weapons/` fires a shot: a bullet slowed by measured drag, pulled down, blown sideways and traced along its real way; a sight zeroed for it; a bolt-action or self-loading action that neither loses nor makes rounds; recoil from momentum; and the supersonic crack for one listener. The first data sheet is a suppressed .300 Winchester Magnum sniper rifle with a source or the word ESTIMATE beside each number. `tests/anka_weapons.gd` compares two unlike loads with an independent calculator and one with a published supersonic range. 54 lines were broken one at a time; one went unnoticed because it only saves work. A trial in Veil of the Mandate replaced its instant ray and showed that a game saved during a reload lost the magazine, which is fixed and tested. Bullets still stop at the first thing they meet.

`tools/weapons/dress.py` turns an openly licensed gun model into an asset: metres, a level barrel, named moving parts, no brands, and new surfaces whose wear and dirt follow the shape. The first recipe is a bolt-action rifle in a chassis by awakov_dawid, CC BY 4.0; the built model stays out of the repository. `weapons/moves.gd` works its bolt, magazine and trigger from the action. A trial in the first Veil of the Mandate put it in the player's hands and on his back in place of boxes. `tests/weapon_dress.py` runs the tool on a block made in the test, and `tests/anka_weapons_views.gd` draws a model under the repository's own sky.

Review fixes. The last ray stops at range or expiry and catches a crack just before impact. Shots starting inside a solid hit it immediately, so exclude the shooter. The model tool bounds reads to each buffer view, rejects missing part prefixes and corrects winding and tangent frames on mirrored parts and turned tubes. The GPU test creates its folder and checks for repeated frames and failed writes.

## Shared assets · 23 December 2026

`assets/` holds things that any place may use, each with its credits: the Model Y Performance with its cabin, 40 everyday sounds from 51 CC0 recordings, and two cloud decks, all from Wanderlust. `recipes/cars/model_y` builds the car from its measurements. `engine.py add` carries one of them into a place under the same pin and `drop` takes it out. Building the car again from here gave the same body but a slightly different cabin: the one that Wanderlust shipped was older than its own recipe. The cabin here is the rebuilt one, whose rear door trim runs smooth, and it passes that game's nine car tests.

`tools/polyhaven.py` finds and brings any Poly Haven scan with its true size, makers and hash, and restores the same bytes elsewhere. `environment/scanned.gd` lays a surface at the size it was scanned. Wanderlust's own copies were shrunk for a browser and are not here for that reason.

`tests/assets.gd` opens every shared asset and refuses one without credits. `tests/polyhaven.py` runs the tool against an invented library. A trial place showed the car on scanned asphalt between scanned walls. `check.py` now imports pictures before it runs tests.
## Measuring · 23 December 2026

`addons/anka_world/measuring/` tells what a finger points at, holds a tape between two such points and judges whether a piece of furniture would fit; `tools/measuring/` makes the compact surfaces it reads. It comes from Mirasa's homes, without their furniture, words and buttons. `tests/measuring.py` compares a room and a yard, 150 rays each, with a ray caster of its own and judges 187 pieces of furniture from points 2 cm apart. The yard is turned, moved and nested and has a wall that follows no axis: the first version bent such a wall by up to 14 mm and moved a corner beside it along the wall. Both are fixed. Each guard was broken one at a time. The first round showed that two halves of a rectangle lying over each other passed for a whole one, and that 27 guards had no test. Now each is noticed. Random rooms, 13 sets with about 6,500 verdicts, showed that a narrow open side was judged by the nearest 5 cm cell, which may lie in the piece itself: now by the cells around the point where somebody would stand.

Review correction. An independent review found twelve faults. For anyone who measures: a wall that is 2 cm out of line on 2 m was flattened, thin strips and rods could vanish, a tape could be straightened onto glass, and a slanted wall within 3 cm was not always found. For furniture: somebody could come in through a wall within a metre of the entrance or up a high step there, a door's tip came closer than 1 cm, a piece pushed up a step kept the lower height, a narrow open side depended on the millimetre, a floor's end was read past its edge, a low ceiling was no obstacle, and quarters did not count down. A model hidden as a whole still answered, one below a plain node failed, and the example in the README did not run. All are fixed and have a test, which also runs the example word for word. Doors do not count for the way to a piece, and a table's outer edge is no corner: the README says so.

A second review found seven more, one of them new: a tape could leave a desk for a wall that does not touch it. A high step right beside the entrance still let people up, a narrow open side still depended on the millimetre and the end of a floor was still read past its edge, a thin rail vanished beside another one, a sliver passed for half a rectangle, cloth answered for a hidden model, and a node that had been removed broke the next ray. All are fixed and have a test. The tests now also throw rays at heaps of small and thin things. Nobody but the author has checked this last round. 126 lines were broken one at a time and each was noticed, and random rooms gave another 3,700 verdicts without a fault.

## Weapon roster, picked and not built · 23 December 2026

`tools/weapons/models.json` lists 44 openly licensed models for a roster of modern and Chinese weapons; six were downloaded, hashed and drawn. `tools/weapons/look.py` fetches one, lists its parts and shows makers' names, some of which exist only in the normal map. Tried on four guns, no automatic test. No new weapon can be used yet: A handoff, since replaced by `tools/weapons/ROSTER.md`, said what came next.

## A carbine that fires · 23 December 2026

Into Atum World: `dress.py` keeps a maker's own paint, picks parts out of a joined mesh by boxes and makes painted lenses clear. `action.gd` has single, burst and automatic fire, at the same rate at any frame rate. New are `flash.gd`, `cases.gd` and `dot.gdshader`, the sheet `carbine.json`, the recipe `carbine.json` and `assets/sounds/guns`. `tools/sound_bank.py` reads 32-bit float recordings and takes one file out of a large archive on a server. Existing callers of `trigger()` and `pose()` need no change, and the sniper rifle builds to the same bytes as before.

Checked: `tests/anka_weapons.gd` and `tests/weapon_dress.py`, with faults put in by hand, and `tests/anka_weapons_range.gd`: 28 rounds, 28 holes, 28 cases. Pictures were drawn with Mesa's software Vulkan. A close look found two makers' marks that the first survey had missed. Not checked: a real graphics card, the lower quality level, the sound by ear, and flash, cases and gun against photographs. No independent review yet.

## An AK · 23 December 2026

Into Atum World: the recipe `ak.json` and the sheet `ak.json`. `moves.gd` rocks a magazine out and turns a selector, `cases.gd` can throw forward, and `dress.py` leaves out pieces shown beside a gun. All are settings, and without them nothing changes. `tests/anka_weapons_range.gd` now also changes the magazine and counts that no round is lost.

Checked: both rifles through the whole range, tests with faults put in by hand, and a close look at every side for makers' names. Its shot is the .223 recording as a STAND-IN. The same is unchecked as for the carbine.

## The whole weapon roster · 23 December 2026

45 weapons for all 42 roles: pistols, submachine guns, shotguns, rifles, machine guns, launchers, grenades, knives, clubs and Chinese swords and polearms. `tools/weapons/ROSTER.md` lists them with their makers, and says which are weak and what is missing.

Into Atum World: `blade.gd` with `swings.json` (hand weapons), `thrown.gd`, `blast.gd`, `burst.gd` (grenades, launched rounds, rockets and how they go off). `action.gd` has tubes, revolvers, break-open guns and barrels that spin up. `moves.gd` moves any part by tracks in the sheet. `flight.gd` fires pellets and patterns. `cases.gd` has hulls. `dress.py` reads every kind of source met so far, picks, moves, copies, thins, and makes simple blocks. `build.py` builds all, `inspect.gd` draws one from every side. 25 more sounds in `assets/sounds/guns`. `tests/assets.gd` lets in CC BY sounds that show their credit.

For anyone who uses it: new settings only, except that `Moves.open` may be a share, and that `tests/weapon_roster.py` holds every recipe and sheet to a credit and a source for each number. The sniper rifle of pull request 20 built to the same bytes when last compared.

An independent review reproduced twelve faults in the engine. A game that pulled the trigger from `fed` got two bullets a round, turning the selector did not stop automatic fire, a reload asked for from `fired` ended differently on four guns, poles passed through anybody within a metre, a grenade fell through a rising lift and out through a wall, tapping the guard parried everything. All of these are fixed and have a test. A second look found that the fixes let a blade strike somebody who had been freed meanwhile, and a gun saved with its last case half out come back stuck: fixed too. For existing callers one order changed: a self-loading gun is already busy when `fired` goes out.

A second reviewer held credits, marks, data and tools against the sources and found no wrong credit or licence. The test that should have noticed one could not: it does now. Lettering that had only been smeared was filled, makers' names left the names inside the built files, and `build.py` survives a broken download.

Found on the way: a survey by name and licence is not enough. One model with a clean licence carried the file names of a well known game and was refused. Makers' marks hide under rails, on magazine floors and in normal maps. A heavy chop with a pole passed fifteen centimetres beside what was aimed at, until a test asked every swing to meet it. Thinning a mesh that its maker had cut in pieces opened cracks.

Not checked: see `tools/weapons/ROSTER.md`.
## Streets from the map · 23 December 2026

`tools/streets` turns a piece of OpenStreetMap into streets, kerbs, pavements, paint, crossings, buildings, footing and lanes, on either side of the road
and on slopes. Corrections by map name replace stock widths and heights, and the report counts what is still a guess. `streets/` shows it in sections, walks on
it and runs traffic with junctions, lights and narrow vehicles that filter. A new place stands in its streets as soon as `data/town` exists.
Malibu's own extractor and one-road traffic stay where they are.

- `streets/driver.gd` and `vehicles/drive.gd` are the player's car: by hand, shoving others aside, driving itself to a point, and out of trouble. The driving is
  Wanderlust's, step by step the same to a millionth of a metre.
- `walking/`: `walker.jump()`, `plant.gd` for shoes on kerbs and stairs, `vault.gd` for rails and roofs. All from Wanderlust.
- `starter/new.py` takes the starter from the commit that it pins, not from the clone's files. `engine.py` renews itself with the pin.
- `walking/walker.gd` slides along walls that are not boxes when its ground offers `slide()`. Nothing changes for other grounds.
- `tools/polyhaven.py` tells Godot to make smaller copies of each scan. Without them surfaces glittered from ten metres on. Folders brought earlier: remove the
  surface's folder and get it again.
- `engine.py` overlooks `node_modules`, which npm puts beside the pinned tools. A place started earlier copies it once by hand:
  `cp atum/tools/play/engine.py engine.py`.

## Maps from open buckets · 23 December 2026

`tools/streets/overture.py` brings a town from Overture's open files, with Google's and Microsoft's outlines where OpenStreetMap has none, and `raster.py` estimates
heights from Google's height raster and prints how they compare with those that are known. `build` cuts sections out of columns and asks an index for walls near a lane: a
quarter of 5,839 buildings in 2,080 sections took more than nine minutes without end and now takes two and a half. Moved here from the second place, Hanoi.

## Looking through the photograph · 23 December 2026

`tools/vehicles/look.py` draws a car from ten sides and through the solved camera of each photograph, beside and over it. It takes about a minute on a software renderer.
Review corrections. Two independent reviews found 27 faults, which the entry above already takes into account. The last ones: the builder now knows its own towns by a
mark in `town.json`, a car stays out of corners where its body would cut through a house, self-driving reaches the end of every lane and cannot ask for rescue for ever,
traffic sees the player's car at any height above the sea, nobody who waits in view vanishes, a walk never starts in a closed yard of any size, houses with a missing corner
are left out and named, and several lanes with the same arrow all turn. Each has a test that failed before.
The author's long runs after that showed two more, which nobody else has checked: a car on a short side branch whose tail still filled the lane behind it was not counted,
which closed a ring round a block in Amsterdam, and two turns from one lane that part and cross again inside a wide junction did not know of each other.

## Whole cars, rain and drawn traffic · 23 December 2026

A new place gets a car, traffic and rain from these without writing any. All come from Wanderlust, freed from its coast and tested with a second, made-up car.

- `vehicles/car.gd` opens a car folder as one node: wheels that roll and steer round one point, springs, doors, windows, lamps, and for the player's own the cabin, mirrors, screen, wipers and wet
  glass. `lights.gd`, `mirrors.gd`, `wipers.gd` and `glass_rain.gd` read what they need from the sheet, which gains `size`, `lights`, `cabin.eye` and `cabin.rain`.
- `streets/fleet.gd` draws traffic with such cars. Their wheels and springs go with the steps of the traffic, so they move alike at any frame rate. `driver.gd` gains `blink()`.
- `weather/rain.gd`, `wet.gd` and `wet.gdshaderinc`: falling rain, wet surfaces made from any standard material, puddles.
- `lighting`: a covered sky without a picture is the CIE standard overcast sky. It was black. Light that is set only once is drawn with its own sky table: shade was nearly black before. The fixed warm fill of
  `bounce_day` now dims and turns grey under cloud. Clear skies look as before. **A game that shows rain will look cooler and a little darker in the shade: compare its rain views when it takes this.**
- `tests/run.sh` runs four parts beside each other, in 1 minute 20 instead of 7 on an M2. `tests/run.sh streets` runs one. Nothing was taken out. An `ERROR:` in
  any part now fails the run, whoever prints it, and a run that is stopped takes all its processes with it. A car can be opened
  again as another one, and wet copies take up pictures that are still being made.

## What every game needs · 23 December 2026

The starter is a whole small game now, so that a new place writes none of this again. All of it comes from Wanderlust, freed from its trip.

- `interface/`: `keys.gd` (one list for keys, hints and guide), `keep.gd` (saves), `photo.gd`, `dial.gd` (time and rain), `curtain.gd`. `lighting/clock.gd`. `audio/radio.gd`, `car_sound.gd`, `air_sound.gd`.
- `streets/ride.gd` puts car, driver, traffic and their drawing together: a car parked at the kerb, somebody who gets in and out, the seat and the view from behind, self-driving, rescue, saving.
  `streets/dash.gd` draws the car's screen with a map of the streets around.
- `streets/footing.gd` has `bodies`: cars that nobody walks through. The light rig no longer warns when the sun stands straight overhead, as it does in the tropics.
- `starter/`: `main.gd`, `hud.gd` and `ears.gd` use them. Places that exist already keep their own files and can take over what they want.
- `vehicles/glass_rain.gd` `follow(speed)`: for a game that steps its own wipers, so that a save or a pause holds them.
- After review: a save that is damaged, from a newer version, not readable or not movable is never lost, and one that lacks something is filled up from what the game would save
  now. A car whose files are gone stays in the save. Nobody gets out into a wall, a post or another car (`footing.gd` `room`), and no car is set down on somebody or in the traffic.
  Nothing is saved over a save that this game did not get to read, and no traffic drives into town where a car is parked.
  Cars without doors or screen, held keys with Shift, and radio pieces that ended while they faded work too.

## Real cars in the traffic · 23 December 2026

The other cars on the road were copies of the player's, or shapes made by hand. Now they are five real models by people who share their work.

- `tools/vehicles/adopt.py` turns an openly licensed car model into a car folder: true size, wheels that roll and steer, lamps by side, dark cabin, hidden parts gone, shade baked. A car is a
  recipe in `recipes/cars`, without code. It refuses another file, a licence that forbids changes or sale, a part without a rule and a wrong size.
- `assets/cars/`: `volvo_s90`, `porsche_930`, `defender_110`, `vw_t1`, `wrangler_jk`. All CC BY 4.0. **A game that carries one must show its credit:** `fleet.credits()`, which the starter shows
  beside its guide.
- `streets/fleet.gd`: `beside()` puts every car that lies beside the player's into the traffic, and `ride.gd` uses it. `dress()` and `show_rows()` draw cars that a game moves by its own rules.
- `vehicles/lights.gd`: `own_turns` for indicators that are lamps of their own, `day` for cars from before daytime lamps. Cars without a cabin are dark inside (`lined`), and
  their far windows no longer show through the near ones, which also clears the glass of a Model Y in traffic.
- `tools/vehicles/plates.py` draws a country's number plates, and every car in the traffic wears another one. `adopt.py` lays a plate flat against a car that has no place for one.
- Existing places see no change until they add a car.
- `sheet.json` has `ends`: how far the car reaches ahead of the middle of its axles and behind it. The traffic keeps the same room on both sides of a point, so `fleet.gd` now sets the middle
  of the body there. Before, a Defender stood 31 cm too far back in its room. `show_rows` takes that point too.
- After review: a car that a saved game put elsewhere reckoned its speed from the jump, −2,216 m/s in one case, and bowed and lit its brake lamps. `car.put(speed)` sets it down
  at rest on its springs, and `fleet.settle()` does so for all: a game that puts its traffic back from a save calls it. Two cars could wear one number if their ids were words. A credit names the address of the licence too, and stands above the starter's hints. The credits travel
  inside the app: **add `*CREDITS.md` to the `include_filter` of a place that exists already.** `package_mac.py` says so. `adopt.py` checks a file before it reads it, and says what is wrong with it.

## One fleet, fewer draws, hazy skies · 23 December 2026

A second look at what the first large town asks of an engine: Vinhomes Ocean Park in Hanoi, 5,800 houses, 75 vehicles moving and 130 parked. Its own copies of `car.gd`, `dash.gd` and the number plates never reached
main and are gone.

- `streets/fleet.gd`: set `near`, and past it all cars of one folder are one draw, with paint, lamps, blinkers and number (`vehicles/distant.gd`). `standing` for cars at the kerb, `riders` for whoever sits on two
  wheels, which lean, `size` for a shape borrowed from another car. Bodies are read on another thread. **Nothing changes for whoever does not set `near`.**
- `tools/vehicles/far.py` makes the far copies. It first leaves out what nobody sees from outside and then never strays more than 15 mm, 4 mm on paint: the first version let grilles and chrome grow into white shards across
  the doors. The six shared cars have one now.
- `tools/vehicles/plates.py`: `front` for countries whose front plate has another shape and the same number, `fine` for smaller pictures. `Fleet.plates()` gives images now, not textures. `car.open` takes both.
- `streets/ride.gd`: a stalk that goes back by itself, hazard lights, a view over the bonnet, a camera arm that eases past walls, hands that take a moment, a soft way out, `rescue(to)`, traffic that the game set up. `dash.gd` shows what
  is behind in reverse, and a goal by name. `lights.gd` knows a third brake lamp, reversing lamps and lamps for a whole side.
- `streets/town.gd`: `block`, `together`, `without`. Sixteen sections are one mesh, and with `paving.together()` all level ground in it is one draw. In four street views of Ocean Park 2,765, 2,814, 2,022 and 648 draws became
  1,258, 1,133, 631 and 357, shadows included.
- `streets/footing.gd`: `furnish()` for posts, benches and trunks by the ten thousand. `streets/buses.gd`: buses on a round of stops.
- `lighting`: `scattering` 2 and `aerosol_angstrom` for haze, checked against photons counted one by one (`tests/sky_photons.py`), and `distance` with `rig.toward` and
  `anka_distance()` to draw the same air before everything else. A sky with an aerosol depth of 0.45 was a third as bright as it should be in red. **Clear skies look as before: 1 stays the default.** `mie_extinction` and `mie_scatter` of `atmosphere.gd` are colours now, no single numbers.
## People at the wheel · 24 December 2026

The cars of the traffic had dark glass and nobody in them. Now ten different people drive them, and one sees them through the windscreen and the front windows.

- `assets/people/rocketbox`: five women and five men of Microsoft Rocketbox in a driving pose, 0.35 MB and about 5,000 triangles each, in one draw. **MIT: the notice in its `CREDITS.md` must
  come with the game.**
- `tools/people/seat.py` puts any person of that skeleton at a wheel, at handlebars or on a chair, from a recipe with points in metres. Hands close round what they hold.
- `people/seated.gd` draws them. The head follows the bend, and glances at the mirror every seven seconds.
- `streets/fleet.gd`: `drivers`, `kerb` and `people(folder)`. `streets/ride.gd` uses everybody in `assets/people` by itself. `vehicles/car.gd`: `{"driver": folder}`, on the right where people drive on
  the left.
- `sheet.json`: `driver` says where the eyes are, and `ahead` of a glass how clear it is in front of a pillar, so that the back of a car stays as dark as before.
- Tail lamps no longer glow into the cabin of a car without one.
- Existing places see no change until they add the people. Without them the glass is as dark as before. A car whose `sheet.json` does not say where the
  eyes are stays dark and empty as well.
- `tools/play/package_mac.py` puts `NOTICES.txt` beside the app: the place's list of sources, the credits and licences of everything in it, and Godot's own. Nobody could open what is packed inside.
- An independent review found that last one, a crash on car sheets from before today, and a person whose limbs are quite straight at rest coming out broken. Each has a test now.

## Things on the forecourt · 24 December 2026

A charging post and a petrol pump measured from photographs, and the tools that did it, for whatever stands in a street.

- `assets/forecourt/charging_post` and `assets/forecourt/fuel_dispenser`: no downloaded mesh, no photograph and no credit to show. The pump's prices, number, colours and name are
  pictures that `recipes/forecourt/fuel_dispenser/picture.py` draws for a place.
- `props/cable.gd`: a cable or hose between two ends that falls, lies on the ground and comes to rest. `around()` finds its way past a car.
- The Model Y's sheet has its charging port: the front piece of the left tail lamp, where the owner's manual has it.
- `props/fixture.gd` stands them: `without`, `pigments`, `pictures`, `part()`, `point()` and `light()`. Copies share their meshes.
- `vehicles/bodywork.gd` has a finish `print`: a picture that is lit where its alpha is low. Cars see no change.
- `tools/solids/measured.py` solves cameras and measures together and flattens a face into a drawing. `field.py` makes closed bodies from rules, with finer steps where asked, and `tube.py`
  has `cable()`.
- `tools/vehicles/pack.py`: `seams`. Thinning weighs shading by area and gave up the narrow dark row along a gap, so its dark ran across the next wide triangle. Off by default: cars come out as before.

## How a shot feels · 24 December 2026

The weapons had right numbers and played flat. This is what lies between the trigger and the hit, with a sniper rifle as the first example.

- `weapons/aim.gd`: how somebody holds a gun. To the eye, breath, wander by stance and effort, holding the breath, the lag behind a quick turn, steps, and a kick that comes from momentum, so a pistol
  and a .50 differ without tuning. The three scoped rifles show more of it by `hold.feel`, set by eye.
- `weapons/scope.gd`: the picture through a telescopic sight, with marks of true angles, power, turrets that click, and the shadow that closes in when a kick takes the eye from the tube.
- `weapons/wake.gd`: the bent air behind a bullet, which shows where a miss went.
- `weapons/impact.gd` and `surfaces.json`: dust, chips, sparks, a column of water and marks that stay, on fourteen kinds of surface, by energy.
- `weapons/report.gd`: a shot as it is heard at the muzzle, beside the way of the bullet and far off, and what it hits, each when the sound arrives.
- `weapons/jolt.gd`: a blade stands still for a moment when it bites, and a blast is felt when its wave arrives. `weapons/trail.gd`: the smoke behind a rocket.
- `weapons/hands.gd` and `assets/hands`: two arms, in three sets, that hold every weapon and work it: bolt, slide, pump, magazine, shells, cylinder, crank, swings and throws.
- `tools/weapons/hand_poses.py` measures how hands lie from photographs: 314 hands from 269 public-domain pictures, looked at one by one. Nothing of the photographs is in the repository.
- `weapons/belt.gd`: the belt of a machine gun. `moves.flip`: a folding knife opens by its spring and is folded by hand.
- A long staff, a tiger fork and a police baton are made here from published sizes, by `limbs` in `tools/weapons/dress.py`. The old baton is gone: its maker's page says it came after one in a known game.
- `models.json` says for every model what its maker says of the origin: 27 of 43 clear, 16 silent, none doubtful. `tests/weapon_roster.py` fails when that is missing.
- `tools/weapons/range.gd`: a range to play on with every weapon that was built: guns, launchers, grenades and hand weapons. `tests/weapon_ranges.py` uses each of them on it, and once goes through them all by key and mouse.
- Five models: a 9 mm service pistol, which the roster lacked, and better ones for the sawn-off shotgun, the .50, the hunting rifle and the police submachine gun. Chosen from the metadata of all 798,759 models
  of the collection. For these five `models.json` quotes what the makers say of the origin. That is still to be done for the others.
- 19 more sounds in `assets/sounds/guns`, all CC0: heavy rifles and .45 pistols in an open field, the crack of real bullets, hits, breath and handling. Several are stand-ins, and its README says which.
- Two new fields in the sheets: `hold.feel`, how much more a kick shows than momentum gives, and `scope`.
- `tools/weapons/build.py` builds the sniper rifle with all others, as `bolt_300wm`.
- Beside it, `tests/starter.py` no longer fails on a busy machine: it asked for a step to take 0 s.
- Existing places see no change until they use these.

## Stones where they lie · 24 December 2026

Boulders measured one by one from a public laser survey, and scans to stand in their places.

- `tools/measuring/lidar.py` reads the points of a few hundred metres out of a survey of 200 billion in seconds. `stones.py` finds each stone in them: place, length, breadth, height, direction.
- `tools/scan_model.py` packs scanned models into one light file with two pictures each. Any Poly Haven model with one plain mesh will do, not only stones. It refuses what it cannot read.
- `assets/stones/boulders`: five scanned boulders, CC0, 5 MB.
- `stones/stones.gd` lays them: the nearest scan takes the measured size, sinks, leans and points like the real one, has the place's tone and is dark up to the tide.
- Tried on 727 stones that the survey shows in Malibu, a bank of boulders beside the pier and single ones on its sand and in its shallows, with nine more read off a photograph, and in tests on a flat and on a slope of invented ground.
- 655 stones cost about 1 ms (0.7 to 1.2) on an M2 Mac mini. The first version cost five times that and looked the same, see [LESSONS.md](LESSONS.md).
- `tools/play/compare_views.py` says which fixed views a change has moved and shows them side by side. `check.py --together 4` runs a place's tests in four parts at once.
- Existing places see no change.

## Real heights of land and seabed · 24 December 2026

- `tools/measuring/ground.py` reads land and seabed out of a published height model, over the network and only the part needed, onto a place's own grid. With the height of still
  water it also gives the distance to the water's edge. It refuses a grid that reaches out of the model or over a hole in it.
- An independent review found that its first version overlooked a mask in a file beside the model, took feet and scaled numbers for metres, and shifted the edge of coarse grids. A second
  look found that the reading library's own means round whole numbers and hide missing ones, so the tool takes them itself. Each has a test now, and CI installs rasterio to run them.
- Used for 6.5 km of Malibu: its road stood 2.3 m above the sea and belongs at 4.3 to 7.8. Tested on an invented coast in another projection.
- Existing places see no change.

## Car parks · 24 December 2026

A car park, forecourt or yard as it really is: its slopes under the parked cars that hide them, kerbs with dropped stretches, stalls that lean, arrows and wheelchair signs, and the stains in its tar.

- `tools/streets/lot.py` makes one from a laser survey and a plan drawn over aerial photographs. Photographs of several years give the stains: what stood there in one year only drops out.
- `streets/lot.gd` draws it and knows its height, where one walks and drives, how a car stands on a slope and which stalls are taken. `streets/lot_cars.gd` stands the cars there: whole ones near the
  eye, light copies beyond, solid for whoever comes near.
- `props/street_lamp.gd`: a pole, an arm and a head from height and reach, and where its light comes out.
- `vehicles/distant.gd` with `tools/vehicles/far.py`, and a light copy of every car on the shelf, brought forward from draft #26, which has since given `distant.gd` second colours.
- Used for the 86 stalls beside Malibu's pier, and tested on an invented yard on a slope beside a bend.
- Existing places see no change.
- An independent review found that a walker could edge into a parked car along its side, and stand on nothing a hair beyond the ground's edge, that a line with points far apart or with a corner misplaced or lost the survey, and
  that a bend tighter than the car park gave ground that folds over. Each has a test now. `lot.read` gives the ground without a picture, for a game that runs without one, and `lot.open` may be called again.

## A new town opens finished · 24 December 2026

What stays in Malibu does not help the next place, so the general part came here. `starter/new.py` and a map now give aged ground, weathered fronts with open shops, cloud, trees, lamps, wires, litter, people and traffic, out of a
**finish pack**: `addons/anka_world/finish`, `tools/finish`, `assets/finish`. Three packs: tropical city, dry coast, temperate brick. Every value in them is a stand-in and says so. A place lays its measurements over them.

- `paving/`: cracks by a second scan, a wide scan, trenches and patches, dirt, puddles. `fronts/`: streaks, dirty feet, joints, mended render, bills, shutters by the hour, writing, mirrored street. `planting/`: light through leaves.
  `environment/still.gd`, `roadside/spread.gd`, `streets/life.gd`, `assets/people/walkers`. One rule for wall ageing and one for worn paint.
- `tools/play/bar.py` says what is measurably bare against the best earlier place, and what it cannot say.
- **Older places look as before**: each of these is off until asked for. Two things to ask for soon: `"true_colour": true` in the styles of fronts, since pale plaster was drawn about 1.4 times too bright, and `grove.light()`.
- `engine.py add` takes several folders at once.
## Things that break · 24 December 2026

Panes, crates, brick walls, slabs and plaster boards that come apart where they are hit: `addons/anka_world/breaking`.

- A part is cut where it was hit, into pieces that fill it exactly. Pieces hold on to their neighbours, and what hangs on nothing falls in one lump and may break again where it lands. A wall that has lost its foot comes down.
- Cracks in glass are counted on two photographs. Toughness, splinters and stones are estimates by eye, and say so.
- On the weapon range: two windows, a brick wall, a slab, a plaster board and nine crates. Of 30 guns and launchers 29 break glass and plaster or, launchers, the wall and a crate. A stun gun breaks nothing. Pistols leave the slab whole. Blades break glass and plaster, only the hardest blows a crate.
- It needs Jolt, so `project.godot` of this repository now asks for it. All tests give the same result with it. An existing place sees no change until it uses `breaking`.
- An independent review found fifteen faults the tests had not seen, among them: parts longer than 0.2 m were not joined, whole crates were cleared away as rubble, a lump freed by the game crashed the engine, bullets flew through
  the joints of a wall, and a shotgun emptied a whole window. All are fixed and each has a test, but for the wear of a slab, which is under "Cannot". A second look at the fixes found six more, also fixed.
- Not judged by a person: how it looks and sounds in motion, and what it costs on the target machine. A large brick wall drops a frame or two when hit.
## Play in a browser · 24 December 2026

- `tools/play/stream`: a place runs on one computer and is played in a browser on another, with picture, sound, keys, mouse and fingers. For a private network. Needs Node and ffmpeg, no package.
- First used for the native Malibu. Tested with the starter, a place of ten lines and an encoder that stalls.
- The starter no longer stands still when no window draws it. Existing places keep their `main.gd`: take `if not RenderingServer.render_loop_enabled: return` out of it to play them this way.
- An independent review found the starter frozen, two games on one save after a quick return, saves lost behind a stalled encoder or a stopped server, keys let go by somebody who only watched,
  a hidden page that took over, a mouse button that stayed down, sound at the wrong pitch for 48 kHz places, and a blank page in old browsers. The server and the host have a test for each of theirs. The page was tried by hand.

## Real sand and beach plants · 24 December 2026

- `assets/sand/beach`: footprints with ruts, and wind ripples, from two scans, CC0, 1.4 MB. `shore/sand_relief.gd` takes them with `scanned()` and lays them along any shore, round its bends and
  without a repeat at even steps.
- `tools/measuring/relief.py` finds the depth of a scanned surface in metres from its normals. `tools/polyhaven.py get --heights` brings what it reads.
- `assets/plants/beach`: beach bur and sea rocket, from four photographs under CC BY 4.0, whose credits a game must show. `vegetation/shelf.gd` opens such a folder.
- `tools/sprigs.py` cuts leaves and flowers out of photographs on bare ground and takes the light of the day out of their colour.
- `vegetation/plant.gdshader`: `drape`, for plants that creep over the ground. 0 by default.
- Used on the beaches and dunes of Malibu.
- Existing places see no change: without measured relief the sand is drawn as before, and so are plants without `drape`.
- An independent review found ruts that jumped by up to half a metre between stretches on a bend, a flat scan that came out as a black picture, a loop without end for tiny pictures, and a shore that
  stayed on a material when drawn sand took it over. Each has a test now.
- `interface/legend.gd` is hidden from the start, until it has something to show. A place that put its credits beside an empty key sheet drew them as a line down the middle of the screen.

## Grain, goods and people who sit · 24 December 2026

- **Ground.** `paving/` mixed a scan's light along a straight line between two colours, which left a third of its grain. With `grain` in a row all of it shows, and the mean colour stays. Pavers may have `pressed` squares, `paving/seams.gd` lays long cracks,
  open or sealed, and a square is dug round every cover.
- **Shops.** `assets/goods/shops`: shelves, shop fronts and trays of nine trades, drawn by `recipes/goods` out of scans of Poly Haven. `fronts/boards.gd` draws signs and menus in eight open fonts, and says how much of each shines at night.
- **Pavements.** `roadside/trade.gd` makes what people sit on, eat at and sell from, and what hangs on walls. `roadside/gather.gd` melts small things near the eye into two draws a square. Seven walkers can sit low, eat, talk and serve: `keys` in `tools/people/crowd.py`.
- **People for the weather.** `assets/people/walkers_summer` and `walkers_west`, eight each, with hats of palm leaves for the first. `tools/people/crowd.py` can put one person's head on another's body.
- **Shops at night** have lamps by trade, dim corners, and throw their light on the pavement (`fronts/spill.gdshader`). **Corner houses** have windows and shops round the corner. No attic hangs over a street (`inside`). **Cars** may keep to the road (`park`, `lay_by`).
- **Fewer draws.** From 1,294 to about 500 in the view from the wheel in Saigon: `fronts.together`, `fronts.shade`, kinds of one shape share a mesh. Off for older places. `finish.middle` is a way between full and cheap.
- **A place's own.** Ground by polygon, trees by street, hedges and flowers along a kerb, plants of its own, what people add by style of house, hours for lights on towers: words for `finish.over`, in `finish/README.md`.
- **Closing a game no longer hangs.** Godot 4.7.2 waits for ever if work of low priority still queues when it stops, and the renderer compiles pipelines that way. `threads.gd` waits for the queue first. `streets/town.gd` and the starter call it. A game without
  a town should too.
- **Older places look as before.** A row without `grain`, a front without `goods()` and a kind without `washing` draw what they drew. `tools/play/cost.gd` counts draws and triangles by part.
## People who are hit · 24 December 2026

`addons/anka_world/reacting`: people rock, step to catch themselves, fall with their arms out, lie, get up, hold where it hurts, limp and die.

- Stands on [godot-active-ragdoll](https://github.com/DanilKhmyrov/godot-active-ragdoll) (MIT), brought in at a pinned commit by a script that holds our 17 changes. Three open projects were compared, two of them with the same blows on the same person.
- Getting up, limping and holding the belly are recorded people from the CMU database. The get-up that starts most like somebody lies is taken. Falling is physics.
- `assets/walkers/rocketbox`: a man and a woman with skeletons and 12 clips, 3 MB, made by `tools/reacting`.
- On the weapon range five people stand and walk. Tried with all 30 guns and launchers. How much somebody bears is made up there and belongs to each game.
- Existing places see no change. Needs Jolt.
- Not judged by a person: how it looks in motion, and what it costs on the target machine. Reaction times come from studies as a search quoted them, the papers were not open to us.
- An independent review found fourteen faults the tests had not seen, among them: whoever had got up once could hardly be knocked over again, people were drawn for one frame metres away as they got up, they got up
  through walls and at the height they had fallen from, and one swing of a sword struck them up to five times. All are fixed and tested, but for the feet that slide a little, which is under "Cannot". A second look found seven more, among them people put under the ground beside a bench. Also fixed: they now look for a place with room.
## Ground out of several models · 24 December 2026

- `tools/measuring/ground.py` takes a list of height models, the best first. Each fills what those before it leave open and is bent to meet them, so a survey of a coast can go on into the hills behind it.
  More than 5 m apart at the seam is refused, since the heights then count from another sea.
- First used for Bixby Creek in Big Sur: a coastal model at 1 m and the national one at 10 m, which lie 2.9 m apart at the seam at most and 0.2 m in the middle.
- Existing places see no change: one model works as before.

## Open country · 24 December 2026

- `tools/measuring/aerial.py`: the aerial photograph of a place on its own grid.
- `tools/streets/straighten.py`: the map's roads laid where the photograph and the survey show them.
- `tools/streets/grade.py`, `"country": true` in a town's rules: the whole surveyed ground, with roads cut into it and carried by it, instead of a plain around a town.
- `tools/streets/bridge.py` with `streets/bridge.gd`: an arch bridge from a page of measures.
- `tools/landscape/colour.py` with `landscape/`: that ground drawn in the colours of the photograph, walked and driven on.
- `water/sea.gd`: the open sea over a surveyed bed.
- First used for Bixby Creek. Work in progress: tests and guides follow.

## Plants and distance for open country · 24 December 2026

- `tools/landscape/growth.py` finds trees and scrub in a laser survey, `planting/growth.gd` reads them, and `planting/thicket.gd` grows plants by the hundred thousand round the eye on other threads.
- `tools/landscape/far.py`: hills as far as one sees, from coarse heights and a satellite's picture that takes its colours from the nearer photograph.
- `lighting/air.gdshaderinc`: the air between the eye and what lies far off, for any shader. The ground, the sea and far plants use it.
- `planting/` and `tools/planting/` come from draft #26 and now take a tone for each plant. Kinds grow beside each other, in half the time.
- `tools/measuring/ground.py` reads sheets that need a token, sheets that cover a part, and has a height for where nobody measured. `aerial.py` fetches its pieces beside each other.
- `tools/streets/fetch.py` no longer asks for the names of the people who drew the map.
- Godot reads a uniform in place of a local or parameter of the same name. `tests/shader_names.py` finds such names. Six shaders had them, five without harm. In `shore/` the seed of a hash was the wrong one.
- `starter/`: a new place begins at the door of its car, `credits` and `sights` in `data/place.json` are shown and driven to, and its test no longer asks for a car with a maker to thank.
- `tests/run.sh country`: two invented coasts from map, photograph and survey to a walk over the bridge. It found that Godot without a screen loses count of meshes made by several threads, which `land.gd` now avoids.
- First used for Bixby Creek, which existing places do not notice.

## Open country, after its review · 24 December 2026

An independent review by another model found 15 faults, and all of them were real. Each has a test now.

- **Under and over a bridge.** Whoever got out of a car on a bridge landed in the creek 72 m below. Getting out, getting in, railings and other cars now ask how high somebody stands. `Footing.below(p)` tells, and walls may say where their foot is.
- **Files.** Building a town removed any `land.bin`, and building a bridge any `piece_*`, whoever had put them there. Both now take away only what an earlier build says is its own, once the new one is whole.
- **Threads.** Land or plants that were freed while still growing stopped with an error. Threads now get `landscape/heights.gd` and copies, and nothing of a node.
- **Opening again.** `Thicket.open()` and `Grove.open()` begin anew. A thicket used to keep its old plants.
- **Joins.** Road and landscape were up to 0.6 m apart at the ends of a bridge. They now share every height.
- **Tools.** A roundabout keeps its shape in `straighten.py`, and what meets a road that is to stay comes to it. Photographs in degrees are read. Heights with holes are refused, and `else` no longer lets models pass that do not fit:
  `"fit": false` is for what is no ground. A road clears the same ground whichever way it is drawn. `from` holds for tall trees too.
- **Towns in general** look as before the open country came: dirt roads only with `"dirt_roads": true`, `heights.json` before `heights.npz`, and no need for scipy.
- `tests/shader_names.py` reads every name of a declaration.
- A second look at these repairs found nine more faults, now mended: a car door beside the railing that opened onto the drop, a file taken for part of an old bridge, a roundabout that a road runs into along its side,
  roads to be left alone that were still moved by those they join, a street overhead taken for a way out, a thicket that remembered what it grew before, ground lent by somebody with a `heights` of another kind,
  empty sheets among height models, and wheels measured at the width of the body. New files now go over old ones before anything is removed.

## Classical fronts, forecourts and islands · 24 December 2026

From photographs of Vinhomes Ocean Park, off for whoever does not ask.

- `fronts/`: `courses` (grooves across a wall), `flutes` (up a pilaster), `panel` and `panel_over` (lattice under and over a window) are drawn by the shader, near and far, and cost no mesh. `cheeks: 0` for a recess behind
  pillars that runs on. `pleat` now has three leaves in two tones, as the folded wall it was made from. `flood_tone`: a floodlight with a colour of its own.
- `finish/`: `night.lamp`, how bright lit rooms are. Behind tinted glass they were lost.
- `paving/`: `over`, a forecourt laid in one piece from the wall to the kerb, and `kerbside`, stones of another size beside the road.
- `tools/streets`: an outline with `area:highway` is asphalt, such as a bay. A strip with road all round, up to `island` metres wide, lies behind a kerb. Before it lay flush and read as a broad white line.
## Beside the road · 24 December 2026

From the turn-outs of Bixby Creek, read off a public photograph.

- `tools/measuring/along.py` pulls a road straight out of an aerial photograph, with a ruler along it, and turns marks on that picture into places. `lot_cars.gd` sets cars down there with `beside()`, solid for walkers and drivers.
  The starter reads them from `game/data/parked.json`.
- `tools/streets/straighten.py` follows the yellow line of a road (`paint`). Found by its edges alone, Highway 1 lay 2 m beside itself. It also takes `changes`, corrections of your own that go with its result.
- **The lines of a road go on past a track, drive or path that joins it.** Only the edge line opens at the mouth. Before, all paint ended before every junction. Lights, and junctions of two painted roads, stay as they were.
- **Every place of a lane has its own pace**, `net.pace(lane, s)`. The tightest bend used to slow down a lane of a kilometre, and specks of a centimetre, left by slopes and rounding, counted as bends: traffic crossed Bixby Creek
  Bridge at 25 km/h and now does so at 55. Places that take this version see faster traffic between bends. In open country nobody slows down any more where only a lesser road joins.
- `tools/landscape/growth.py`: `bare` names places where no plant stands, though a laser took a pole for a tree.
- **Traffic knows of parked cars**: `ride.setup(town, {"parked": cars.bodies(), ...})`, or `traffic.stand()`. A car that reaches into a lane leaves it narrower, and whoever does not fit past it takes another way, as beside
  a wall (`net.narrow`). `Fleet.thanks(folders)` gives the credits of any cars,
  so that a place with parked cars alone names their makers too.
- `tests/run.sh` ends a Godot that hangs after four minutes and says which test it was (`tests/limited.py`). Once in a while one did on Linux, and the build ran out of time without a word.
- `tests/along.py`, invented roads; bends and a car in the lane in `tests/anka_streets.gd`; parked cars in `tests/anka_lot.gd`.
- An independent review found twelve faults, each with a test now that fails without its repair: a corner near the end of a lane was not seen and taken at full speed, and so was a crossing of two big roads. A second lot of
  parked cars took away the first one's blocks, and freed cars left theirs behind. Traffic drove through a car parked in the lane. What a photograph showed at its edge moved the road beyond it. A lane that ran along beside
  the big road wiped out its edge line. The ruler took the longest street of a name even off the map, and wrote places that are no numbers where a line doubles back. A limit of 5 km/h became 7. `bare` could still have a
  tree in it, and the starter named no makers without a car of one's own.
- A second look at these repairs found that vehicles which stopped for a parked car could shut a whole junction, turn up inside it at the start, or steer through it. Now nobody goes where there is no room, and all that is gone.
  It also found two one-way roads that cross at a narrow angle at full speed, a corner in a lane of two metres, and an edge line wiped out for twenty metres past a lane.

## Classical fronts, evening windows, light shadows · 24 December 2026

- **Shadows of vehicles by plain hulls.** Three hundred light copies of 2,500 to 15,000 triangles, all of them in all four shadow maps, were most of the shadows in a street. Past 45 m (`fleet.plain_shade`) a vehicle now throws that of a hull of 140 triangles at most, cut from its
  copy, out to 400 m (`far_shade`). With every vehicle throwing, before and after, all shadows of three views of Ocean Park went from 8.0, 8.7 and 5.0 million triangles to 1.5, 4.2 and 0.6. Whole vehicles near by borrow the shadow of their light copy, and so do people,
  which saves little: 0.06 million at most in those views.
  A version of the same day (a166fc2) reached almost these numbers by leaving out every shadow past 90 m, and called that a saving. Houses past 40 m, and everything over 24 m, throw that of a plain box as high as it was built (`fronts.boxes`): 1.6 in place of 4.2 million between the towers of Sapphire, and from the air over them 0.04 % of the picture differs where leaving their shadows out would change 4 %. Older records need baking again for it, or take the walls of the town, small things by the pavement only to 40 m. Trees change from leaves to panes at 80 m.
- **Classical fronts**: pilasters, ribs, courses, cornices with teeth, quoins, frames and crowns round openings, iron rails that belly out, awnings, sheets of steel over shops, mansards with dormers. `palazzo` in `dry_coast` and `mansion` in
  `temperate_brick` use them. A course less than nothing is counted down from the head of its cell.
- **Windows at night** (`fronts.rooms`, `night.homes`, `.tones`, `.floors` of a pack): warm and white lamps mixed, one lamp under the ceiling with its light falling off, dark storeys, panes that let light through instead of dyeing it, roofs and high storeys that street lamps do not reach.
  A window smaller than a pixel keeps its light, so a tower still shines a kilometre off. Before, lit windows were hardly brighter from there than the wall round them.
- **Rooms by day** are lit by the piece of sky that their window sees (`walls.daylight`), and there is something over the shelves of a shop.
- **Parked cars**: rows by kind of street and hour, before shops, and off a photograph have one owner, `streets/life.gd`, and the traffic hears of each (`traffic.stand(bodies, true)`). `dry_coast` has a strip to park on in its streets.
- **One air**: `anka_distance` and `anka_air` are one function. It holds under cloud and gives each of three colours its own share. Five kilometres off the old one was 20 of 255 short of blue in clear air.
- Two shops side by side sell different things, and none has the name of one in sight. The dry coast has date palms in place of fan palms. Fixed views step aside from posts, trunks and parked cars.
## People who stand about · 24 December 2026

- `people/standing.gd` draws somebody who looks round, talks, listens or takes a picture as a real person did when it was recorded. One mesh, one draw, no skeleton in the scene: the graphics card bends it by a small picture of
  turns. `people/visitors.gd` sets several down, solid for walkers. From three metres on: whoever is met face to face needs `person.gd`.
- `assets/people/lookout`: four women and four men of Microsoft Rocketbox in everyday clothes, three with a telephone. MIT, the notice must come with the game.
- `tools/people/stand.py` makes them from a rigged person and recorded motions. It keeps each body's own lengths, leads every motion back into one stance, and holds a thing in the hand.
- The starter puts people where `game/data/people.json` says. `tools/measuring/along.py` places them from marks on a photograph, as it does cars.
- Drivers seen from behind: hair is no longer black in places. `seated.gdshader` turned the back of a card round a second time, which Godot has done by then, and shade under the hair was as deep as in a cave.
- `tests/stand_person.py` with an invented person, `tests/anka_visitors.gd` with the eight, `tests/anka_visitors_views.gd` on a GPU.
- An independent review found six faults, now mended. Hands swung up to 22 cm aside between two recorded frames, because turn and way were each taken halfway: now the point is. Somebody with missing motions stood there as an unseen
  block, somebody freed by another script left theirs behind and stopped the others, and two tests passed without any visitor.

## What a coast sounds like · 24 December 2026

- `audio/coast_sound.gd`: the sea along its real shore. Loudness follows the height of the waves, by a line of ours through published spectra, each stretch counts for itself, a cliff's edge muffles what lies behind it and takes the hiss first,
  and breakers fall as often as waves of that length do.
- `tools/landscape/shore.py` finds the shore in the heights that are drawn, and how much of the swell reaches each piece of it. Ponds do not break, a lee is quieter.
- `audio/calls.gd`: birds that each live in one patch of ground, sit on a bush or a tree that is drawn there, sing a few songs and move on. The same patch always has the same bird. Still at night and in the rain.
- `assets/sounds/central_california`: nine birds, 31 clips from 15 recordings, CC0.
- `assets/sounds/everyday`: the wind comes from a canyon now and no longer from a living room's window, which whistled and chirped every five seconds. The other 39 sounds are the same bytes. Take the folder again.
- `planting/growth.gd` says where one can sit (`perches`) and how many leaves are near (`leafy`). The starter's `ears.gd` uses all of this where a place has a shore, plants or `"calls"`.
- `tests/anka_coast_sound.gd`, and the shore of two invented coasts, an island and a pond in `tests/country.py`.
- The hang on Linux that `tests/limited.py` guards against: 2 of 85 runs of `anka_country` stood still while Godot was quitting, after all checks had passed. Then 3,049 short runs, with and without work on other threads, found none.
  Then it failed a build, and Godot's source had the cause: `threads.gd`, below.
- `tools/play/check.py` ends a test that ran out of time with everything it had started. Where `GODOT` was a script around Godot, only the script ended and Godot ran on for ever.
- An independent review found eight faults, each with a test now where a test can tell. A hill between two looks at the ground was missed, and the sea 6 dB too loud behind it: the looks lie closer and climb to the highest part.
  Breakers took their loudness from a round along the shore that was not finished, some 17 dB off. A shore that is taken away, or left by a jump, was still heard. Many small pieces of shore went loud and quiet in turns.
  Ponds at the edge of a map became the sea, and straight shores came out a fifth too short. Birds sat in the ground or next door, and leaves rustled or not by which block of trees one stood in. Ending the tests left Godot
  running. And the words about the source said more than it does.
- `threads.gd`: `settle()` lets a game quit. Godot 4.7.2 never ends if work of low priority still waits for its turn at that moment, and a group that is done can leave some behind on a busy machine. It could also have caught somebody who
  plays. `landscape/land.gd` and `planting/thicket.gd` call it when they leave the tree. `tests/anka_quit.gd` hangs every time without it.
  Checked afterwards with six runs of `anka_country` side by side: 71 of 262 hung without it, none of 298 with it. It is [a known fault of Godot](https://github.com/godotengine/godot/issues/126038) without a repair so far.

## A road longer than one place · 24 December 2026

- `addons/anka_world/onward/`: `road.gd` plays a road of many stretches without a stop. The next is read on another thread while somebody drives, the last one let go, and at each end the whole world moves by whole metres so that numbers
  stay small. `stretch.gd` is one of them out of its folder, `grown.gd` tells the plants of all as one ground. Everything that keeps a place of its own has a `carry_over`.
- `tools/landscape/onward.py` cuts a road into stretches and writes all plans for each, with the newest public photographs and laser surveys that know the ground. `tools/streets/route.py` finds the line of the road by its numbers.
- `tools/streets/crossings.py`: plain bridges out of the National Bridge Inventory and a laser survey, each with its plan for `bridge.py`, which now makes decks on any number of beams, slabs, solid barriers and kerbs too.
- `decks` among the corrections of a map: a bridge that is shorter than its line there, with approaches that lie on the ground.
- **Made anew, not only updated:** `land.bin`, `far.bin` and the sections of a town are packed, a third to a fifth of their size (`tools/landscape/heights.py`). Build towns and hills again with this version, since it does not read the old ones.
- Hills give way to the finer ground that is there while it runs (`gives_way`), so `far.py` needs no `frame` along a road. A sea can keep to a part of the water. The sea's outer edge no longer shows as a dark line from high ground.
- Patterns of ground, sea, plants and rain hold still while the world moves, and stay fine far from the first zero.
- Traffic no longer slows down for a tight turn that is far ahead: whoever had a turn at 9 km/h at the end of a lane drove at 9 km/h from its beginning. Self-driving finds its way when the point it is sent to lies nearer to the other lane.
- `streets/network.gd` finds the nearest lanes by squares, and `narrow()` looks only at lanes that are near: 47 ms for the frame that goes over a line became 9.
- `streets/bridge.gd` can be opened on another thread. It no longer reads meshes back from the graphics card, which stood still for ever if the first thread waited. `threads.gd`: `finish()` waits for a task without that.
- `tools/landscape/growth.py` drops echoes that no tree could be: one of 82 m stood on a bare ridge.
- `tools/measuring/along.py`: `zero` pins the beginning of the ruler.
- `grade.py` refused heights whose box, given in degrees, ends a tenth of a millimetre beside the grid.
- `tests/road.py` and `tests/anka_onward.gd`: two invented roads in stretches, one along a coast, one inland on the other side of the earth, driven over the line.
- After a review by another model, fifteen repairs. A stretch that cannot be read ends the road before it instead of leaving a hole, and `start()` changes nothing if it fails. Whoever is faster than the reading waits, and
  does not fall. Cars in the middle of a turn go over a line on their lane and give back the junction they held. `route.py` joins pieces of one road number only where they meet, `crossings.py` takes books with empty fields
  and bridges of 6 m, `onward.py` refuses a road that leaves both boxes and asks for American photographs only in America.
- `light_rig.gd` holds what `bind()` gets loosely, so that a place that is let go takes its pictures along. `keep.gd` has `refuse(slot, why)`: a game whose place is not there today is not saved over.
- `ride.restore()` takes a rule for free room, and `road.clear()` is that rule on a road of many stretches. `road.whose(at)` tells whose ground a point lies on.

## Open country, made right and made faster · 24 December 2026

- `water/sea.gd`: beyond its survey the sea is deep after 100 m, whatever stood at the edge. A survey that ended in the middle of a rock had left a strip without water, five kilometres long. Land that goes on there is the hills' to draw.
  `tests/anka_sea_views.gd` looks at it from above, on a GPU.
- `tools/streets`: with `"country": true` only a pavement itself is raised, with a kerb all round. Before, whatever hung together with it was, as in a block of a town, and fifty metres of pavement at a view point put a kerb along miles of coast road.
  `tests/country.py` has such a pavement. Towns come out as before.
- `tools/streets/build.py` makes a stretch of road in 84 seconds where it took more than five minutes, byte for byte the same. For each tile it had grown the whole network by three centimetres to look for kerbs.
- `tools/landscape/onward.py`: `more` gives a stretch ground on one side for a landmark that stands off the road. Point Sur, a rock with a light station 1.5 km from Highway 1, had been left to the coarse hills.
- `tools/streets/fetch.py` counts square kilometres, 40 at most, where square degrees allowed 44 at the equator and 27 in London.
- A car that was left where nobody knows the ground now, two stretches back, stands as high as it stood, in a saved game too. It had sunk by 49 m. `footing.knows(x, z)` tells whether the ground is known.
- After a review by another model, five repairs to the above: a pavement of its measured width has its wall also where the town ends, two stretches that would draw one ground are refused, a slip in the names of `more` is told,
  a provider of ground without `inside()` still works, and a car out of an older saved game stands on its street as soon as that stretch is there (`footing.elsewhere`).

## A frame of the processor · 24 December 2026

- Whenever somebody parked in a lane, `streets/traffic.gd` looked through the whole town again for each sort of vehicle: in Ocean Park, with 8,290 lanes, half a second of a busy four-core machine for each of twelve sorts, spread over the
  next frames as so many stops. Now only the lane that is shut and those that lead nowhere else change, and the first search follows the lanes backwards instead of going round and round.
- A vehicle's place is worked out once a frame, not four times, and not at all while it stands. Its way ahead is laid once for all people whom it might meet there. Traffic and driver of Ocean Park's avenue: 17.2 ms of the main thread before, 4.0 after; by the beach 23.9 and 4.7.
- `tests/anka_streets.gd` compares the quick search with the long way, and counts searches and places instead of seconds.
- `streets/fleet.gd` draws whoever stands from what already lies on the card, and looks at each again only when the eye has gone far enough to change something about it. In Ocean Park 142 to 282 of some 350 stood and were worked out
  and written in each frame: 12.5 ms by the beach before, 4.2 after. They are in the same draws as those that drive. `distant.gd` has `hold`, `done` and `let` for that. A row in `standing` that has moved must be a new one.
- `streets/strollers.gd` works out the paces of whoever is more than 10 m off up to eight times a second and lets them glide on in between, on the spot where they were thought to be. `at` and `phase` are for drawing, `body` lies up to an eighth of a second behind.
  `footing.taken(at, room)` finds what stands in the way by squares: give that to `blocked`, and do not go through all `blocks`. Strollers took 2.9 to 5.5 ms and take half.
- Traffic past 60 m from the eye is moved on in every third step and glides between. Vehicles past 120 m go to the card without their numbers and lean being thought about. A town's sections, cars that pass by ear and traffic that leaves are
  looked for less often. Ocean Park's main thread, fleet and crowd included, over four of its views: 31 to 56 ms a frame before, 12.7 to 14.2 after, on the same busy machine. While the car drives itself down the avenue 13.5.
- Whatever came in one frame, found on a drive of two minutes, worst first by the time of the processor. A bus that asked for its way: 82 ms, now about 2 to 6 (`network.route` searches towards the goal and does not look for the least of all in each step).
  Cars at the kerb of a new lane: 14 to 28, now six places a frame. A path through a park, looked through for somebody to walk on it: 20, now twelve places a frame. Plants round the eye, sorted on the main thread every 3 m: 5 to 8, now on another one.
  Who sits at the wheel is read while the town is made ready.
- `thicket.gd` and `grove.gd` sort their plants on another thread in one way. `tests/anka_scripts.gd` loads every script in two seconds: one that builds on another that has changed is found before the hillsides are bare.
- The body of the first car of a kind is put together on the thread that reads it: 3 to 18 ms that one frame had to wait for.
- The shadow of a light copy is one skin (`distant.gd` `sealed`). Copies with several corners in one place let specks of sun through where it is drawn in.
- Nobody turns up on a footway within 30 m of somebody with the same face, whether that one walks, rides or sits (`strollers.gd`: `apart`, `others`). The same woman had come three times within 20 m.
- `tools/play/packed.py` knows a picture that lies there under two names.
- The starter's `project.godot` has room for two reflection probes. The usual 64 take 509 MB on the card as soon as there is one, and the player's car has one. Two take 22.
## Rooms from numbers · 24 December 2026

- `tools/interior`: 88 archetypes of walls, openings, joinery, kitchens, bathrooms, furniture, lamps and small things, drawn from a description in JSON. Out come a GLB and the data that `handling` and `walking` take: doors, sliding panels,
  curtains, seats, taps, things to pick up, blocks, floors and the walking grid. On request the light is baked with `tools/roomlight` and the finishes get pictures. Nothing here could furnish a room before.
- A description is checked first, and a slip is told in words with the way out. `CATALOG.md` is written from the code, and a test keeps it current.
- `addons/anka_world/interior/furnished.gd` opens such a place in a game, `baked.gdshader` shows its light with the picture of each finish.
- Two examples unlike each other: a flat, and a ship's cabin, 2.15 m high, lying the other way. `tests/interior.py` draws all 161 styles, checks 49 hollow bodies and 256 sides, turns both places by 90 degrees and compares.
  `tests/anka_interior.gd` opens the doors, sits down, lifts a cup, draws the curtains and walks to every room. `tests/anka_interior_views.gd` takes pictures on a GPU.
- Moved from Mirasa. Three homes drawn by both kits came out equal in every corner, colour and collider. One fault mended: the leaves of `branch_tree` were lit from behind.
- Stays in Mirasa: reading colours from photographs, evidence and privacy rules, reflections, texture packs for each device, and setting aside faces that nobody sees. The last would move with the second place whose light page is too full.
## Smooth ceilings, coloured coves and L-shaped rooms · 24 December 2026

From Mirasa's homes, where a flat with hidden light showed what baked rooms lacked.

- `tools/roomlight`: `lightmap(..., knee=KNEE)` bends the glare beside a lamp under a limit and mixes two codes where a page lies between them. One scale serves a whole page, and a few texels beside a lit strip had left a ceiling six of 255 codes.
- A strip can have a `hue`. The colour is part of the solution, so it bounces on and both sides of a seam agree. Mirasa had put it on afterwards, on the first surface alone, and had to join every seam again.
- `check()` reads the finished pages and names steps across seams, codes that are too coarse, and dark edges that nothing explains. **Without `knee` and `hue` every byte is as before**, in two drafts and a full bake of test rooms.
- `addons/anka_world/roomlight/boxes.gdshaderinc` and `boxes.neighbours()`: up to four reflection boxes of one room mix over 0.6 m. `tests/anka_roomlight_boxes.gd` draws it in both renderers, on a screen, so the suite only compiles it.
- `tools/measuring/look.py` measures exposure and white balance from pairs of photograph and picture. It lies with the tools that read photographs, not in the lab, whose scripts run inside Godot.
- Stays in Mirasa: baking the pictures of the reflections, since it reads that project's materials, and the gates on exported files. A second place with baked reflections would move the first.

## Curtains tied back, and sheers that daylight comes through · 24 December 2026

- `handling`: a curtain may be `tied`, let `daylight` through its sheer, leave its `drapes` hanging while the sheer draws, and leave the middle `parted`. `Handling.rail()` says where the ends of a rail are that is longer than its window.
  A curtain without these fields on the same mesh draws as before, pixel for pixel in six views.
- `drape.gdshader` and the new `sheer.gdshader` share one shape in `cloth.gdshaderinc`. Whoever copies single files needs that one too.
- Mended: `curtain_mesh()` was too narrow near the floor for a sheer, which stopped 15% short there when it was drawn and left a gap in the middle. The grid is now as wide as the cloth. On drapes under 0.1% of a picture changes.
- With `daylight` a drape is drawn before its sheer. Looked at from outside, a drape had covered the sheer that hangs in front of it. Old entries still do that.
- `tests/anka_curtains_views.gd` measures the drawn edges against `outline()`, and draws everything from both sides for looking at.
## Large data outside Git · 24 December 2026

- `tools/play/store.py`: a stretch of road is some 40 MB, a hundred of them too much for Git. `put` packs what a place names into a store, a folder that a cloud drive or a disk shows, and writes size and hash into a list that belongs in Git.
  `get` brings back the same bytes, from a folder or an https address. It opens nothing whose hash is wrong, looks at all of a pack before it writes any of it, goes through no links, and never over files that were changed here unless told to, nor
  over one that somebody saves in that moment. Packs are never replaced, so an older state of the place finds its own.
- `tests/store.py`: there and back, damaged, swapped and hostile packs, links that lead out, and changed files that stay.
- A second look by the same model found narrower gaps, mended too: a folder that turns into a link while a pack is laid out, a file that somebody saves in the moment in which the disk fills up, a folder that stays out with all that is in it,
  a list with wrong counts beside right files, and files that change while a slow drive takes the pack.

## Scrub at a fair price · 24 December 2026

- `planting/leaf.gdshader`, `far.gdshader`: leaves are drawn with the solid things and no longer with the transparent ones. A frame in open scrub took 16.9 ms on an M2 and takes 13.7, one among cypresses 11.3 instead of 13.1. The edges
  are left to SMAA, which a game has to switch on. 18 views before and after look alike, and in motion the leaves flicker no more.
- `planting/thicket.gd`: `shade` tells how far plants throw shade. `onward/road.gd` sets 50 m for scrub. Trees throw it as far as before.

## Ground below trees · 24 December 2026

- `tools/landscape/growth.py` writes `floor.webp` beside what grows: where crowns and their shadows hide the ground in a photograph, and the colour of the open ground around. `landscape/ground.gd` has `below()` for it, and `onward/stretch.gd`
  takes it when it is there. A wood had its shadows twice, from the photograph and from the sun of the game, and counted as scrub besides: at three in the afternoon one stood on black. Half a megabyte for a stretch of 4 km.
  What the ground is like below real trees nobody has seen from the air, so leaf litter is not in it.
- It holds as far as the game draws the sun's shade, `shade` in the look of a road, 100 m. Beyond that the photograph stays as it was.
- `tools/polyhaven.py` `told()`: how Godot is to keep a picture, now also beside the photographs that `colour.py`, `growth.py` and `far.py` write. Without that word they lay in the graphics card uncompressed and without smaller copies.
  `ground.gd` `picture()` reads such a picture from its file as long as Godot has not imported it, as in a fresh copy out of Git.
- `growth.py` read the photograph a metre southeast of what the laser had surveyed, half a cell. Trees stand where they stood, their tone and the edge of the green move by that metre.
- A review by another model found ten faults in this and the two entries above, half of them in the store. All are mended.
- `planting/thicket.gd`, `growth.gd`, `onward/grown.gd`: everything that several threads reckon with has a type. Without one Godot could crash in the first seconds: `threads.gd` says why.

## The view out of a window · 24 December 2026

- `tools/outlook/`: what one sees from a flat, an office or a hotel room that is high up, drawn from a page of numbers into one atlas and 10,000 to 45,000 triangles: neighbours with their storeys and roofs, trees, courts, roads with cars, and
  fields or roofs to the horizon. It comes from Mirasa's homes (revision `ed8efe0`), without everything about photographed views and reviews. The move alone changed no byte of three of its views.
- `addons/anka_world/outlook/` shows it. What is far is drawn near and moves with the eye by the right amount, so a camera needs to see 500 m only. The hour comes from four settings, from numbers of your own or from the light rig.
- What differs from country to country, such as the side people drive on, car paints, house widths, shops and roof colours, is under `local`. Its defaults are invented, and the tool names those that a place left as they were.
- `tools/outlook/nearby.py` finds how far neighbours stand from the storeys that a photograph shows, through cameras that `tools/solids/measured.py` solved.
- Mended on the way, seen from two invented places: a ring of haze where the near ground ended, the skyline in front of the land for an eye 8 m aside, cars sunk into long roads by up to their roofs, seams and two greens in the grass, four lanes on a
  street of two, crowns without trunks from a low floor, a band of nothing between houses and skyline from 150 m up, sides of cars missing for an eye aside, and houses without a light at night.
- The ground is painted in order and leaves no depth. Before, its patches lay on each other in steps of 0.12 m, and the last of 25 stood 3 m above the street.
- `tests/outlook.py` casts rays at patches and cars from three eyes and spoils 1,000 plans. `tests/anka_outlook_views.gd` counts holes and flicker from 18 eyes on a real renderer. Both renderers were looked at by software rendering only, by day, evening and night.
## People at the beach · 24 December 2026

- `tools/measuring/scattered.py` finds what lies and stands about on plain ground in an aerial photograph: parasols by their round shadow, towels, boards, people by theirs, with place, size, turn and colour.
  `tools/people/gathering.py` makes a day of it, by shares and a seed for what a photograph cannot show. `tests/scattered.py` does both on two invented grounds in different light.
- `people/gathering.gd`: people and their things who come and go with the hours and the rain, never before one's eyes. `props/beach.gd`: parasols, towels, folding chairs, cool boxes, surfboards. `visitors.gd` can send its people away
  and have them back (`here`). `tests/anka_gathering.gd`. The starter reads `data/gathering.json`.
- `assets/people/chairs`: six people who sit, with recorded motions. `stand.py` sets them on a seat of the height asked for. Two more, in light clothes, in `assets/people/lookout`.
- A review by another model found eleven faults here, all mended. What belongs together may share a `party` and then comes and goes as one, also where a square ends. `kept_free` is where the player sits, `taken()` whether
  somebody does. A visitor whom somebody frees leaves no block behind. A towel stays off the edge of the ground. `gathering.py` reads the line with its beginning and direction, as the finder does, or a file of nothing but points.
- `props/shapes.gd`: the normals of `tube()` pointed inwards, so poles, lamp posts and masts were lit from the wrong side.

## Light copies that are not crumpled · 24 December 2026

- `python3 -m tools.vehicles.far` makes the light copies of all vehicles, with nothing to set for any of them: `mid.glb.bin` for 10 to 40 m and `far.glb.bin` beyond. It casts the whole vehicle in one closed skin, lays that on what is seen of the body,
  thins it by place and direction together (`tools/vehicles/thin.c`, compiled when first used) and fits directions and shade to the full body. Before, each part was thinned by itself: panels parted, layers under the paint came through,
  and the dark of a shut line was smeared over whole doors. A tenth of the paint was too dark by 0.1 to 0.5 of the full light, and now by 0.06 at most.
- A car has 12,000 and 2,500 triangles, a scooter 6,000 and 1,500, a bus 14,000 and 3,500. A copy that would tear keeps up to three times as many: the Defender with its cage has the most. Shut lines are closed from 10 m on, and beyond 40 m thin tubes are gone, such as a roof cage.
- A folder that builds on another car brings whole light copies of its own. `far_extra.glb.bin` is gone. Whoever made such a folder: run the command on it.
- The options of `far.py` are gone, and so are its functions `slim`, `sloppy`, `large`, `core` and `seen_outside`. Old command lines still work and say what is not needed any more.
- `tests/assets.gd` compares each copy with its body: which way paint and glass look, how dark they are, and how much of them lies off the body. `CALM=1` prints the numbers.

## Cars and motorcycles of other makes · 24 December 2026

- `assets/cars`: `toyota_vios`, `mazda_cx5`, `hyundai_grand_i10` and `kia_morning`; `assets/bikes`: `honda_wave_alpha` and `honda_vision`, for the traffic of Vietnamese streets. Measured in photographs with the recipes beside them; no cabins. Colours are by eye.
- `tools/vehicles/pack.py` `held`: gently curved panels that were drawn evenly on purpose are not thinned, which broke the light on them into shards.
- `tools/vehicles/twowheel.py`: wire wheels (`laced`), a shield on the exhaust, ribbed footrests, turned hubs and brake discs.

## What lies where has a name · 24 December 2026

- `tools/finish` writes `lies.bin`, what lies on each square metre of a town, and `finish.tell_lies()` gives it to a shader of the place, with names for the numbers in `paving/lies.gdshaderinc`. The channels of the other maps are not to be borrowed: `paving/README.md`.

## One way to wait for a thread · 24 December 2026

- Since the first car of a kind is put together on another thread, a street could stand still for ever on a screen: `fleet.prepare()` simply waited, and that thread waited for the renderer, which answers from the first one only. It did so at the first try.
  Whoever waits now does it with `Threads.finish()` or `finish_group()`, which answer meanwhile, in all nine scripts that had a plain wait. `tests/anka_scripts.gd` refuses any other.
- `tools/finish/dress.py` gives the same bytes in every start of Python. Styles that people add things to were numbered in the order of a set.
## A highway with cars along its kerbs · 25 December 2026

- `tools/measuring/kerbside.py` reads the cars parked along a road off an aerial photograph: where, how long, of what colour. It finds the middle of the road from its painted edges and takes `drop`, `add` and `skip` for
  what a look at its sheets shows. `along.py` lends it `taken()`.
- `streets/lot_cars.gd`: `place` and `draw` apart, so that a road is solid before it is shown. Hundreds of cars cost what the near ones cost: `reach`, squares of the ground for `blocked`.
- `vehicles/distant.gd`: `put(..., PLAIN)` draws a car a hundred metres off with about a tenth of its triangles.
- Whole cars in a lot leave their shadow to the light copy (`Distant.SHADE`), and one of each model stays loaded (`Car.kept`): the next one came with a wait of up to 34 ms.
- Whoever is caught in the gap between two parked cars, as after an old save, walks out along them.
- Rows without a `stall` are parked as before, nothing is whole beyond `reach`, and a lot that is emptied lets go of its models. The finder says so when a car it is told to add lies outside the picture or when a road has no
  painted lines, keeps one that stands across the end of it, and does not take the kept strip of one photograph for another of the same name.
- `tests/kerbside.py`: two invented streets, a wide one with lines and a narrow one without, in different light and with people driving on different sides. `tests/anka_lot.gd`: three hundred cars along two kilometres.

## Two ways to draw many parked cars become one · 24 December 2026

- `streets/lot_cars.gd` keeps `place` and `draw`, `reach`, the squares of `blocked` and the way out of a gap. Its cars are drawn as everywhere else: whole, the middle copy, the light copy, and past 45 m with the shadow of a hull. Only those are written that come, go or change.
- `distant.gd` still takes FINE, PLAIN and SHADE as its fifth word, but makes no simpler mesh of its own any more: `simplified()` is gone. It took a tenth of copies that had up to 15,000 triangles. They have 2,500 now, and simplified again a windscreen
  melted into the bonnet. 341 cars of six models along a road, seen from the middle of it: 3.3 million triangles before with PLAIN, shadows included, 1.25 now without. Cars past `plain` have no numbers, and now they do throw a shadow.
- `Car.kept(folder)` holds one of a kind, also for a folder that builds on another car.

## Paint mirrors its street · 24 December 2026

- Every vehicle near the eye mirrors the houses, trees, kerb and lamps round it, by one reflection probe for all (`vehicles/surroundings.gd`, `share`, `offer`, `about`). Only the car that the player sits in did so before. All others mirrored the sky and looked like
  blue plastic in an overcast street, and like black holes at night. `finish.gd` keeps it as `mirror`, `life.gd` and `ride.gd` take it. A game that builds its street without these keeps what it had.
- New layers: `SMALL` for what is too fine for paint, in place of layer 1 (people, lawn, goods, litter, wires of the finish), `OTHERS` and `PAINT`. A camera with a `cull_mask` of its own has to name `SMALL` now, or it sees no people: `vehicles/README.md`.
- Whoever looks back over his tail on the car's screen sees the whole cars behind him. They were left out with his own.
- The starter's pictures wait until the probe has its six faces and their blurred copies: 14 frames more.
## Real houses out of a laser survey · 25 December 2026

- `tools/houses`: `massing.py` cuts outlines into boxes with the heights and roofs that a laser saw, finds houses that are on no map and the walls and hedges between them, and with `--sheets` shows what was seen beside
  what was made, the worst first. `tones.py` reads the colour of each roof off an aerial photograph. `dress.py` gives them fronts, and lists their doors for `architecture/entry_lights.gd`.
- `fronts/`, `tools/fronts`, `pictures.gd` and `lab/memory.gd` are here, from the draft with Hanoi's share. New in them: `body: "lean"`, a roof with one slope, and `slats`, the spacing of grooves in a shutter.
- `assets/walls/coast`: eight scanned walls and roofs, with their recipe.
- `tests/houses.py` and `tests/anka_houses.gd`: a level row on a beach and a village askew on a slope, both invented.
- After an independent review: walls begin at the lowest point of a sloping roof before them, so that no sky shows between; `foot` says how deep walls go where ground falls away; the two sides of a street are measured
  apart; houses keep `clear` with their whole outline on a bend; no door behind a hedge that was seen; `edges.open`; a palm cut in two is one palm; half a set of records is refused, and a place without houses is fine.
- Plain walls had dark streaks standing on the ground: the pattern in which the shade was sampled, drawn out upwards. `anka_field_wall` in `environment/field.gdshaderinc` averages it away, and fronts use it.
  A crown whose halves are of different height is cut off whole.
- After a second look: a wall over a roof that climbs away from it begins at the wall and not a step before it; no wall is made twice in one plane; a house in the corner of two streets keeps clear of both, and is left out
  where there is no room; the index says how many `boxes` belong to it, and a cut file of them is refused.

## No picture of the street before it is there · 24 December 2026

- Paint mirrored the shared picture of the street from the first frame on, while it takes eight frames to be made. Until then it holds whatever lay in that piece of the card's memory: black, or a white glow over every car near. Now paint mirrors the sky until the picture is
  whole, and again after a leap in time or place (`cut`). `mirror.whole()` tells a capture how long to go on drawing, and the starter does. The same for a car with a probe of its own.
- `tools/vehicles/look.gd` opens cars again.

## Buses that think ahead · 24 December 2026

- A bus looks for the way to its next stop while it stands, 90 lanes in a frame. In Ocean Park one that had to go far round took 64 ms in the frame in which it left. `network.gd` has `seek()` for whoever has time: `asks.go_on(count)` until it is true, then `asks.way`.
- `lighting/README.md` says when a place sets `overcast_gain`. The default is still 1.3.

## A shorter wait for the first picture · 24 December 2026

- Before its first picture Ocean Park kept the main thread busy for 8.9 s of processor time on the machine it was measured on, and now for 4.6 to 6.1, in three runs of which the first had to share the machine.
  Half of that is work that was done twice or in the long way: a second hull for each vehicle, every lane held against every body, each sort of vehicle looked for in the town anew. The other half goes on beside the rest, on another thread:
  the ground of the town, the richer light copies, the numbers on plates, cracks in the road, and the car that somebody will sit in.
- A place asks for two of these itself, as the starter does: `Ride.Car.ahead(folder)` first of all, and `town.ahead(start)` as soon as `finish.dress()` is over and the start is known. `town.fill()` last. Without them everything is as before.
- For the first second near vehicles are their light copies, until the richer ones are made.

## The light of the sky on matt surfaces · 24 December 2026

- Under a closed sky a white wall got 0.39 of the light of the road, where 0.49 to 0.50 is right. The renderer's quick way of gathering the sky gives level surfaces too much and upright ones too little, and by a low sun those that face it nearly half too much.
  `"even_sky": true` in the profile of `lighting/light_rig.gd` gathers it evenly: 0.52, and each of six directions within a tenth of the sum of what can be seen from there. New places start with it. **Older ones keep their picture until they ask for it, and will then look different under cloud: walls lighter, ground a little darker.**
- `tools/planting` grows fan palms whose leaves part, as those of a Washingtonia do: `"parts": 14` under `fronds`. Made for the avenue of Ocean Park and held against a photograph. Every other sheet gives the same bytes as before.
- `assets/finish/common/granite.scan.bin`, slabs of flamed grey granite (ambientCG Granite002B, CC0). Concrete looked flat in their place.
- `finish.land()` says what the ground of a town sends back, from its tones and the room each of them takes, for `land` in the same profile.
- A bus leaves out a stop that no street takes it to, and looks for the one after. Before, it searched the whole town for each such stop in one frame, 44 to 50 ms, and then drove about without a goal. `buses.out_of_reach(kind)` tells which stops those are: 6 of 39 in Ocean Park, five of them in lanes with 2.8 m of room, and a bus asks for 2.85.

## Creases, and shut lines that do not break · 24 December 2026

- `tools/vehicles/lean.py` measures how a panel leans from the bands of light on it, in several photographs with known cameras. On invented bodies within 4 degrees above a crease and 7 below. `crease.py` takes an angle for each side.
- `vinfast_vf7` and `vinfast_vf9` have their creases by it. The gain is a sharp line and band, no more. The VF 9's shoulder still mirrors half as much as in one photograph, and its shape is not the reason.
- `tools/vehicles/seams.py` marks how far paint is from a gap, and `vehicles/paint.gdshader` draws the gap no thinner than most of a pixel. Before, doors and wheel arches were edged with dots from 5 m on. Those two cars and whatever is exported
  from now on have it. For the others: `python3 -m tools.vehicles.seams assets/cars/*`, which rewrites some 100 MB, so it waits for the next change of their bodies.
- The starter's `project.godot` gives Godot 16 workers. With one for each core a first start could stand still for ever, all of them waiting for shaders that nobody was free to compile. A place that exists should take the two lines over.
## A place shown in a browser is drawn once · 25 December 2026

- `tools/play/stream`: a place was drawn a second time for every other picture, because Godot draws by itself while a picture is being read back. Driving in Malibu went from 17 to between 22 and 25 pictures a second, standing
  from 23 to 28. Bixby had its 30 already and keeps them.
- Shaders were only told of time by those second draws. In a light place water and wind stood still, in a heavy one they were slow. They now keep the place's own time, to a tenth of a second in fourteen.

## From a clone to playing, with one command · 25 December 2026

- `tools/play/try.py` and `starter/place/tools/try.sh`: fetch the pinned engine, make the place, make it again after a pull that brought something new, play it, show it in a browser. What is different in a place stands in its `try.json`. From Ocean Park, where it had
  its names, versions and ports written into it. `tests/try_place.py` has an invented place with a build of its own, and `tests/starter.py` plays the starter's with the real Godot.
- `browser` does not know whether Tailscale serves already: it prints the command each time.

## How fast a place is, view by view · 25 December 2026

- `sh tools/try.sh numbers` and `pictures`, from Ocean Park: `tools/play/numbers.gd` stands in each view of `data/drive.json` while the game goes on, and `cpu.gd` counts processor time there without a screen. New places have three views to begin with.
- The starter's `main.gd` has `show_view(view)`: on foot or at the wheel, and one goes on from there. `--capture` uses it, takes another list with `--views FILE`, a leaning camera with `up`, and views from the car.
- Tried without a screen in the starter's empty place and in an invented town with a car. The numbers of a graphics card have been seen only with the software renderer and the version in Ocean Park.

## Is the water open, and does everything stand on the ground · 25 December 2026

- `tools/play/checks/water.gd` and `stands.gd`, which any place names in its `tests/checks.json`. Both come from Ocean Park, whose 47 lakes lay under a sheet of grass for a day because the map that the sheet read had changed, and no test, only a look at the lake,
  could tell. The shared one finds the sheet by its shader and asks the feet of the town where it is wet, not a list of lakes.
- `check.py` runs a shared check of a name that the place has no test for.
- `tests/town_checks.py`: two invented towns with a pond, covered by the wrong map, by no map and by a sheet that asks nobody. In Ocean Park the shared checks agree with its own: 175 of 544,480 square metres of water lie under the land, along the banks (its own, which
  asks the drawn lakes: 122 of 530,594), and 24 of 57,328 things stand wrong (its own: 11 of 55,345). Ten of the others are gates of `tools/finish` that its own never looked at.

## Parked cars leave a bus its way · 25 December 2026

- `streets/parked.gd` has `passes`, 2.5 m, and `make_way()` for cars set by a rule or a list: whoever would shut a lane to a bus stands further back or is left out. **Cars at the kerb may stand some centimetres from where they were, and a few are gone.** From Ocean Park, which had
  both a wider `room` and a function of its own for it. With the shared one and the usual `room` it has 41 parked cars more and all 39 stops in reach. Working them out took 1.9 s for 7,400 cars, as before.
- `network.gd` has `passing(body)`, which lanes lie beside a body and how near, and `takes(..., empty)`, whether a lane would do with nobody parked in it.
- `buses.gd` refused every stop that lies more than 2 m above or below zero, as those of another town. It looks from above now. Found by the test for the above, in a town on a slope.

## Road, wall and sky on photographs · 25 December 2026

- `tools/measuring/light.py`: how bright the parts of a street are beside each other, on anybody's list of photographs and on a picture of one's own, and what more light or another white point would make of that picture before it is drawn again. From Ocean Park, and gives the same numbers there.

## What stands beside a kerb stands on the ground · 25 December 2026

- `tools/finish` asks the levels that feet walk on for the height of a gate, a lamp or a tree. It had read them off its own map, whose squares are a metre wide in a large town: ten gates of Ocean Park stood 12.5 cm too low, sunk into the pavement. `checks/stands.gd` found them.
  A town that is dressed again has the same things in the same places, some of them a kerb higher or lower.
## Woods and houses as a laser saw them · 25 December 2026

- `tools/streets`: houses that the map gives no height take it from the laser survey, `above` in the rules, if it covers at least four tenths of the house. Beside the road through Big Sur the guess had been 9 to 13 metres for lodges of 3 to 5. `onward.py` plans it by itself.
- `tools/measuring/crowns.py`: how the tall trees of a place are built, out of the points of a survey.
- `tools/planting`: a tree with `tiers` can have a `tip`, a stem its own `sway`, and a plant its scanned bark (`bark_scan`), which `planting/grove.gd` puts on without a word from the game. Plants made before stay byte for byte as they were.
- `tools/landscape/growth.py`: a crown reaches 1.2 metres at most into what is kept free beside the middle of a road, which `trimmed` says, and a kind that is `lifted` keeps its breadth. `OUT.json` is of version 2, whose breadths are those drawn.
  Before, `growth.gd` made them broader once more, over whatever had been cut. It still reads version 1 as it did.
- `tools/streets/straighten.py`: the yellow line comes first and holds the search for asphalt, and is looked for again from where it was found. Through Big Sur 300 m of the road lay up to 6 m beside its line, nothing does now.
  Of two roads side by side each keeps to its own line, or to its asphalt if only the other has one. It goes no further than halfway to the other, also if that one is told to stay. A carriageway of one way is not laid under the yellow line at its edge.
- `tools/streets/build.py`: between its junctions a street follows the line of the map to 3 cm, also where it is made of several ways. osm2streets leaves out corners until a bend lies half a metre beside itself, so lanes went to and fro on their road and two stretches that were
  made apart did not meet: up to 1 m beside each other at their end. The same files also come out 2.5 times as fast, for the ground is asked about all pieces of a section at once.
- `tools/landscape/colour.py` works on one band at a time: 1.6 GB for a stretch of five kilometres instead of more than a computer with 8 has. One spot in 200,000 differs, by one step of 256.
- `planting/far.gdshader` with `far_n.bin`: from afar a stem lets no light through, keeps its own tone and stands in the shade of its boughs. Pictures without that alpha look as before.
- `tests/crowns.py`, and new cases in `tests/streets.py`, `along.py`, `country.py`, `planting.py`, `road.py` and `anka_planting.gd`, each in two unlike places.
## Depth: shade where things meet, light from wall to wall, leaves inside a crown · 25 December 2026

**Every town that wears a finish looks different with this, and every place with plants of `tools/planting`, without asking for it.** What a place has to ask for is marked so. Plants of `vegetation/` are as they were. A place that never calls `finish.sky()` gets no light from the screen.

- `finish.sky(rig)` turns on what the lighting has for depth, `rig.depth("full")`: light and shade that things throw at each other, found on the screen (SSIL). On 18 spots of a yard under a closed sky, against traced light (`tests/yard.json`, `tests/anka_depth_views.gd`),
  a town without any shade was off by 0.36 of the open sky on the mean, with its field shade alone by 0.26, and now by 0.11. `--middle` has it too, `--cheap` has not. A place that sets its own says `finish.depth = "own"` before `sky()`. Asked for: `"both"` adds a second, finer shade (SSAO), which
  made no difference on those spots. In a car it rests, since the cabin has light of its own. It fades with the day and is off in the dark: a street lit by lamps looked the same without it.
- It costs 42 MB on the card at 1280 x 720. Drawn in software it was the dearest part of a picture without much in it, 330 ms beside 257 for all else, SSAO half of that. Nobody has measured it on a real card. Drop it first if a place is too slow: `finish.depth = "light"`.
- Plants, street furniture, lawns and walkers stand in the shade of the houses round them, as ground and fronts do since long: the same map of the town, which nobody had handed them.
- A wall keeps its own half of the sky. The map says how much of it the ground sees, and at the foot of a wall the wall itself takes half. So wall feet were too dark by a fifth.
- Leaves deep in a crown get as much of the sky as `tools/planting` reckons for them. The shader had made 0.62 out of 0.34. Leaves that look up no longer have five times too much light coming through them, and have a sheen of the sky.
- Asked for: a kind of plant may bring the slopes of its leaves, `leaf_n` in planting.json. See `tools/planting/README.md`.
- Right under a car 0.03 of the light is left, not 0.16, and it falls off to the edge as traced light does.
- By day a room behind dark glass is as dark as the glass says. A share meant for lamps at night had made it twice too light.
- Filled cracks in a road are grey, not black. By eye: no photograph of one was at hand.
- `tests/anka_scripts.gd` compiles all shaders as well, without a screen. Two faults of this change would have gone out as white trees.

## Trees, shrubs and grass out of scans · 25 December 2026

Crowns that a tool had grown out of one leaf looked like green balls, and the owner asked why we do not use free scans. Now we do.

- `tools/planting` takes a scanned plant of millions of triangles (`"form": "scan"`): it follows the boughs, photographs nine sprays of the scan and sets them where the leaves grew. 4,000 to 7,800 triangles near by, 600 to 1,300 a street away, and the pictures from afar are of the
  scan itself. `grove.gd` is as it was. No graphics card and no Blender. A tree of 3.9 million triangles takes up to 2 GB for some minutes.
- Hedges, bushes and grown trees may wear sprays of a scan. Hedges have round shoulders with `round`, and no longer beat every metre with `wall` 2.
- `lawn.gd` sets scanned blades with `"turf"`, short, thin and in the colour of the ground below, which is the closed lawn. Dense tufts were tried first and looked like weeds, then like matches. Without the word it is as before.
- `tools/polyhaven.py get` brings the opacity of a plant's leaves, which its glTF does not name.
- [assets/plants/street](assets/plants/street): nineteen kinds for a hot wet city, 27 MB, for any place by `engine.py add`. Thirteen come out of CC0 scans, pinned in [recipes/plants/street](recipes/plants/street). None is of the species that stands in Hanoi: height, breadth and colour are of the real one where a photograph gave them, the leaf is not.
- `ball` has its colour from one clipped bush on a photograph under a closed sky, read beside lawn, kerb and sky. With the guess it had come out near black. A telephone lifts shade, so this is good to a third or so.
- Slopes and thickness of a scan's leaves lie beside them in `ID.leaf_n.bin`, which the leaf shader has read since the entry above.
- Palms: `crook` and `vary`, and two CC0 scans of palm bark in place of rings that stood like a ladder.
- `planting.json` tells the height that a mesh has, twigs and all, where it told the sheet's: a bush of 1.1 m stands 1.3 m high.
- Checked by `tests/scanned_plants.py` on an invented tree, by `tests/anka_planting.gd` and `tests/assets.gd`. Seen by software rendering only.
- `sh tools/try.sh pictures` gave 1280 by 720 and not the 1920 by 1080 that it says, because a capture has a size of its own. It now asks for it with `--size`, which the starter knows. A place that has its own `capture()` has to read that word.

## A game that goes on begins sooner · 25 December 2026

- `onward/road.gd`: `start(id, at, within)` and `fill(at, within)` wait only for stretches of the road that near. The others come while one plays, whole, as they do on the way. Without `within` all is as before.
- `landscape/land.gd`: `fill()` gives all pieces to the threads at once and no longer sorts what is left for every eight of them: a sixth faster.
- `onward/README.md`: read a saved game before anything is built. Bixby Creek had built its first stretch and then the one where somebody had stopped.

## The floor of a wood · 25 December 2026

- `landscape/ground.gdshader`: a fifth scan, `litter`, lies under trees, from place to place another part of it, so that no tile shows. Without it nothing changes.
- `tools/landscape/growth.py`: `under` says which plants stand below the trees, on what share of the ground and how high. They stand in drifts, off roads and houses, and more of them on slopes that face away from the sun. Where they stand is a
  guess, and the tool says so: no survey sees through a wood. It takes one byte for every second cell, 200 KB for a stretch of six by five kilometres. Files without it are read as before.
  Each kind of tree may name the colour of its `litter`, and `floor.webp` has it below its crowns: on photographs of Big Sur the ground is red under redwoods and nearly grey under alders.
- `planting/growth.gd` `under()`, `onward/road.gd` a third thicket, `planting/thicket.gd` plants as broad as they are made: a breadth of 0.
- `tools/planting/scanned.py`: low plants that somebody modelled from life, near as they came, farther off a tenth of the triangles, afar a picture. First used for the sword ferns of Big Sur, from Poly Haven's `fern_02`.
- `tools/polyhaven.py` brings the picture that cuts leaves out, which a model does not name. Without it a fern is a bunch of green ribbons.
- `tools/planting/draw.py`: a bent pane that is seen on its edge no longer smears its picture over the plant.
- Cost between the redwoods on an Apple M2: 0.4 to 0.6 ms of 14 to 18.
- Tests in `polyhaven.py`, `planting.py`, `country.py`, `anka_country.gd`, `road.py` and `anka_onward.gd`: two plants unlike each other, two coasts, two roads of which one has nothing below its trees.
- `onward/road.gd` reads the next stretch, and `streets/town.gd` its next section, through `threads.gd` `loading()`: Godot's stand-in for a renderer lost count of meshes that two threads made at once, and a test failed by chance at its very end. With a screen nothing changes.

## Archives that drop a call, and a sea without photographs · 25 December 2026

- `tools/measuring/network.py`: `ground.py` and `aerial.py` ask again after 2, 4 and 8 seconds when an archive in the network drops a call. Before that they make GDAL forget what it was sent. It keeps an answer that broke off, and asking again
  without that gave the same wrong bytes. A stretch of road reads some hundred pieces, and one lost call had ended the work.
- `tools/measuring/aerial.py`: `sea` in a plan. Nobody photographs squares of open sea, and a coast that has one was refused. They take the colour of the water beside them, only where the survey of heights says that all of it lies under water.
  Land without a photograph is refused as before. `tools/landscape/onward.py` writes it into the plans of a coast.
- Tests in `ground.py`, with a server that breaks off its answers (`tests/moody.py`), a sea in the east and one in the south, and in `road.py`.
- `tools/streets/town.py`: a street that joins at the end of a bridge no longer counts as one below it. A drive that crossed the end of Castro Canyon Bridge by 0.3 m had taken the bridge out of Highway 1, and both lanes turned round before it.
  `other_levels` in the report of a town now names the ways that are left out, and `build.py` prints them. It was a number, and nobody had looked at it.

## A road under trees · 25 December 2026

- `tools/streets/straighten.py`: `older` in `paint` names pictures of other summers. Where trees hide the yellow line in the newest, another one often shows it, since the trees lean and throw their shade another way. What lies beside the newest there,
  a metre or two, is measured where both show the line, and taken off. On Highway 1 past Nepenthe the line is seen on 83% of the way in place of 77%, and the road lies up to 4.8 m elsewhere than with one summer.
  `"summers": 2` in the style of `tools/landscape/onward.py` plans them.
- `houses` in the same plan: outlines that reach into the road that was found move the shortest way out, as one with whatever shares a wall, and by 8 m at most. The map draws houses under trees as roughly as roads: 5 of 103 stood in a road here, one of them
  on a bridge. Each is printed with how far it went, and one that finds no room stays. The corrections go into OUT.json, so that streets, plants and house fronts all know. `onward.py` asks for it.
- Tests in `along.py`: a wood over a bend with a map that guesses there, in two unlike settings, and houses in the way at two angles. In `road.py`: which summers are planned.
- `tools/streets/grade.py`: under a bridge that runs aslant to the grid a corner of the landscape lay in the asphalt, two metres wide, where the deck begins. It stays 20 cm below the road there, and where that leaves a slit beside the asphalt a wall of soil closes it. Tests in `country.py`: bridges at four angles over two grids.
- `tools/landscape/colour.py` `shade`: a bank in deep shadow came out nearly black, and stayed so at noon. Ground that is darker than this takes the colour and the green of the nearest open ground in the light, where the laser survey (`high`) knows no plant; a dark wood and the sea stay as they are, and it prints how much. Files are named from the folder of the plan. The infrared cannot tell the two apart: to it 85% of the bare ground in shadow was green. Off unless asked for; `onward.py` names the survey. Tested in `country.py` on two coasts.
- `streets/footing.gd` `gets_out`: between cliffs it paced off square kilometres of hillside in search of a road, and whoever got out of a car there, or began a game there, waited for minutes. Whoever can walk over a hectare of open country counts as free now; a yard in a town is one however large it is. Tests in `anka_country.gd`: a hillside behind walls on two coasts, a small yard in it, and a large paved one. `standing` looks every half metre close by and wider the farther out it is: from the middle of a bay it had asked of more than a million places.
- Out of the review of these: houses move into no drive or path either, whose lines nobody corrects (`aside` takes them as `others`); a short bridge over a street keeps it, wherever that street has room below it; older summers are asked also where the newest shows nothing of a road;
  a summer counts as whole by what the outlines of its sheets show together; the line of two pictures is compared 256 points at a time; and the key to an archive is asked for again if it breaks off. Each with a test.

## Modules without circles · 25 December 2026

- Nine of 31 modules needed themselves by way of others: water needed the long road for twelve lines, and the long road needs water. Two moves end that, and nothing that is drawn or driven changes.
  `onward/origin.gdshaderinc` lies at the root as `origin.gdshaderinc`, beside `threads.gd`. `vehicles/bodywork.gd` with its six shaders and `wet.gdshaderinc` is a module, `dressing`, since petrol pumps and charging posts wear those finishes too, and people are read with it.
- `vehicles/bodywork.gd` still leads to it, for places that load it from there. It extends the new one, so whoever tests or types `car.body` against it loads the new path. The shaders and `origin.gdshaderinc` have no such file at their old path. No place on the fourteen newest branches of Wanderlust names them.
- `vehicles/surroundings.gd` and `roadside/lamplight.gdshaderinc` lie at the root for the same reason: passers-by, lawns and goods keep out of what paint mirrors, and leaves, walls and seats feel the street lamps. Both old paths lead there.
- `tests/circles.py` names a circle for every module that is in one, with the files that close it, and fails. It also fails when something at the root needs a module, and when a path leads nowhere. `--who` shows who needs whom. On the commit before this it names seven circles. Data files, scenes and `class_name` are not followed; the addon has no scenes and no `class_name`.

## What may be asked of the ground · 25 December 2026

- `underfoot.gd`, at the root, is the one place that says what plants, sounds, feet and wheels ask of whatever is underfoot, what each question means, and what holds where a ground leaves one out. It was spread over 12 looks for
  a function in six scripts, and they did not agree: a car that left its lane on a ground without `ride()`, or was left behind on one that `knows()` its end and has no `elsewhere`, broke the script and stood at the zero of the world. No
  place that we know had such a ground.
- Whoever keeps a ground looks at it when it is handed over: the driver, the traffic, a walker, `footing.beyond`, `growth.gd`, `coast_sound.gd`, and the wayfinder if it gets a grid. What it cannot do without and does not find is named once,
  at that moment. What may be left out is asked through functions in `underfoot.gd`. The ground itself stays what was handed over.
- For the grounds of this repository nothing changes but the cost, measured in turns on the cloud machine: a driver's `stand()` takes 9.1 us instead of 8.9, once a frame, a walker's step 7 as before, and handing a ground over 2 to 3 instead of 0.3.
- `tests/anka_underfoot.gd` asks 15,000 places of three towns and two coasts, among them walls, decks with land below and ground past the edge of the map, whether what `footing.gd` and `land.gd` say fits together, and tries grounds that
  leave out one thing or another.

## A drape hides its sheer · 25 December 2026

- `handling/drape.gdshader` is opaque. It wrote `ALPHA`, so in the Compatibility renderer on Apple and phone chips the sheer behind it was drawn in front. Forward+ and software renderers looked right.
- `handling/sheer.gdshader` draws every sheer. One without `daylight: true` looks as before.
- `tests/anka_curtains_views.gd` paints the sheer red and looks at the drape. It fails on the shader before this, in Compatibility on a Mac.
- Two lessons: this one, and lamps that a VoxelGI takes although their bake mode says no.

## A held thing comes all the way back to the hand · 25 December 2026

- `handling/handling.gd`: a thing that had gone out to a surface stopped short of the hand by its last step, 5 to 42 mm in three runs of one check depending on the frame rate, and stayed there while it was tipped or carried on. `tests/anka_handling.gd` fails on the code before this.

## Basics, things, systems · 25 December 2026

- `addons/anka_world/README.md` names every module in one line, in three layers: basics that serve whatever stands there, things, and systems that join several kinds of things and keep them going. A module may need its own layer and earlier ones.
  All 32 kept to that already, so nothing was moved. Which layer a new one belongs to is said there.
- `tests/circles.py` reads that page. It fails when a module needs a later layer, when a folder has no row, two of them or a row no folder, when a row or a heading cannot be read, and when something lies loose at the root that the page does not explain. `--who` goes layer by layer.

## Anything can hit anything · 25 December 2026

- `blow.gd`, at the root, says what a blow is and how whatever is hit answers, for bullets, blades, fragments, blasts and cars. Things that break and people who react answer it, and so can anything of a place's own.
- `matter.json` and `matter.gd` are the one list of what things are made of. It takes in `breaking/materials.json`, which is gone, and the names that `report.gd` had of its own. `asphalt` and `rubber` are new, rubber a STAND-IN.
- `weapons/lands.gd` joins shots, blades and grenades with marks, sounds, things that break and people. That had lain in `tools/weapons/range.gd`, so every place would have written it again.
- `Blast.fragments()`: a fragmentation grenade throws 1,200 pieces of 0.17 g at 2,050 m/s, from its filling and its metal. They put standing men out of action to 15 m, which is the published radius and was not used. `blast` in its sheet stays
  for games that want one radius, `pressure` is the wave alone, and `breaks` is what walls feel, for all that explodes.
- `reacting/bears.gd` says what a wound, a blast or a car does to somebody, and a game may put its own in its place. `body.reset()` ends a limp as well.
- `streets/solid.gd` makes a town solid for bullets and rubble, `streets/hulls.gd` cars. `streets/bumps.gd` is what a car runs into: people are thrown 4 m at 20 and 15 m at 50 km/h, where sliding with 0.6 gives 3 and 16, a wall of bricks takes
  half the speed of a car at 50, a slab of 20 cm stops it, and along what does not give a car slides. `ride.bumps` for the player's own, by hand and by itself.
- `Blast.reach()` found nobody who stood on a street or beside a car made of triangles, since Jolt counts each. `Blow.around()` asks again until all are found.
- Changed for whoever used the range's rules: a blade that only touches a head no longer kills, below 60 J, and a blast pushes loose things by the size they show it. It had pushed a can as hard as a man.
- The range has a car to shoot at and one that comes through (K), and `--cars`. `--break` and `--people` now try grenades and charges too: `--break` had passed with a script error and without a look.
- `tests/anka_blows.gd`. Not here: dents, broken lamps and flat tyres of cars, houses that break, bullets that go on through what they hit, and open country that stops them.
## Two changes that met in main · 25 December 2026

- `tests/anka_country.gd`: its yard was its own open country and had no `floor_at`, which `underfoot.gd` asks for since the change before. Each was green by itself; together `country` failed on `main`. The yard lies in a steppe of its own now.
- `tests/run.sh`: this part of `country` failed without a word. It shows what the engine said.
## Cars stand on the road again · 25 December 2026

- **Changes every car, bus and scooter without asking.** Seen from behind, a car seemed to float: the road under its tail kept 0.70 of its light where it had kept 0.36 before, and by night or in `light` nothing took the rest. On 25 December the dark under a car had been made lighter by what light found on the
  screen added in a view from the side. That effect does not see an underside that the eye does not see, and it is off by night and in `light`.
- The dark is right by itself now, wherever one looks from. It is made of what takes the sky from a spot, the body over it and the sides beside it, by the length, width and height in the sheet, in place of one curve for all. Beside the car the road is darker as well, since a side of 1.6 m takes half of the sky at its foot, and a bus reaches three metres.
  With light found on the screen both together come out darker than traced, by 0.1 to 0.2 close to the body.
- In the sun only the sky's share goes, so a road that the sun reaches beside a car loses little, and lamps give nothing back.
- One quad as before, but larger: 5.4 x 8 m for a car in place of 2.5 x 5.2 m, lit in place of unlit, and a shallow dish, so that a road with a camber does not come through its rim. Not timed on a real graphics card.
- `tests/ground_shade.gd` holds the shader's own functions against light traced under a VF 7, a Model Y, a bus and a scooter at 820 spots, and what the camera behind a car sees by itself.
## The VF 7's rear bumper reaches as far down as the car's · 25 December 2026

- `vinfast_vf7`: the lower edge of the rear bumper stood 4 cm too high in the middle and 3 at 0.7 m, so that a camera behind the car saw road where the car should be. It is traced now, in three photographs, and the seam between
  black and grey with it. In the two close photographs both lie within 12 mm of it. From the chase camera the car still shows more road below it than the Model Y: the real one does.
## Parked cars belong to their street, and lawns drift between green and yellow · 25 December 2026

- `streets/parked.gd` throws its dice by the name of a street and where a lane begins, not by the number of the lane. After one more street on the map every parked car of Ocean Park had stood elsewhere. **They stand elsewhere once more with this, and then stay.** Each car also says its `lane`,
  since its `id` no longer does.
- `mixed` says how soon a row of parked cars is broken by a gap. With 0.22, as before, a street that is not half full still has rows of eight cars and more. With 0.7 two or three stand together, and as many in all.
- Two faults that the new dice showed: round a bend the nose of a parked car could reach over the middle of its own lane, and cars of one row all left for the day together, since two words that differ in their last letter alone have nearly the same number.
- `paving/`: a row may `drift`, `{"tint": [1.5, 1.05, 0.95], "metres": 11}`, for lawns that are one even green from thirty metres on. Blades wear it as well, and `Paving.drift_of(row)` gives it to a place that draws its land from afar. Off unless a row says so. Measured on one drone photograph
  of a mown lawn: red to green goes from 0.42 to 0.62.
- `assets/plants/street`: the leaves of `fan` give back twice the light and those of `hedge` 1.5 times. Under a closed sky the crowns of three photographs have half the light of the lawn beside them, ours had 0.28 of it. The hedge has the colour of the bush whose leaves are of the same scan, for no
  photograph shows it. Every other file came out as before.
## Behind shop windows · 25 December 2026

- **Cafés look into a room in every town that has them, without asking**: a counter with somebody behind it, and two rows of tables, chairs and guests at 1.5 and 3.2 m behind the pane, which shift against each other as one goes by. They were bands of colour and table tops without legs. Scanned furniture of Poly Haven and people of
  `assets/people`, drawn once by `recipes/goods/rooms.py`.
- **Every shop with 2.9 m or more over its floor has something over its head**: menus, more shelves, pictures or an air conditioner by trade, and lamps, a duct, tubes or a fan that hang. Goods ended at 2.4 m, whatever the height of the window.
- Asked for: signs may name three more trades, `restaurant`, `salon` and `clinic`. Where the pictures are missing, a café or a pharmacy stands in. The three packs name them, for towns that are dressed from now on.
- Asked for: `fronts.signs_by_day(0.5)`, or `signs_by_day` in a pack's `walls`, lets lit lettering burn by day.
- **A sign that names no trade hangs over a bare, painted room.** Goods were drawn by lot there, so a kindergarten could have a baker's shelves. Give such signs a `trade`. Goods by lot stay where no sign has words at all.
- No geometry and no passes. One more array of pictures: 27 MB on the card as it is read, 7 MB once `tools/play/pack.gd` has packed it, 0.3 MB to download. At most six pictures are asked for at a spot of a café's window where there were two, and four of a shop with shelves in place of two. The first thing that is hit ends it.
  Drawn in software, a picture half full of windows took 206 ms of all threads with cafés, 193 before, and 283 with bakeries, 274 before, of which 100 go to the empty picture. Not timed on a real graphics card. `--cheap` has none of it.
## Trunks are seen from outside · 25 December 2026

- **Changes every tree of `planting/` without asking.** The corners of all wood lay in the wrong order, in every file that `tools/planting` had written: 162,848 triangles in 43 files. The engine leaves out what it sees from behind, so one looked through the near side of a trunk at the inside of its far one. The foot ended
  in a light crescent of the ground inside it, its lower edge curved upwards, and light came to the bark from the wrong side. Trunks are round now and stand on the ground.
- `tools/planting/mesh.py` puts wood the right way round as it writes a file. In the finished files of `assets/plants/street` and of the plants in `tropical_city`, `dry_coast` and `temperate_brick` only the order of corners is another, no byte beside it. Leaves are drawn from both sides and keep their order.
- Pictures from afar stay as they are: grown plants are painted as strokes, and for scans only the way a corner faces counts, which was right.
- **Whoever grew plants of their own turns them**: `python3 -m tools.planting.mesh game/assets/plants/*/*.glb.bin`, no scans needed. In Bixby these are the redwoods, alders and cypresses, ten files. A plain model from elsewhere is not touched.
- `tests/planting.py` looks at the wood of every plant file that is given away.

## Scooters stand on their two wheels · 25 December 2026

- **Changes parked and driven two-wheelers without asking.** The ground was asked for a height under four corners, as for a car. A scooter half on the pavement stood at the mean of both, 6 cm over the road or as deep in the pavement: of 4,820 wheels in Ocean Park 610 hung in the air and 3,494 were sunk by 2 cm or more. Now 11 are, on the
  very edge of a kerb.
- `Fleet.kinds()` says `two_wheels` of whatever has all wheels in its middle, by its sheet, and `Underfoot.stand(ground, pose, kind)` goes by that. `Footing.ride()` takes a width of 0.
- **On a slope parked cars leaned twice as steeply as their street**, up to 20 cm from one end to the other at one in ten. `parked.gd` gave `ride()` a pose that followed the slope already. It lays every pose level first now. Flat towns see no change.

## Where people park, by kind of street · 25 December 2026

- Asked for: `parked.ways = {"residential": {"road": 0.5, "half": 0.35, "up": 0.15}}` says for each kind of street which share stands on the road along the kerb, half over the kerb, or on the pavement. Without it cars stand as before: more than three quarters of each on the pavement, so that the lane stays free.
- For cars on the road the traffic has to go somewhere. A town whose folder holds `parking.json`, `{"strip": 2.1, "lanes": [...]}`, keeps a strip along the kerb of those lanes for them. Both ways of traffic share what is left and drive side by side past the parked cars, as wide as the road allows, and are back on their old lines at every
  junction. Lines on the road, kerbs and turns stay. `Network.give_way()` does it, for roads with one lane or one each way.
- Buses do not go where less than their width is left.
- Counted in Ocean Park on one drone photograph with a solved camera, four villa streets, 34 cars: 18 on the road, 11 half up, 5 on the pavement, 31 of them on the same side of their street.

## Cars are wrecked · 25 December 2026

- `vehicles/wreck.gd`: metal goes in by the rule with which crashes are reconstructed, fitted to three tests of the US government, one of them of the car we have. One coarse grid bends the full model in the shaders of `dressing/`, and says where
  glass, lamps, tyres, wheels and the hull for bullets are now. Side windows burst into crumbs, windscreens crack and stay.
- `streets/wrecks.gd` joins it to walls, other cars, people, shots and blasts. `driver.gd` tells what a crash leaves in the metal (`crashed`), and with `hard` it drives as a real car does against a wall. Off unless a place asks for it.
- The range has a block of concrete for its fourth car (K), and a wreck stays to be looked at.
- Looked at and not used: [carcrashsimulator](https://github.com/lightcodegit/carcrashsimulator) (MIT) pushes each corner of a light model on the processor by a round dent. Ours have 320,000 corners, and a round dent is not what a wall
  leaves. `RoniSaroniemi/car-sim-lowpoly` (MIT), which bends a skeleton of nodes, could not be opened from here and was not read.
- Stays out: nothing. It is all shared. Not here: parts that fall off, airbags, steam, fire, traffic that crashes by itself, and nothing was seen on a Mac.

## Houses break · 25 December 2026

- `streets/ruins.gd`: explosions and the player's car open the walls of any town by `tools/streets`, with a bare room behind. Blocks over an opening bridge it but for a triangle, over a wide one the wall above falls, and with half of a storey gone the
  house. Feet and wheels go where nothing stands any more. Nothing is made before it is hit, and without it nothing changes.
- `breaking/`: `carve.gd` cuts a rectangle out of a drawn wall. `breakable.gd` has `blocks()`, `loosen()`, `let_go()` and `stands()`.
- `fronts.gd`: `breaks`, `open()`, `seen()` and `raze()`. `streets/solid.gd` changes one finish of a section, `footing.gd` knows openings and rooms, and `driver.gd` asks `wall_gives` before it crashes.
- The range has a street: `--street TOWN [FRONTS]`.
- Known by their descriptions only, and not used: [shattergrid](https://github.com/JulianDr14/shattergrid) (Apache-2.0) breaks a world of voxels that it draws itself, and ours are triangles and shaders. `godot-destruction-core-lite` (MIT) is for 2D.
- `tests/anka_ruins.gd`. Stays out: nothing. How large a hole is, and when a house falls, are estimates by eye, and nothing was seen on a Mac.
## Houses that stand alone · 25 December 2026

- `tools/houses/scattered.py`: every house of a town in open country, measured on ground of its own, under trees where need be, coloured and dressed. `--shifts` finds outlines that do not lie where the laser saw their house. `given`
  takes what somebody measured by hand. `massing.py` stays for rows along a street and makes what it made.
- `tools/houses/dress.py` knows `base`, `deep` and `soil`, chooses by `use` and `id`, and has `low` for storeys that nobody could stand in. The 120 houses of Malibu come out the same to the byte.
- `tools/streets/town.py` reads `shift` and `outlines` in the corrections of a map.
- An independent review found ten faults, each with a test now. Bare slopes passed for roofs. Now soil counts as none, and a third of an outline has to stand 1.5 m high. Of 277 houses five lost a roof that had been read off soil and boughs. A house
  moved out of a road was shifted once more by whoever read the corrections, and one with a new outline was not moved at all: `straighten.py` writes `aside` for it, in metres. Two shifted houses with one wall went
  twice as far at their common corners, and a fence at one was pulled along. A house whose middle and whose walls lie in different sections could be drawn twice or never where a stretch with real houses meets one without.
  Colours were read where a moved house stands and not where the picture shows it. Doors opened into 0.8 m of soil. Of two surveys the first by name was asked first and not the newest. An answer that broke off was
  taken for whole, a point without a height for a roof, and a rebuild that failed left no houses at all.
  Its second look found six cases more, among them a corner that an extract lacks and that got a made-up place, and a house pulled out of shape by the road at its corner. Points fetched without the names of their
  surveys are asked for again, a door that is all of a wall opens into no bank either (what stands below the floor, such as piles, stays open), and `shift` and `aside` refuse roads.
- `scattered.py`: a low shed at the back of an inn no longer pulls its floor into the ground. The floor follows the eaves of all but the lowest tenth of a house. 48 of 358 had stood up to 0.9 m too low, with soil before their windows.
- `onward`: a stretch with `houses/` shows them in place of the town's boxes, for its own side of the line, and `road.light()` lights them all. `tools/landscape/onward.py` writes the plan for each stretch.
- `fronts`: `lights` and `lights_up` for windows with thin bars, `own` for a part of a town, `lie()` for a world that moves. Towns with the same walls share their scans, and scans of two sizes may lie together.
- `tools/measuring/lidar.py` keeps its connections open: 45 seconds for what took more than six minutes.
- Known from 358 houses beside Highway 1 in Big Sur. `tests/lone_houses.py` builds a wooded hillside and a plain whose map is wrong.

## The dark at the foot of things falls on whatever ground is there · 25 December 2026

- **Changes every place with vehicles, posts or trees without asking.** The dark under a car was a quad at the height of the road, so a pavement 12 cm higher covered it, and light copies had none at all, which most parked cars are. Now each has a low box, and its shader reads from the depth on the screen what ground was drawn there: road, the
  face of a kerb, slabs, a slope, a deck. Nobody has to say how high the ground is, and a car that climbs a kerb needs nothing new.
- **Light copies of cars, buses and scooters have it**, all in one draw, up to 80 m. **Lamp posts, poles, bollards, tubs and the trunks of planted trees** from 3 m up have a round one, up to 45 m, as thick as their mesh is a foot over the ground.
- It leaves out what rises from the ground past 0.23 m: walls, legs, other cars' wheels as seen from the side. At the rim of a wheel only the samples on the ground get darker, with or without MSAA. Two cars bumper to bumper leave 0.47 of the light between them, traced 0.43.
- `lighting/foot.gd` for whatever else stands: `plant(Foot.upright(radius, high), poses)`, `follow(eye)`. `vehicles/ground_shade.gdshader` has moved to `lighting/foot.gdshader`. `car.under` is a box, with its extent in `custom_aabb`.
- Costs one draw for all light copies, one for posts and one for trunks, and a copy of the picture's depth if nothing else has asked for one. 300 light copies in view: 13 draws in place of 12, and 7 % more time in software. Not timed on a real graphics card.
- Not in the pictures that paint mirrors, which have no depth to read. In the browser's renderer it does not know the sun, and is as dark on sunlit road.
## Windows without curtains · 25 December 2026

- Asked for: `curtains` in a palette of `fronts`, from 1, as before, to 0. Three rooms in four had something drawn before the window, whatever the house. On two photographs of a row of new shophouses none of some thirty upper windows has any, and they are evenly dark.
## Slopes, circles, concrete · 25 December 2026

- `planting`: bushes and ferns lie along the ground. Each was upright and pressed flat before, so on a steep bank it stood out like a shelf. `growth.gd` and `onward/grown.gd` have `slopes()`, `thicket.gd` and `far.gdshader` shear by it, near and far.
  Trees and level ground are as before, and so is whoever tells `thicket.gd` nothing about slopes.
- `tools/landscape/growth.py`: a bush beside a road is as low as keeps it out of the lanes. It was free to stand anywhere in its cell and is broader than that, so some hung over the white line. Build `growth` again.
- `tools/houses`: `scattered.py` finds circles in the outlines of a map, one or several side by side, measures how high each stands and gives it a flat roof or a cone. `dress.py` puts walls round it, `fronts` has `body: "cone"`, and `round` chooses a style.
  Nothing changes for houses without one: the 120 of Malibu come out the same to the byte.
- `tools/streets`: with `"concrete_roads": true` what the map calls concrete gets the finish `concrete_road`, under the same paint. Off unless a place asks.
- Known from the road past Partington Ridge: a gallery in three redwood tanks came out as grey blocks, and four bridges whose decks the map calls concrete were paved with asphalt.
  `tests/lone_houses.py`, `tests/country.py`, `tests/streets.py`, `tests/anka_country.gd` and `tests/anka_onward.gd` hold all of it, each on two slopes or in two places.
- A review found twelve cases that the first version got wrong. A bush on the line between two stretches lay flat, and stretches whose origin is a whole number stopped the script. Walls of round parts ended too early or too late where another part
  meets them: every one is cut now exactly where the outline of the other crosses it, `footprint()` and `clear()` in `dress.py`. A round part in a box was taken for a party wall as wide as its square. Bushes were measured from the cells of a road and not from
  its line, up to a cell too near, and the least size overruled the room there was. A concrete way had round ends that lay on the asphalt beside it, and the finish had the name of the one for bridges. A square without corners counted as a circle, a point drawn
  twice hid one. A tank whose roof no laser saw became as low as its ground: it takes the height of the broadest beside it, or is a guess where that is half of the house.
  Its second look found more of them. A road narrower than a cell kept no bush away. Points on a bough over bare ground made a cone with its eaves in the soil. A tower half seen was judged by the soil in it as well. Towers a finger's breadth apart lost
  the walls between them, two in one place had each wall twice, and seven or eight points set by hand were too uneven for a circle.

## Tables before every café of a row, not before one · 25 December 2026

- Asked for: `"each": "shop"` in `things.company` of a pack asks every shop by itself. Without it each house front has one group at most, and a row of shophouses a hundred metres long is one house on many maps. In Ocean Park no share could make its shop streets lively.
- `wall` may be a list of distances to try, nearest first. The ground is known in squares of half a metre, so a table 0.3 m before a wall often stood "in the house": of 62 shops on one street that had the trade, 51 had no table for that reason alone.
- A thing `sunshade` is a parasol, as large and of the colour that `company.sunshade` says.

## A town says which tools built it · 25 December 2026

- `town.json` has `tools`, a mark of `tools/streets` as it was. `tools/play/check.py` fails when a town in `data/` was built by others than those beside it, and says so once of one from before this mark; `python3 -m tools.streets.stamp GAME/data/town` asks for one. A place had taken a newer engine and kept its town: its checks ran on a town that no
  fresh clone gets. **Whoever pins this builds the town again**, since every town from before lacks the mark.

## Whole cars are those one looks at, and light copies no longer look like foil · 25 December 2026

- **Changes every place with traffic without asking.** Light copies had a clear coat as sharp as a real one, roughness 0.05. Their normals are right to about one degree, but turn at every edge of their triangles, and each door mirrored the street as crumpled foil. The coat has 0.35 now: `coat_rough` of `Fleet` and `Distant`.
- `fleet.most` places for whole cars went to the nearest, also behind the eye: in six of seven views of a drive one of two stood where nobody saw it. They go to those that are largest in the picture now. Who has just gone out of sight keeps his place for a second, so a glance over the shoulder swaps nobody, and one that nobody sees is
  never made whole. `fleet.eyes` takes further cameras, such as those of the mirrors: `mirrors.eyes()`.
- At least `pause` (5) frames lie between one car made whole and the next.
- `fleet.waits` counts those that are still to come. For a picture `fleet.complete(camera)` and `life.complete(camera)` read all bodies and make whole who should be, or it shows light copies that a player sees for a moment only. The starter's `--capture` does that now.

## The dark at the foot of booths, benches and shelters · 25 December 2026

- `Foot.block(size)` is something square that stands flat on the ground, within 0.045 of traced rays. `Foot.feet_of(mesh)` measures what a thing stands on: one square for a booth, four feet for a bench or a shelter. Give each to `plant()`. The shader is as it was.

## Grounds of schools, temples and estates · 25 December 2026

- **Changes a town with a school, a kindergarten, a hospital, a temple, a town hall or a police station once it is built and dressed again.** Those stood on open meadow, with shops in their ground floors and people walking across. Each now has a wall or bars along its outline, a gate towards the street with its
  name, a paved court, walks to its doors, trees, hedges and benches, and a school a flag and racks. A town that is not built again stays as it was. `"grounds": {"kinds": {"school": null}}` in the finish of a place switches a kind off.
- [tools/grounds](tools/grounds/README.md) plans them out of the outline alone, so all of it is a stand-in. A place that has a photograph says what it knows of one of them under `named`: where the name stands and in which colours, the stones of the court, the edge.
- The edge is in the footing, for people and cars. Footways end at it, and lead through the gates to the doors. Whoever lives, sells, sits or parks before houses does so before none of a closed ground.
- Walks cross drives, service roads and parking lanes squarely and never lie along them. A drive's gate has a small one beside it for those on foot.
- `campus` and `estate` have no edge: walks, beds, benches and groups of trees. Estates are never taken from the map by themselves; name them in `rules.json`.
- `tools/streets/fetch.py` asks for the outlines of these places as well. Maps that it brought before today lack them: fetch again. Those from `overture.py` have them.
- `tests/grounds.py`: a plot with a bend, a hole and a street through it, with a pond on its corner and a temple in it. `tests/finish.py`, `tests/anka_finish.gd`: a school in a town.
## A small lawn need not drift · 25 December 2026

- A place may write `drifts.bin` beside `land.bin`, as large: how much of a row's `drift` a lawn has there, 0 to 255. Stretches of colour some metres wide are right on a meadow and read as stains on a lawn of twenty metres. Ground and blades follow it, and `finish.drifting()` gives it to a `lawn.gd` of the place's own. Without the file all is as before.

## Lanes with scooters by the wall and plants in tubs · 25 December 2026

- **Changes `tropical_city` without asking.** Before walls whose pavement is 0.85 to 2.5 m deep no row of scooters fits, so alleys stood empty. `things.lane` of a pack puts one lengthwise by the wall here and there, and plants in tubs. A place says `"lane": null` for none. Where the road touches the wall nothing stands, for traffic would drive through it.
- `Dress.poles(only)` sets poles and cables along chosen streets, for a place whose estate has none and whose villages do.

## `sh tools/try.sh update` · 25 December 2026

- A build that writes files Git holds left them changed, and the next `git pull` refused. `tools/try.sh update` puts back what only the build had changed, pulls, and makes the place again. It knows them by `build/left`, which each build writes: a file that anybody has touched since counts as his own. Then, or with anything laid out for a commit, it names the
  files and stops. It never throws anything of his away. The first build with this version has to be made before it can tell.
- Best is a build that writes nothing Git holds: `git status --short` empty after `sh tools/try.sh build`.
## Water that falls · 25 December 2026

- `tools/landscape/falls.py`, `water/fall.gd`: a waterfall out of a survey and a photograph, thin or broad, free or sliding on rock, onto ground or into water. It leaves its edge as fast as takes it to the foot that was measured.
- `audio/fall_sound.gd` with `assets/sounds/falling_water` (CC0): as loud as the power of the water, hidden by edges as the sea is. The share of a millionth comes from two papers named in the file.
- `onward`: a stretch with `falls.json` draws those that land in its ground, and `road.falls()` tells whoever listens. Nothing changes without that file.
- `tools/landscape/growth.py`: `falls` keeps plants out of the water, `beaches` keeps scrub, ferns and the floor of a wood off what the map calls a beach. Both are off unless a plan asks. `ways.under()` can fill any area of the map, with `also`.
- Known from McWay Falls in Big Sur. `tests/falls.py`, `tests/anka_falls.gd`, `tests/country.py`, `tests/road.py` and `tests/anka_onward.gd` hold it, on a thread onto a beach, a curtain into a lake, two coasts and two roads.
- What stays with the game: where the edge and the foot are, how broad it is, how much water, and which bank its ears open.
- A review found fourteen things that the first version got wrong. The speed at the edge was looked for as if faster always meant farther, and a ledge breaks that: all speeds are tried now, and of those that hit, the slowest is taken. Rock was a bent sheet to the
  tool and planes to the eye, so water could run inside it. A fall that cannot get to its foot is refused and no longer drawn somewhere else. The ring lay under the water of a lake. Another fall that came broke off the sound of the one that was heard.
  Two neighbours could both draw a fall on their line, or neither. Beaches that are relations were not seen, and a bush whose cell ends at one could stand on it. Broad curtains could vanish at the edge of the view. Each has its test.
- A second look at the repairs found ten more. A narrow band of speeds that hit could slip between two that were tried, so the search closes in on each near miss now; a band under 0.02 m/s could still be missed. Water that never landed was moved to the ground, and a foot could hang far above it: both are refused.
  Shallow water at the foot counted as dry. The surveyed strip could be cut by the edge of what had been fetched, and an old survey was kept when the plan had moved. A hole in a tagged area was filled by its own outline. A stretch that is hidden could still be heard, and a fall twice. On a gentle slope above the edge the clock began too early.
## Light copies that mirror like their bodies, and know their parts · 25 December 2026

- **Every car, bus and scooter: `mid.glb.bin` and `far.glb.bin` are new, with the same number of triangles** (a few far copies have up to 500 more). In a mirrored street a copy looked crumpled. Its directions were off by a degree only, but each triangle by its own. That jump from one triangle
  to the next is measured now, and `far.py` prints it. Three things brought it down, and none costs anything when a copy is drawn: a direction on paint and glass counts up to twelve times more than elsewhere, so tyres and plain plastic give up
  triangles for them; corners take the body's direction at 400,000 places instead of 80,000; and they are split where the body has a crease, not where two thinned triangles meet at an angle. `tools/vehicles/README.md` has the rest.
- **Wheels, hubs and doors have their names in light copies too**, and windows that are apart in the body stay apart (`tools/vehicles/parts.py`). `wreck.gd` had taken wheels for body and two windows for one. It also reads a car that builds on another now, such as a taxi,
  and how far the metal of the whole car reaches, for a bull bar is too thin for a copy. Lamps are kept on far copies, so that a wreck knows which are out. The first blow to a car takes some 20 ms to learn it, 48 for a bus.
- A blast that says where it went off (`from`, as `lands.gd` does) takes the panes that face that place. Seen from where it met the car, hardly any did.
- `tests/anka_wrecks.gd` lets a front wheel go back 0.21 m instead of 0.20: the whole body of the Defender says 0.192, and a light copy is a centimetre off.
- Where the body's own paint wavers, as at some tails, the copy wavers with it. `tests/assets.gd` allows the `mid` of a car less than half the error that it did.
## No ball of light on the horizon · 25 December 2026

- The shore of a lake 900 m off, seen level, made one pixel without a value, and glow made a white ball of it as large as a car's window. At the edge of a sliver the picture asks at a point beside it that has no place in the world. `finite.gdshaderinc` has the guard, `anka_finite(at)`, and `anka_bounded()` for sizes that come from neighbours. Shores, still water, the sea and
  seams use it now. Paving had one of its own. Whoever writes a shader for something long and flat takes it as well.
- `tests/anka_finite_views.gd` counts pixels without a value in pictures kept in floats, over water, shores, seams and every vehicle. It needs a renderer and says itself what it does not find. The suite, which has none, reads the words instead: `tests/shader_places.py`.

## Far copies keep their mirrors · 25 December 2026

- The far copies of the Defender and the VW Transporter had lost outside mirrors, that of the Theon S a grip, and six cars ended 25 to 35 mm short on one side. `far.py` now gives the outermost 8 cm the same weight on both sides as in front and behind. The nine and the Porsche are made anew.
- `tests/assets.gd` holds each copy to its body on the left and on the right, each side for itself: 11 mm for `mid`, 22 for `far`. That is a pixel at 10 m and half a pixel at 40 m, where they begin.

## A swell that bends, and bridges without a layer · 25 December 2026

- `tools/landscape/swell.py`, `water/sea.gd`: waves turn towards a coast, close up where it gets shallow and go round rocks. The tool solves how late a crest comes to each place over the surveyed bed (first arrival, linear waves of one period), and the sea draws its waves and its breakers after it.
  Until now they were plane waves, and along a coast that the swell met aslant the surf stood across the shore in stripes. A place without the data keeps plane waves.
- The sea of every place looks a little different: each crest breaks at once and thins out behind, the greatest of the three waves runs the way that `blow` was given (it ran 22 degrees beside it), and waves keep their beat. Their speed had been read from the depth
  at each point and multiplied by the clock, so that over a sloping bed they crowded together, the more the longer one played.
- `tools/streets/town.py`: in open country a bridge whose `layer` the map forgot stays a bridge, unless another road passes below it. It became one road with those before and after it, and the ground was filled up below it. Two bridges in Big Sur had stood on such a dam for days.
  Where only a path passes below a road's bridge, the path ends there and the road goes on. Until now such a bridge was left out, with or without a `layer`.
- Known from nine stretches of Big Sur. `tests/swell.py` holds the tool against Snell's law on a beach on either side of the sea, a shelf, a rock, a wall, deep water and nine roads cut in two or three, `tests/anka_swell.gd`, `tests/road.py` and `tests/anka_onward.gd` what the engine reads, `tests/country.py` the bridge. `tests/anka_sea_views.gd` needs a
  graphics chip and looks from above at which way the foam lies.
- A review found eight things. Each stretch had reckoned its swell by itself, so crests jumped at the line between two. Waves had run
  through dry land as through shallow water. At the edge of a survey that is shallow, a way a hair off an axis had changed everything: beside the swell the bed is now taken to go on as it is. The mean around a point lay a metre beside it, seconds were written too coarsely for crests far over a
  shelf, a broken file could end in a script error, and a road with another one below its bridge was left out, which had been there before. The test from above did not try the shader it was given.
- A second look held the repairs. Each stretch had taken over the waves of the one before it, which only moved the jumps: a stretch that already had an answer could not learn from the next one, numbers filled in behind a wall counted as waves, and on a road that turns they came from the wrong side.
  All stretches are one sea now. Each is solved again with what its neighbours have found until nowhere anything comes earlier, so it does not matter where a sea is cut, and `tests/swell.py` compares three pieces with one whole. Along the line between two the pictures reach equally far, since the sea is drawn beyond them as at their edge.
  Nine stretches of Big Sur take a quarter of a minute, and along all eight lines both sides are the same. It also found that a bridge over a road drawn in two parts was still lost, that a bridge of which the map has one point broke the tool, that half a column passed for a number, and that old waves stayed when the water was gone.
- Known and left: the swell comes in through one side of the survey, and at 45 degrees that becomes another side. Where a stretch's edge towards the swell is shallow the two give different times. It is one way for a whole place, so nothing jumps.
- Not there: waves that gather behind a shoal or are thrown back by a cliff, higher breakers on a headland than in a bay, and any change of the sound, which had its own reckoning of how open a shore is.
- Stays out: the way, length and height of a place's swell.
## Huts of palm leaf, and loungers of wood · 25 December 2026

- **Changes whoever has a `parasol` with `thatch`:** it is a hut now, 3 m across and 3.5 m high on a thick post, a steep cone in four tiers with ragged hems, after a photograph of a beach in Ocean Park. `high` is its tip and `drop` the height of the roof. some 650 triangles, where it had some 80.
- `lounger` takes `"slats": true`: bars of wood in place of cushions, 656 triangles.
## Folds that mirror as folds · 25 December 2026

- `pack.write` has `mirrors`, the finishes whose reflections somebody looks at. Thinning took the narrow triangles beside a fold first and reached across it with large ones, so shoulders and shelves mirrored in shards, whatever the shape was. Now every corner beside a fold stays.
- A recipe that does not name any gets what it got before. **VF 9 and VF 8 are made anew with it**, their shape is as it was. Rolled edges and paint in the dark get no more than before, so the VF 9 has 134,000 triangles instead of 139,000. The VF 8, whose tail
  is all folds, has 163,000 instead of 135,000.
- **The Limo Green and its taxi have calmer doors and tails.** The hull went through every traced line and mirrored what each was off by, and had a soft ridge down the middle of the car. Its `shape.py` says how stiff doors and ends are now.
- **The Kia Morning, the Hyundai Grand i10 and the Minio Green with its taxi likewise.** 100,000 triangles instead of 93,000, 112,000 instead of 97,000 and 87,000 instead of 92,000. The Minio is 15 mm shorter, nearer to its published length.
- **The VF 6 has a new tail.** Its outline from the side had been taken for the middle of the car though it shows the corner. It is up to 5 cm different, its worst miss in that photograph is 17 mm instead of 42, and it mirrors evenly. 148,000
  triangles instead of 170,000. Its recipe can be built again: `Creased` broke every class derived from it that had heights of its own.

## Bridges from bank to bank · 25 December 2026

- `tools/streets/crossings.py`: a bridge that the map ends over the slope below its bank is made longer along the road, up to 25 m, until the ground is a road again. Its height came from that slope, and the road dived 2 to 5 m at its end and climbed out again. It shows in `lines` and `move` of the corrections.
  Where a side road joins before the bank it stays as it is, and the tool says so. A deck meets the road before it and after it at their height, and nowhere does a road follow the ground down a slope between the two.
- Known from five of eleven bridges in Big Sur. Buck Creek was 69 m long on the map and is 80 m now, which is what the national inventory says, and two maps that both have it give it the same height within a centimetre. `tests/road.py` builds one that is too short at both ends, drawn either way, with and without a side road.
- `tools/streets/profile.py`: a ruler down a whole road that was built. It names what is missing and where it rises more than 15% over eight metres, and ends with 1. In an earlier build of one stretch of Big Sur it finds a bridge that had been left out and slopes of 21% and 24% at two bridges, on all nine as they are now nothing over 13.4%.
  It also asks whether the lanes lead from one line to the next. The first bridges made longer had cut the road beside them in two: where a drive joins, its new line had two points in one place, and the piece of no length between them counted as the end of the map. All looked right, and a car that drove itself stopped at the line.
- `tools/streets/town.py`: two points in one place are one, and never end a road.

## School grounds keep their trees where a place plants its own streets · 26 December 2026

- `Dress.green_grounds(sheet)` plants what stands on the grounds of schools and the like. The engine's `green()` calls it first, as before: nine dressings of the test towns come out the same to the byte. A place with a `green()` of its own had courts with empty edgings, and calls it now. Kinds of the pack that the place's plants do not have are passed over there, and with none left no tree is
  set: name some in `plants.street.kinds` or in the ground's `trees.kinds`.

## A suite that ends in time · 26 December 2026

- The suite has a sixth part, `copies`: the cases for light copies took seven minutes behind everything else in `things`, and GitHub ended the whole run after fifteen. `far.main` takes `fine`, a share of the points that a vehicle is asked at, and the made-up shapes there use a tenth. Vehicles are made as before.
- **All light copies are cast by one build of the tool**, so that no two cars are thinned by different rules.
- **A windscreen is told from a glass roof by the area of its triangles**, no longer by counting corners. The Volvo's new copy would have had none. The Vios's rear window, which had counted as a roof, breaks into crumbs now as a rear window does.

## Palms with air in them from a street away · 26 December 2026

- From some 30 m a leaf of the coconut and the royal palm was a picture on panes, which closed to a blade like a banana's. It is a rib with 20 pairs of single leaflets now (`comb`). The near form is unchanged. The simple coconut has 1,490 triangles instead of 578, the royal palm 1,074 instead of 466.
- A lagoon's `shelf` may break off: the bed keeps its edge, and the water shows two colours there.
## Arches in a row, and rock that is no wood · 26 December 2026

- `tools/streets/bridge.py`: `arch` may be a list, and one of them with `half` a half arch, which springs from its lower end and is closed at the other. `deck.arched` curves the beams between their columns, `piers` are pairs of walls with a panel, ties and a plinth, `struts` and `strut` say where ribs are tied and how. The fifteen bridges of Big Sur that were there before come out as they were, byte for byte.
- `tools/landscape/crags.py`: the USGS sheet of how high plants stand counts from a smoothed ground, which cuts off the tip of a crag, and a bare rock of 25 m bore trees of 14. Rock is what the surface of the same laser shows bare and what juts out of the ground around it as far as the tree is said to be high. Some surveys give that surface at the tops of trees, an older one at half their height, so the tool measures that first, for each survey by itself. `tools/measuring/ground.py` therefore keeps in `source` which survey each point is from. `onward.py` plans the sheet of that surface as `tops.json`, if the same survey has one. Run it before `growth.py`.
- `tools/streets/town.py`: in open country a road goes on over its bridge where a drive or a track passes below, as it did over a path. Until now the bridge was left out, and Highway 1 had a gap of 178 m at Big Creek. `profile.py` said so at once. What forks right below the deck is seen as well, and one-way drives that would lead only to the cut go with it.
- Known from Big Creek Bridge of 1938 in Big Sur: two whole arches between two halves. The drawing its engineer published in 1939 and the laser survey of 2016 lie within 0.3 m of one another, the ribs fit the points within 0.08 m. `tests/country.py` builds such a row over two invented gorges, a needle of rock on two coasts, and a track and a drive below a bridge.
- A review found eight things. A first `crags.py` asked only whether the surface lies on the ground, and took a tree on a steep slope for rock; beside that, one older survey runs metres too low over whole wooded slopes, which nobody would have seen in the stretch it was made for. The surface could come from another year than the plants.
  Drives that fork right below a bridge climbed over it, which had been there before, and one-way drives led to where a way was cut and nowhere on. A single pair of columns hung below its beams, two supports in one place broke them, a column between two halves missed both, and a whole arch with its highest place near an end passed for half of one. Each has its test.
- A second review found five more. A fork whose arm crosses below the deck twice climbed over it. One-way streets, cycle lanes and private drives counted as ways out for cars, so what was cut could still trap them. A sheet that was no longer planned stayed there and was used, and holes of one year were filled with the surface of another. Half an arch was guessed from its shape, and is now said in the plan.
- `tools/polyhaven.py`: the packed picture of `gravel_road` is published without any roughness, and every track in Big Sur shone like glass. The tool looks for that now and puts in the roughness that is published beside it. Both are pinned. Fetch the surface again with `get` to have it.
- Stays out: the measures of a bridge, and where a survey has its sheets.

## A road below a roof of stone, and a girder one looks under · 26 December 2026

- `tools/streets/gallery.py`: rock sheds and avalanche galleries, which stand wherever a road runs below a face that keeps falling, from California to the Alps, Norway and Japan. Open between pillars on one side, closed on the other, a roof with earth on it, and a
  wall across each end that climbs in steps, with a gate. Its end walls can be laid stone by stone in several finishes, with a fan of stones over the gate, for walls whose stones are too large and too different for a picture that repeats.
  It writes what `bridge.py` writes, so a game draws it and stops at its railings without a new line. The streets below it stay as the map and the ground give them.
- `tools/landscape/growth.py`: `galleries` keeps plants off such roofs, which a laser takes for a wood of 12 metres.
- `tools/streets/bridge.py`: `deck.box`, one hollow girder that is deepest over its piers, as most long bridges since 1970 have, `rail.bars` with `pipe`, a railing one looks through, and `finishes` for a bridge that is newer or darker than the others.
- `tools/measuring/ground.py`: `moved` takes earth away that is gone since the survey: a road built anew above a landslide, with the slope cut above it. It is said once in the style of a road, and `onward.py` hands it to the stretches it touches. Highway 1 at Paul's Slide has such a new line since 2024, and on the
  ground of 2018 it climbed 35 m in 100. `profile.py` found it.
- `tools/streets/town.py`: a road that begins with two points in one place lost its joint, and with it the way on. Highway 1 ended for cars at Prewitt Creek, a centimetre from its bridge. The rule for such points knew every pair but the first.
  All streets agree now on which of two such points stays, the one that others join.
- `scanned.gd`: `surface(..., larger)` draws a scan at so many times its true size, for a stand-in. Two tints brighter than white were one and the same surface, because the name of a colour ends at white.
- Known from the shed at Rain Rocks and Pitkins Curve Bridge on Highway 1 in Big Sur: roof, every step of both end walls, and the line, height and parapets of the bridge are off two laser surveys to about 0.1 m. What the roof hides comes from drawings' numbers and photographs.
- `tests/country.py` builds two galleries that share nothing but their maker, open to the left and to the right, uphill and downhill, and a girder. It stands in them, beside, below and above, looks all around, and asks of the first thing on every line of sight whether it shows its
  face. That found stones laid inside out in the first minute. It also asks for daylight on the open side alone, a whole roof, a free road, and stones that cover their wall once.
- `onward.py`: `hills` plans a sheet of far hills for every stretch where the last one ends, and `onward/road.gd` finds it in the stretch's folder. The next sheet is read on another thread while one drives, drawn where nobody sees it, and shown once it is whole. The one sheet around Bixby Creek ended
  24 km further south: from McWay Falls on the hills had an edge, and at Paul's Slide, where the road goes from one stretch to the next right at a corner, one looked through a hole in the mountain at the sea. `far.py` said in its first line how far it reaches, and nobody had asked.
- `onward.py`: a stretch that a road enters on one side and leaves round a corner now draws the outer side of that bend as well. `beside` counts across the way out, so nobody drew it, and in six of fifteen stretches in Big Sur the fine ground ended 32 to 96 m from the road, with coarse hills or
  nothing beyond. The maps knew some 600 m more all the time, so no map, model or photograph changes.
- `profile.py` looks for the nearest lane within 12 m of the map's line, and not for any within 8: photographs move a road further than that, and it said that no way led through Lucia.
- A review found thirteen things, eleven of them by running it. Whoever turned back while hills were on their way got the wrong ones. The first cure for doubled points moved the fault to the second point. Ground on the outer side of a bend was taken before later stretches had theirs, which stopped a road that comes
  back along itself. A cut was planned by the ends of its line, so one right across a stretch was forgotten. The last stretch could reach beyond all hills, one bad sheet left a road without any, a girder could not stand on columns and hung a centimetre below its slab, a road that turns back above itself was
  dug by whichever arm came first, `profile.py` took another road beside it for the road, a roof in a tight bend left holes for bushes, and two tests could not fail. Each has its test, and the old code fails them.
- A second review found six more, most of them in the first repairs. A point just at the edge of a new bed belonged to it or to its slope as rounding had it. A ban on turning and a traffic light were lost with the point of a pair that went, and of
  three points in one place the wrong one could stay. A lane six metres beside the road still passed for it: `profile.py` now follows the nearest lane, its other side and what touches them. A girder was drawn every 1.5 m and missed its own deepest place, so that columns
  ended 4 to 6 cm below it. A sheet of hills with an odd frame broke the script instead of giving way. Each has its test, and the old code fails them. Nobody has read these last repairs a third time.
- Stays out: the measures of a shed, the colours of its stone.
