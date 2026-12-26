# Breakaway roadside fixtures

```gdscript
const Furniture := preload("res://addons/anka_world/roadside/furniture.gd")
var fixture := Furniture.new("lamp")
fixture.transform = site
add_child(fixture)
fixture.fracture.connect(impacts.fracture)
```

Use an unscaled transform at the ground contact, with +Y up. The lamp arm points towards −X. The chevron and bin face +Z. The fence spans X. Leave the root in place after adding. Fixtures occupy layer 16 and collide with masks 1 through 16 (bitmask 31). Include 16 in the vehicle mask. A single rigid body initially holds the entire fixture. Jolt transfers momentum before the mounting check. A tap reseats the fixture. A stronger blow frees it, emits one `fracture(at, surface, joules, count)` signal and sets `broken`. Splash damage can use `fixture.blast(world_point, radius, joules_at_one_metre)` or the world's existing Blow dispatcher. Use just one. The convenience method skips cover tests, samples one point per body and caps the speed change at 13 m/s.

Save `fixture.state()` as a Godot Variant after the physics step. On a fresh fixture of the same type at the same site, call `restore(data)` after adding it to the tree. Saves include local transforms and world velocities for the body and detached pieces. Restoration is silent. Short-lived chips and pending impacts are omitted.

| Kind | Reference dimensions | Dynamic bodies after release |
| --- | --- | --- |
| lamp | Shared [street lamp](../props/street_lamp.gd) survey defaults, 9.5 m high with a 2.3 m arm | 1, sheared base and pole move together |
| sign | [FHWA W1-8 conventional chevron](https://mutcd.fhwa.dot.gov/pdfs/11th_Editionr1/Chapter2cr1.pdf#page=4), 18 × 24 inches | 1, post and face |
| bin | [Rossignol KOROK 240 L](https://www.rossignol-re-pro.net/uploads/brochures/EN56620.pdf), 580 × 735 × 1070 mm, 200 mm wheels | 6, tub, lid and four loose items |
| fence | [Nominal 4 × 8 ft cedar fence](https://www.homedepot.com/b/Lumber-Composites-Fencing-Gates-Wood-Fencing-Wood-Fence-Panels/4-ft-x-8-ft/Cedar/Wood/N-5yc1vZc3pkZ1z0vir2Z1z19wkoZ1z26l87), rounded to 1.2 × 2.4 m | 14, two rails and twelve boards, plus a capped visual chip burst |

Dimensions only. Geometry uses the shared procedural mesh tools. Styling, loose contents, mounting heights, masses, thresholds, impact scattering and bounce are estimates. All fixtures use simplified collision surfaces. The bin contents ignore their own tub so they can escape its convex hull. Fence separation affects the whole panel. Poles can tumble and strike other objects but cannot bend. Released bodies sleep and persist until their parent is unloaded. Stream by district to bound cost.

Run `godot --headless --fixed-fps 60 --script tests/anka_furniture.gd`. This exercises low and high speed FreeChassis contacts on straight and rotated approaches, mass, blast range and momentum, and a binary save round trip. Two Godot 4.7.2 Linux cloud runs gave about 2.4–18.4 ms per new fixture including mesh generation and tree attachment, with substantial scheduling noise. No target-device timing or calibrated collision footage comparison yet.
