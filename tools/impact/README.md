# Atum impact review

The four earlier review reels use the Model Y in `assets/cars/model_y`. Each shot runs for four seconds followed by a half-speed replay, except for the six-second building shot and its eight-second replay. The yard, paint, cameras, lighting, speeds and blast settings are test inputs. The yard has no traffic AI routes or save data. The sound mix is original synthesized Foley, shared across the comparison and added offline. The game's optional spatial sounds have a separate test.

## Mercado · a playable block

Open `tools/impact/mercado.tscn` and run the current scene in Godot 4.7.2. From the repository root, `godot --rendering-method gl_compatibility --script tools/impact/block.gd` launches it directly. Jolt runs at 60 physics ticks per second. The lab is separate from the starter and existing town saves.

| Input | Result |
| --- | --- |
| W / S, A / D, Space | Accelerate or reverse, steer, brake |
| Shift + D | Restart at 90 km/h and coast straight. W or Space takes control. |
| C | Cycle chase, street and raised corner views |
| R, Esc | Restart from rest, exit |
| F5 / F9 while playing | Save / reload the block in `user://mercado-1.save` |

A hard stop can disable the motor. R always gives a fresh car. Let the scene settle before saving. A return visit restores car poses, crush and missing panel names, fixture pieces, stock, broken panes, structural groups, the sign and the spent drum. Individual glass fragments, small chips, airborne panels, fires, exact ragdoll poses and pending contacts expire. A mid-crash load can settle differently.

### What to try

* Hold W from rest. Try braking as you pass the blue car, then drive the same line without braking. The other car brakes on a nearby disturbance. The two pedestrians can flinch, move, fall and get up. A simple box tests direct car contact.
* The demo starts 54 m from the glass. Both mirrors can detach while the main hulls clear. A lamp stands on a painted refuge. Contact transfers momentum before it shears. Shelves and loose stock can move. Glass is independent of its supports.
* The drum measures contact impulse. Reaching the store alone does not set it off. Its burst can sever pier courses, dislodge floor and facade sections, blow out more windows, throw street furniture and ignite local debris. Loss of overhead support releases the sign. Vent flames, glints and smoke are effects, with one physical blast.

### Reproduce and verify

```sh
godot --headless --fixed-fps 60 --script tools/impact/block.gd -- test
godot --headless --fixed-fps 60 --script tools/impact/block.gd -- test soak
tools/impact/block_capture.sh ../mercado-review
```

The additional test arguments `slow`, `brake`, `driver` and `contact` cover a 27 km/h start 17 m away, stopping early from 90 km/h, a W key press from rest and contact with a pedestrian. The soak test runs 18,420 ticks, saves to a separate test slot, builds a fresh scene and checks the main damage again. The suite in `tests/run.sh things` also exercises isolated panels, rotated fixtures, a translated blast, the shop at an angle and a localized burst.

The capture script uses an OpenGL display with the software and fonts listed below. It writes two simultaneous views, event times and speeds for each run. The separate editor adds the readouts and synthesized sound. The chase recording uses 30 captured frames per second. Street plays every frame at half speed. The half-speed comparison keeps both clocks, uses different launch distances and plays the fast run's audio. The live demo uses its own spatial impact sounds. No damage is triggered by the playback clock.

### Cost, scope and sources

Three alternating 13 s fast runs on the Linux cloud CPU with rendering disabled measured 3.90–5.13 ms median, 6.97–11.12 ms p95 and 23.07–103.55 ms worst interval between physics callbacks. The slow and early-braking controls measured 4.52 and 3.78 ms p95. Startup and save reload are outside those samples. Scheduling and fracture work vary. Fixed-step video does not measure live frame rate. Target hardware, two graphics tiers and a matched real camera are unverified.

The block, shop, brands, paint and palms are fictional stand-ins. The shop uses the Ruins floor spacing and Pane glass, and the street uses the [coast textures](../../assets/walls/coast/CREDITS.md). The [Model Y](../../assets/cars/model_y/CREDITS.md), [people and clips](../../assets/walkers/rocketbox/CREDITS.md) and [roadside fixtures](../../addons/anka_world/roadside/README.md) have their own source notes. Force and fire parameters are game estimates. The effects have no thermal spread model. Neighbouring buildings, the shop's sides and rear, cold cabinets and distant scenery stay fixed. Traffic and pedestrian logic are local to this test. The project has no citywide destruction budget or streaming integration.

## Reproduce the earlier reels

Run from the candidate project root. Tested on Linux using Godot 4.7.2, Jolt, a working OpenGL display, Python 3 with Pillow, NumPy and SciPy, FFmpeg with libx264 and AAC, Liberation Sans and DejaVu Sans Mono. Set `GODOT` to an absolute executable path if necessary. Use a fresh output directory outside the repository.

```sh
git worktree add --detach ../atum-reference 4bda8bc1b4711e41cf3391aa4fb66e79d2fc74ad
tools/impact/capture.sh ../atum-reference ../atum-capture
```

The MP4s are in `../atum-capture/videos`. For an existing reference checkout only the second command is needed. The render needs a display even when using software OpenGL. On the Linux cloud machine individual 120-frame captures took roughly a minute each in software, with some jobs overlapping. This is offline capture time. Target-device frame times, both quality levels and a full town drive remain unverified.

## What the camera sees

- **Collisions** at 0, 8 and 16 seconds show a centred rear hit, offset rear hit and side hit. `trace.gd` runs Driver and Traffic against the two projects with identical initial conditions on level ground at 60 Hz. The target is stationary loose traffic. `film.gd` replays the recorded poses and contacts with the current renderer and wreck grid. The revised view also shows the chassis reaction and impact effects. There is no steering correction during these runs.
- **Destruction** shows a parked car blast, a masonry strike and a sideways curb trip. `stunts.gd` uses a separate Jolt chassis and four suspension rays. The first shot deliberately uses a strong impulse and explicitly releases the front right door with an extra kick. The engine simulates the resulting motion. The curb shot starts with lateral speed. These are staged stress tests, with estimated body, tyre and masonry properties. This earlier shot uses an explicit release. The road test below exercises the later automatic transition.

## Fast checks

Run `godot --headless --fixed-fps 60 --script tests/anka_impact_response.gd` for contact behaviour. To check the physical outcomes without capturing frames run

```sh
for shot in blast wall roll; do
    godot --headless --fixed-fps 30 --script tools/impact/stunts.gd -- "$shot" new /tmp test
done
```

Each shot should print `ANKA STUNT OK`. The group's other checks in `tests/run.sh` cover upright landings, small fragments, a released panel, breakable supports, sound and the visual effects.

## Structures and vehicles

The following two reels exercise the changes since the first comparison. Their cameras, test structures, imposed impulses and initial conditions are authored. Crack paths, body motion, loss of support and the resulting damage come from the engine. All physics steps are at 60 Hz with 30 fps capture. Offline playback hides stalls.

| Reel | Time | What happens |
| --- | --- | --- |
| Buildings and objects | 0:00 | An intentionally severe interior blast hits a two-storey masonry test structure. Six panes and a common graph of wall, floor and roof parts respond. The large structure is one Breakable for this experiment. Generated towns use their own Ruins bays and floor rules. |
| | 0:14 | The first impact cracks the shop window at 25 J. The second at 500 J releases its shards. |
| | 0:22 | A steel impactor hits a loose wooden crate. Jolt contact alone drives fracture. |
| | 0:30 | A car hits five crates. Some fly clear and others break. |
| Vehicle physics | 0:00 | The Jolt car meets a fixed barrier at about 56 km/h. Watch the final deformation after the suspension rebounds. |
| | 0:08 | A road controller hits stationary traffic at 84 km/h. Both cars transfer to rigid bodies. |
| | 0:16 | An off-centre blast loads the door mounts on a street car. The same load triggers automatic release and the car rolls. |

`road.gd` uses a short invented lane and a static road in the yard. `tests/anka_street_flight.gd` also runs on generated town meshes with different street heights and handedness. The scenery and values in the yard are stand-ins. These runs do not establish real-world impact or structural safety ratings.

For the new footage alone, run the two loops for `district` and `road` in `capture.sh` after its setup and then generate the sound tracks. Pass `district` or `road` as the final argument to `edit.py` to encode that reel. The cutter expects complete sets of frame files. The original comparison and destruction shots can be recreated using the earlier revision `df46384` as the candidate.

To run the larger fracture with worker jobs as in gameplay, use

```sh
godot --headless --fixed-fps 30 --script tools/impact/district.gd -- house new /tmp test workers
```

Omit `workers` for synchronous timing like the capture. Two alternating runs of each mode on the shared Linux machine peaked at 287–298 ms for synchronous cuts and 88–119 ms with workers. A separate worker run under concurrent test load peaked at 281 ms. A fixed-fps simulation can run ahead of the workers. Worker scheduling changes the tick of fracture and the exact debris motion. Even with workers, admitting a large wall and its debris can exceed the 16.7 ms budget of a 60 Hz game. These are headless step times, including scheduling, and exclude GPU rendering.
