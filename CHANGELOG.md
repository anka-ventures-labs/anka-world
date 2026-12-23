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
