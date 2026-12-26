# Spatial impact sounds

Enable once during loading, after `sound.setup(bank, voices, ride.car)`. Keep the existing knock connection for builds that omit the samples.

```gdscript
ride.bumped.connect(sound.knock)
var impacts := sound.enable_impacts(ride.driver)
breakable.broke.connect(impacts.fracture)
# Call once at the source for a detonation.
impacts.blast(world_position)
```

The driver's crash signal controls the initial contact, buckling, panel chatter and grazing scrape. The voice stays at the impact point. The current road height comes from the player car. The Outdoors bus applies the same glass filter as passing traffic. Place one kit per listener and use the project's usual master limiter.

For a scene without a car, add a stationary `impacts.gd` instance and call `fracture`, `blast` or `sound("glass", at, level, pitch)`. Level is linear from 0 to 1 and pitch is a playback rate. Call `sound("slide", at, level)` on the onset of sustained tyre slip. Use `fracture` once per break, avoiding duplicates from an existing glass report or a driver event that already includes wall debris. These are short one-shots. Looping, occlusion, and ongoing slip tracking are left to the game.

**Exports** need the non-resource filter `addons/anka_world/audio/impact_kit/*.bin` if this kit is enabled. `impacts.available()` reports whether the samples loaded. If absent, the original `sound.knock` connection continues to work. The default path allocates no players and decodes no additional sounds.

## Cost and source

Nine original synthesized stand-ins use filtered noise, damped body and pane resonances and irregular contact trains. Timing and levels were chosen by ear. All files are mono 48 kHz PCM WAV with a .bin suffix for direct loading. They total 1,542,156 bytes. Setup took 16.65–40.56 ms across five Godot 4.7.2 Linux headless trials. The 20 positional voices are reused across events and reject quieter arrivals when saturated. Target-device performance and absolute sound levels remain unmeasured.

From the repository root, run `python3 tools/impact_audio.py /tmp/impact-audio` with NumPy and SciPy. The generated `kit/` holds the dry layers. The sibling stereo WAVs are edited four-second review mixes with an impact at one second, including reflection and approach layers. They are independent of live gameplay playback.

Run `godot --headless --script tests/anka_impact_audio.gd` to check pitch-independent event counts, uphill placement, legacy playback, sample format, pool limits and idempotent driver switching.
