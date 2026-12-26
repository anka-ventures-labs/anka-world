# Atum impact review

The two 24-second reels use the Model Y in `assets/cars/model_y`. Each shot runs for four seconds, followed by a half-speed replay of the impact window. The yard, paint, cameras, lighting, speeds and blast settings are test inputs. The yard has no traffic AI routes or save data. The sound mix is original synthesized Foley, shared across the comparison and added offline. The game's optional spatial sounds have a separate test.

## Reproduce the reels

Run from the candidate project root. Tested on Linux using Godot 4.7.2, Jolt, a working OpenGL display, Python 3 with Pillow, NumPy and SciPy, FFmpeg with libx264 and AAC, Liberation Sans and DejaVu Sans Mono. Set `GODOT` to an absolute executable path if necessary. Use a fresh output directory outside the repository.

```sh
git worktree add --detach ../atum-reference 4bda8bc1b4711e41cf3391aa4fb66e79d2fc74ad
tools/impact/capture.sh ../atum-reference ../atum-capture
```

The MP4s are in `../atum-capture/videos`. For an existing reference checkout only the second command is needed. The render needs a display even when using software OpenGL. On the Linux cloud machine individual 120-frame captures took roughly a minute each in software, with some jobs overlapping. This is offline capture time. Target-device frame times, both quality levels and a full town drive remain unverified.

## What the camera sees

- **Collisions** at 0, 8 and 16 seconds show a centred rear hit, offset rear hit and side hit. `trace.gd` runs Driver and Traffic against the two projects with identical initial conditions on level ground at 60 Hz. The target is stationary loose traffic. `film.gd` replays the recorded poses and contacts with the current renderer and wreck grid. The revised view also shows the chassis reaction and impact effects. There is no steering correction during these runs.
- **Destruction** shows a parked car blast, a masonry strike and a sideways curb trip. `stunts.gd` uses a separate Jolt chassis and four suspension rays. The first shot deliberately uses a strong impulse and explicitly releases the front right door with an extra kick. The engine simulates the resulting motion. The curb shot starts with lateral speed. These are staged stress tests, with estimated body, tyre and masonry properties. Street traffic has no automatic handoff to this chassis.

## Fast checks

Run `godot --headless --fixed-fps 60 --script tests/anka_impact_response.gd` for contact behaviour. To check the physical outcomes without capturing frames run

```sh
for shot in blast wall roll; do
    godot --headless --fixed-fps 30 --script tools/impact/stunts.gd -- "$shot" new /tmp test
done
```

Each shot should print `ANKA STUNT OK`. The group's other checks in `tests/run.sh` cover upright landings, small fragments, a released panel, breakable supports, sound and the visual effects.
