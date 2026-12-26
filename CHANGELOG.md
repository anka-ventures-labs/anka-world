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

## Photographed people, checkpoint · 23 December 2026

`tools/people` holds the scripts that turn a full-body scan into a skinned
character with separate skin, eyes, hair and garments. Replaces neither the
people module nor any shipped character yet. No scans, textures or models are
included. Checked by eye in Godot 4.8 on one complete person. There are no
automated tests, and swapping clothes or hair is not supported. See its README
for sources, licences and known faults.

## People: one rest pose and parts that can be swapped · 23 December 2026

Checkpoint. Two scanned people now share a rest pose, a 75-bone skeleton and a
part format. Garments are rebuilt as clean surfaces in that pose and fitted to
either body. Rocketbox and CMU clips are retargeted to it. `run.sh` replaces
`all.sh`, and the scripts run from the repository instead of a copy. Checked
only at rest and in pictures. No game code uses it yet.

## People: hair, a wardrobe, actions and a runtime API · 23 December 2026

**Unfinished checkpoint, handed over.** `people/people.gd` makes a person from a
description: body, hair, colours, garments and accessories. `people/actor.gd`
plays captured clips and then solves contacts: soles, seat, wheel, pedals, cup
and lips, plus gaze and blinks. `tools/people` gained swappable hair, a sewn
tank top and T-shirt, glasses, a cap, a watch, a bag, a picture stage and a
contact report. `run.sh` now runs `rest` before the steps that read its result.
`tests/anka_actor.gd` and `tests/people_tools.py` use made bodies only. The tank
top and T-shirt end ragged above the waistband, the cap does not fit, and cost
is not measured. No game uses any of it. `tools/people/HANDOFF.md` lists the
rest.

## People: shirts tuck into trousers · 23 December 2026

The tank top and T-shirt ended in a torn edge with a see-through gap above the
jeans, because the jeans hid the shirt under made-up cloth that was not drawn.
Trousers now keep that cloth in a surface of its own, `band`, and say what they
hide with and without it. Both shirts reach further down. Libraries packed
before this must be packed again. `tests/anka_actor.gd` has the case and fails on
the old code. In Atum World: all of it, since any made-up part of a garment has
the same trouble. The people themselves stay private.

## People: a blazer, a white shirt and chinos, and clothes without holes · 23 December 2026

A person can now lend only clothes: `donor.py` runs the short chain and
`library.py fit` moves the garments to every body. That gave a blazer for the
slot `over`, a polo shirt made white, and chinos. `cloth.py` no
longer trusts colour from places where layers touched in the scan, and fills
them from elsewhere on the same garment, which removes the dark holes in the
blouse and the sweater. Dyes are laid over cloth with its captured light divided
out. Outer garments are moved outside what is worn under them, open edges are
turned in, straps make room, and `wear.py` has a new cap, watch and bag.
In Atum World: all of it, tested on made bodies in `tests/anka_garments.gd` and
`tests/people_tools.py`. The garments themselves come from scans of people and
stay private. The chinos have no waistband, because a shirt hid it.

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

Review corrections. Two independent reviews found 27 faults, which the entry above already takes into account. The last ones: the builder now knows its own towns by a
mark in `town.json`, a car stays out of corners where its body would cut through a house, self-driving reaches the end of every lane and cannot ask for rescue for ever,
traffic sees the player's car at any height above the sea, nobody who waits in view vanishes, a walk never starts in a closed yard of any size, houses with a missing corner
are left out and named, and several lanes with the same arrow all turn. Each has a test that failed before.
The author's long runs after that showed two more, which nobody else has checked: a car on a short side branch whose tail still filled the lane behind it was not counted,
which closed a ring round a block in Amsterdam, and two turns from one lane that part and cross again inside a wide junction did not know of each other.

## People: 174 motions, and faces that keep their light · 23 December 2026

Clips for talking, listening, waiting, greeting, dancing, telephoning, housework,
eating, crouching, lying down, stairs, turns, starts and stops, for both sets,
from Rocketbox (MIT) and CMU. `actor.gd` turns and moves with a clip by root
motion, sits down on a chair and gets up, steps its feet from one stance to the
next, lays sunken hands on the thighs, keeps somebody busy without repeats
(`mingle`), and moves a face by degrees (`feel`, `speaking`). Blinking and every
expression used to darken the face; that is fixed in `people.gd`. Grips no longer
sink thumb and palm into wheel and cup. `seeclips.py` and `stage.gd --headless`
draw motion in seconds without a GPU. Clip libraries must be made and packed
again. Everything here is shared; no game uses it yet.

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

## People: cloth from several captures, and a shirt that tucks in · 23 December 2026

- `tools/people/again.py` and `lend.py`: a garment takes what its capture did not see from other captures of the same person in the same clothes. The blouse is now 64 % real cloth in its own
  place, from five captures. Before, 60 % was called seen, but a part of that was colour smeared past the edge of what was seen. Its stripes are carried on over the rest and meet the real ones.
- `cloth.py`: a colour counts only when it lies straight under the garment; gaps are filled with few large pieces chosen by a graph cut and lit like their surroundings; slits are sewn up; the
  front of a coat is cut along a line.
- `tailor.py`: a made waistband, fly, button, loops and pockets for trousers whose top nobody saw. `fit.py`: `tuck` and `belted`. So the white shirt is there tucked in as well (`shirt_in`), and the
  chinos can be worn without a top over them.
- `people.gd`: a collar beside the lapel of an open coat is no longer drawn in unevenly.
- All of it went into Atum World, with tests on made-up tubes and sheets. The captures and what is made from them stay in the private data. Next use: any striped or patterned garment with a
  second capture, and any trousers under a long shirt.
- Not solved: the blouse has no relief where its stripes were carried on, and the filling step costs 5 GB at 4096.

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

## People: what is open, where it came from, and tests that run everywhere · 23 December 2026

`tools/people/HANDOFF.md` is rewritten to what is true now. The older route (`export.py`, `motion.py`, `stage/shot.*`) is gone. `SOURCES.md`, `PLAYBOOK.md` and
`LESSONS.md` know about the people, the scans and the body model. The checks on GitHub install libigl, so `people_tools.py` runs there too. Notes for single
games and the measurements of the persons moved to the private data folder. An independent review by a fresh session asked for these; its findings in the
running code are fixed separately.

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

## People: they stand as they stood, and can be interrupted · 23 December 2026

- Everybody stood with the head pushed forward and the back rounded, because the clips kept the posture of the avatar they were made for. Clips now stand as each person stands in their
  own capture. **Clip libraries must be made again.**
- From the independent review: getting up no longer jumps when it is broken off, hands let go of a wheel that is left, hands no longer cancel one another in silence, long hair hangs at a
  steady pace and in a car at any frame rate, feet find their own step, people with the same body no longer blink together, things keep their size in the hand, a freed chair stops nobody,
  a missing set of clips gives nobody instead of a broken person, and a paused game holds the pose. The actor and hair tests cover these; nobody else has yet broken each one again to see them fail.
- `people.prepare(look)` loads without stopping the game, and `pack.gd` writes compressed pictures. Drawn beside the plain ones a face differs by 0.3 of 255 on average.
- Not measured: the cost of many people on a real machine. This change was finished by another hand than began it: the builder's session ended before its own last comparison and report.
- All of it is in Atum World, since any person in any place needs it. The people stay private.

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

## People: new ones out of several real ones · 24 December 2026

- `tools/people/mix.py` makes a person nobody captured: the build from the US Army's body survey, the face region by region and the skin in layers from several scans. `new.sh NAME` goes
  from the recipe to the packed library and fits all clothes, hair and pieces on the way. `theo` and `zuri` are the first two, made from four scans.
- People are even now. Clothes no longer keep how crooked their first wearer stood (one had a shoulder 19 mm up, and hems hung up to 38 mm lower on one side), mixed faces are alike on both
  sides, standing clips hold the shoulders level, and the men's clips no longer carry one man's stoop. **Clips must be made again too.**
- Trousers part where the legs do. They hung 6 to 15 cm low on both captured people. **Garments must be made again.**
- Glasses find the bridge of any nose. `ATUM_ONLY` limits the clothes steps to one body.
- `people_tools.py` tests the straightening, the trousers, the tape measure and the reading of the survey, each seen failing on a fault put in by hand.
- All of it is in Atum World, since any place needs more than two people. Recipes are here, the people themselves stay private.
- Not done: more faces to mix from, more hairstyles, a walk of their own, and nobody has yet judged them in a game or on a real GPU.

## People: clean clothes, a young man by default, and changing on the spot · 24 December 2026

- `people.change(who, {...})` gives somebody in the scene other clothes, hair, colours or things to wear in one frame. What they do, hold, look at and feel goes on. It is made in a thread. `dressed` tells a place to bind its light again.
- `like` in a description starts from a look the library brings along. `man` is `theo`, tall, lean and in his twenties, in place of the man of fifty. `woman`, `older_man` and `older_woman` are there too.
- A clean wardrobe that comes from no scan: T-shirt, shirt (also tucked in), bomber jacket, jeans, chinos and plain trainers, on all four bodies and in any colour. Cut by GarmentCode to each body's measures, sewn and hung by `tools/people/drape.py`,
  given photographed cloth (CC0) by `fabric.py`, and sized against published garments. Seams, buttons and pockets are drawn from memory. A new garment is an entry in `wardrobe.json` and a few lines for its details.
- `tests/people_clothes.py` sews a skirt round an invented post, `anka_actor.gd` changes clothes in the middle of a walk. Each check was seen failing on a fault put in by hand.
- All of it is in Atum World. The packed people stay private.
- `tools/people/picture.py` makes a whole person out of generated pictures: body, face, eyes, ears, skin and hair. `lead` is the first. `targets.py` holds a body against a sheet of design targets. `groom.py` traces the hairline in pictures and grows locks from roots on the skull, straight to tightly curled.
- `picture.sh NAME` runs all of it, without points set by hand. `hairmask.py` finds hair of any colour in a picture. `picture.py NAME fit` measures itself against the sheet and corrects once. `beside.py` compares colours of a drawn head with its pictures. Long hair hangs from root to cut and frames the face as pictured, and `person.gdshaderinc` no longer turns the inner side of hair grey. `grant`, `bea` and `nell` came out of it. `outfit.py` measures clothes in a picture and a sewn garment in the same pose, `cobbler.py` makes shoes out of three views, and patterns take a neckline, a shirt tail, an open collar and turned-up ends in centimetres. `draft.py` files a whole pack of pictures and writes the first settings of everybody in it. Hair can be combed from a parting, tucked behind ears or tied (`combed.py`), loose hair is laid lock by lock (`tress.py`), and glasses come off a picture (`unworn.py`). `build.py` measures shoulders, neck and limbs in the pictures and on the body alike.
- Not done: the last shirts and jackets are to be sewn again, nobody has judged any of it in a game or on a real GPU, cloth does not move by itself, the new man wears the older man's haircut, and the scanned clothes are still as they were.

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

## A place shown in a browser is drawn once · 25 December 2026

- `tools/play/stream`: a place was drawn a second time for every other picture, because Godot draws by itself while a picture is being read back. Driving in Malibu went from 17 to between 22 and 25 pictures a second, standing
  from 23 to 28. Bixby had its 30 already and keeps them.
- Shaders were only told of time by those second draws. In a light place water and wind stood still, in a heavy one they were slow. They now keep the place's own time, to a tenth of a second in fourteen.

## Ears, brows and loose strands of people from pictures · 25 December 2026

- `tools/people/ear.py`: an ear travels round the head to where the profile has it, and the skin follows. Moved in a straight line inside a narrow rim it folded the cheek.
- `picture.fringe` "none": the skin step no longer cuts the brows of people without a fringe. Lashes do not run into skin that nobody saw.
- Hair tied back: loose strands narrower than 22 mm are no hairline, locks begin as a few hairs and lie flat, and the strands that frame the face are finer and start at the hairline.
- `figure.py`: the body model draws everybody towards the average, and five women in a row came out flat. The outline of the pictures is read at every height and the body moved to it. The breadth of hips to waist went from 1.50 to 1.68
  to 1.60 to 1.84; in the pictures it is 1.61 to 1.86.
- `snug` beside `tee`: the same shirt close to the skin with a lower neck. The loose one hangs from the bust and hides a waist.
- `knee` in the wardrobe: legs that are narrow at the knee, for skinny, straight and flared trousers. `flared_jeans`, `skinny_jeans` and `navy_jeans` are cut with it.

## A person in one command · 25 December 2026

- `tools/people/make.py NAME PACK`: from a pack of pictures to a dressed person in the library, with a report that sets them beside their pictures. Sixteen steps that check one another, stop at the first fault and go on from there.
- `style.py` reads the kind of hair and its numbers off the pictures, `dress.py` the colours and cut of the clothes, `report.py` says for each measure `fine` or `LOOK`. None of it changes a value that was set by hand.
- `figure.py` on the first two men as well, once their posture came from the side view: a back that leans is not bent straight.
- A skill for agents, `.claude/skills/person-from-pictures`.
- Tried cold on three people nobody had worked on. What was missing went into the makers: `curly` hair and a `braid` over the shoulder, blunt bobs, no lock across the throat and no root beside an eye; `unworn.py` lays free the skin under a fringe
  out of the sheet with the hair moved aside; throat and body take their tone from the one picture that shows them beside the face, not from the shadow of the chin; brows keep their inner ends.
- Scanned people are out, by the owner's decision: the library, its clothes, hair and looks hold only people made from pictures, who begin from the likeliest woman or man of the body model (`neutral.py`) and no longer from a scan. Their looks are made, their
  movement is real: 174 clips recorded from people, 138 by Microsoft Rocketbox and 36 in the CMU archive, all made anew on the plain body, so that no clip leans the way a scanned person stood. `gaze` in `clips.json` lifts
  the head of somebody who was recorded staring at their feet, as on the stairs.
- `fit` holds the head to the jaw as seen from the front, so nothing sags under a chin; lets the jaw reach as far to each side as it is seen to (heads were 3 to 7 mm narrow there); forgets the corrections of an earlier body; and keeps a woman a woman: lengths and shoulders are held to the sheet, girths only loosely, and the outline in the pictures has the last word. It stops if the body is still far from its picture. `report` says when a chin hangs or a trunk has a second ridge.
- Features: `features.py` measures a finished face beside its picture. Lids rest where that person's do (`measures.lids`), and the shadow at the corners of a mouth is no longer there twice.
- Foreheads and temples: strands of a fringe, and what glasses left on the lids, are cleared from the skin; its light, pores and freckles stay. Legs that do not go over a calf are let out and cut again (`make.py`).
- `figure.py` also brings shoulders and upper arms to the outline of the pictures (women had a man's shoulder muscle, a centimetre on each side), and no longer takes a hand that hangs against a hip for hip.
- Posture: the body is fitted with the face in it, eyes, nose and chin from the front and nose and chin from the side, and with the person's own face once there is one. Necks were short and leaned forward.
- Faces: the front of a chin is pinned to the chin of the profile. On one face the mesh had slid two centimetres under it, which no still shows and every word would have.
- Faces: who is taken from the front looks ahead (`level`). One was solved eleven degrees down and got a chin five millimetres short.
- Bearing: a head has a tilt of its own too, off the picture of the face (`bearing.Head`). Somebody who holds their head low looked as if they had a shorter nose.
- Actor: a bearing is worked out along every bone of the skeleton. A bone between hips and spine was passed over, and everybody stooped by some four degrees with one shoulder a centimetre and a half up.
- Proof: `proof.py` is the last step of a build. It holds every finished person to a rule for each fault that was ever found, and a rule that could not be measured counts as broken.
- Skin: the shadow under the jaw and the loose hair of the pictures no longer stay on neck and cheek as brown stains (`one_light`).
- Dark hair keeps its brown: the engine's gleam made it grey, and eight of 255 passed for right.
- Long wavy hair has a point every few millimetres. With forty to a lock it kinked by thirty degrees at each and looked like stacked ribbons.
- Cloth that is pulled out of its shape while it is hung stops the build. A pair of trousers came out open at the back, with the number that said so in the log.
- The close shirt goes up to the nape: the undersuit showed behind its collar. `proof.py` counts what shows.
- The colour of hair keeps the best of its tries.
- The locks of a plait are of one brightness (`even`): one that took its colour from a gleam ran through it as an orange stripe.
- Tied hair may have a fringe that parts in the middle (`curtain`: how many locks), and no lock is combed back over a bare cheek or neck any more.
- Bearing: `bearing.py` reads how somebody holds trunk, neck and shoulders off the picture of their whole body, `library.py` packs it as `measures.bearing`, and `actor.gd` holds them so under every clip in which they are upright. Bodies without it stand as before.
- Hair that is tied back and darker at the roots: the `tone` step also brings its dark and light parts as far apart as in the pictures (`contrast`). Not for loose hair, where dark and light are strands and shadow and look like paint when made stronger.
- Hairlines: roots painted on the skin get denser over a centimetre and no longer end in a rim, and tied and short hair begins as softly as long hair did.
- Eyes, for everybody: `person.gdshaderinc` shades what lies under the upper lid and in the corners, `library.py` closes the corners with tissue, and irises have the size they have in the picture. Same cost, no new texture.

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

## Bridges from bank to bank · 25 December 2026

- `tools/streets/crossings.py`: a bridge that the map ends over the slope below its bank is made longer along the road, up to 25 m, until the ground is a road again. Its height came from that slope, and the road dived 2 to 5 m at its end and climbed out again. It shows in `lines` and `move` of the corrections.
  Where a side road joins before the bank it stays as it is, and the tool says so. A deck meets the road before it and after it at their height, and nowhere does a road follow the ground down a slope between the two.
- Known from five of eleven bridges in Big Sur. Buck Creek was 69 m long on the map and is 80 m now, which is what the national inventory says, and two maps that both have it give it the same height within a centimetre. `tests/road.py` builds one that is too short at both ends, drawn either way, with and without a side road.
- `tools/streets/profile.py`: a ruler down a whole road that was built. It names what is missing and where it rises more than 15% over eight metres, and ends with 1. In an earlier build of one stretch of Big Sur it finds a bridge that had been left out and slopes of 21% and 24% at two bridges, on all nine as they are now nothing over 13.4%.
  It also asks whether the lanes lead from one line to the next. The first bridges made longer had cut the road beside them in two: where a drive joins, its new line had two points in one place, and the piece of no length between them counted as the end of the map. All looked right, and a car that drove itself stopped at the line.
- `tools/streets/town.py`: two points in one place are one, and never end a road.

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

## Shops, inns and villas up a hill · 26 December 2026

- `tools/houses/scattered.py` works without a street map: `outlines`, `ground` as a grid of heights, and the `streets` that houses look at. A game that has its hills and its road already needs nothing else to get the true houses beside them.
- `wings`: an outline whose walls run two ways is cut where it bends, and each piece measured in its own frame (`massing.wings`). A motel with two wings had been 29 boxes in steps with a roof each, and is now two houses with one long roof each.
- `roofs` in a plan says how steep a roof can be where this is, and how low its eaves. `most` and the nearest nine tenths of the points decide about tall houses with shafts and machines on the roof, instead of all of them.
- `tools/fronts`: `"fewer": true` fills a wall that is too short for its whole pattern with the beginning of that. Such walls stood blind, and nobody knew why some shops had no window.
- Nothing changes for a place that says none of these words, but for one: houses that were refused for a few far points are now measured.
- Known from 183 outlines on the hill side of Pacific Coast Highway in Malibu, 202 houses once those that bend are cut: a survey knows the roof of 191, half of them within 0.54 m.
- A review held this back. A wing took the name of another house and pushed it out, half of an outline that touches itself was lost without a word, and a guessed roof could be steeper than `roofs` allows. The first two stop now and say which house it is. A second look found the same roof too steep over a round house, and lines of two points that nobody named. Each has its test.
- `tests/lone_houses.py`: the wooded hill once more without a map, a tower with a shaft and one of boughs, an inn that bends, turned and drawn backwards, four outlines that do not, a steep gable in a country without, and walls of five lengths.
- Stays out: the outlines, the rules of which house looks like what, and what had to go from the older game to make room.
