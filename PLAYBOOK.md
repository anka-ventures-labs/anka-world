# Atum World · building another world

**Every meaningful improvement should become reusable wherever physically appropriate.** Each project consumes a tested foundation and returns better systems, assets, recipes or tests. Success means another authorized team can reproduce the result from authorized inputs, then change location or era without copying a game.

This playbook is for studio projects and other consumers authorized by the rights holder. The [license](LICENSE) applies. The current modules cover parts of it. Generating a finished world from a location and date alone remains a goal.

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

Copy the pinned addon as described in the [README](README.md). The stable Godot resource path remains `res://addons/anka_world/` across the repository rename. Run `GODOT=/absolute/path/to/godot tests/run.sh` from the engine root. Keep one geometry definition for the visible surface, contact, interaction and audio boundaries. Check the first playable route before filling out the district.

| System | Reuse | Supply per project |
| --- | --- | --- |
| Lighting | Solar geometry, atmospheric scattering, sky tables, exposure and ambient response | Regional air, cloud registration, time and weather inputs |
| Materials and environment | Surface response, canopy occlusion, foliage and ground shading | Local scans, palettes, material assignments, wear and placement |
| Rooms and canopies | Bounced light, lamps by day and night, and an eye that adapts at the door | One record per building type: boxes of air, lamp positions and levels, surface colours |
| People | Skin, hair, eyes and cloth shading, maps from a character's own textures, baked shade and garments cut to the body | Licensed characters, a map spec per character, clothing measurements and colours, animation and behaviour |
| Display | The whole panel on a Retina screen, with 3D drawn at one pixel a point and rebuilt by an upscaler | The window size in points and `allow_hidpi` in the project |
| Architecture | Frames, panes, entrance shadows and window emission | Footprints, storeys, occupancy and period details |
| Coast and vegetation | Shore shading, sand, plants and cover recipes | Tides, surveyed shore, species, density and season |
| Vehicles and weather | Chassis response and shelter volumes | Measured vehicle data, road surface and roof geometry |
| Props, water and boats | Benches, lamps, sloops and packs from dimensions, hulls that ride the drawn waves, averaged ripples | Photographs and published sizes, moorings, wind and swell |
| Cabins, cameras and keys | Light through measured glass, a follow boom for rooms, prompts and key lists | Glass corners, wall tests, words and actions |
| Handling | Doors, sliding panels, curtains, taps, seats and things to pick up, with the rules that keep them out of walls and walkers | The model's nodes, points and colliders, the prompts' look and the keys |
| Walking | A body moved by keys or by a tap on the floor, its way round things and through doors, low steps, gait and an eye that follows | Floors, blocks, the moving leaves, the start, the keys and where the eye looks |
| Measuring | What a finger points at, a tape that finds corners and straightens, and a verdict on furniture: room, doors, the open side and the way to it | The model's triangles by thing, floors, things, doors and panels, the pieces on offer, the words and the buttons |
| Baked room light | Sky, lamps and all bounces in two pictures per page, for browsers and phones, and the shader that reads them | Surfaces with their colours, lamp places, the sky, and which things move |
| Closed solids | Cups, vases, basins, boards and handles as watertight meshes with a real inside, and a check that finds the ones without | Profiles, wall thickness and finishes |
| Quality lab | Camera measurements, capture records and image comparisons | Route, reference frames, motion paths and acceptance criteria |

Start each visible thing from a photograph, a scan, a survey or a published dimension, and write the source beside the number. The first playtest of Malibu found that the parts players called odd (hovering boats, a sitter inside a bench, a plastic cabin, a still sky) were the parts made by eye. Compare drawn frames with photographs of the same kind of place before calling them finished.

Keep shared light state authoritative across surfaces. A different city should change atmospheric inputs and materials without a second sun clock. Gameplay, character motion, vehicle interiors and spatial audio still require consumer work. Extract each proven capability as its own module when it can run independently.

## 4. Prove equal or better quality

Run these checks in each consuming project using its build tools. The foundation does not supply a universal world generator.

1. Regenerate twice from clean inputs. Compare IDs, transforms, asset digests and route accessibility. Move or rotate a site and reorder the input to expose hidden assumptions.
2. Test the new region and a materially different earlier one. Walk, drive, stop, enter, interact, save and resume. Check foot and wheel contact, camera stability, braking, sound direction and transitions indoors.
3. Capture matched views in daylight, advancing twilight, darkness and weather. Hold camera, clock and motion constant across builds. Compare to local references. Inspect reflections, silhouettes, material scale, temporal stability, sound and perceived control. Record any degradation separately from aggregate scores.
4. Measure cold start, memory, package size, frame-time tails and stalls on target devices. Use `lab/pace.gd` offscreen. Before building on a large saving, confirm it with means and a second method. Verify lower-cost settings and offline packages in isolated profiles. Reject blank frames and renderer errors. Keep failed evidence separate from valid runs.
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
