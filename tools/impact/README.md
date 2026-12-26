# Atum impact review

The four review reels use the Model Y in `assets/cars/model_y`. Each shot runs for four seconds followed by a half-speed replay, except for the six-second building shot and its eight-second replay. The yard, paint, cameras, lighting, speeds and blast settings are test inputs. The yard has no traffic AI routes or save data. The sound mix is original synthesized Foley, shared across the comparison and added offline. The game's optional spatial sounds have a separate test.

## Reproduce the reels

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
