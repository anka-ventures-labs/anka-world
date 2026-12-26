# Annealed windows

`pane.gd` extends [Breakable](README.md). It reuses the star pattern counted on the two reference photographs listed in `patterns.gd`, the convex cell cutter, joint graph and Jolt bodies. Skin, edge finish, cross fractures, spin, the thickness of 6 mm and energy thresholds are estimates for play. Glass density comes from `matter.json`. This models an ordinary sheet with a held crack stage. Laminated and tempered glass would need different failure modes.

```gdscript
const Pane := preload("res://addons/anka_world/breaking/pane.gd")
var pane := Pane.new(Vector2(2.6, 1.9), 42)
pane.position = sill_centre # local X across the opening, Y up, Z towards the street
add_child(pane)
var at := pane.to_global(Vector3(-0.27, 1.1, 0))
pane.strike(at, -pane.global_basis.z, 25.0)
# After the first fracture, another hit through the same opening
pane.strike(at, -pane.global_basis.z, 500.0)
```

Hits at or above `crack_energy` (8 J by default) contribute to damage. The first of these cuts the glass around that contact. The whole sheet continues to stop a ray across the seams. Once accumulated energy reaches `release_energy` (95 J), the frame loses the glass. Large hits can do both at once. Removing support also releases the pane. A fraction of the final impact drives the shards, with less speed farther from the blow. Direction comes from the strike or blast source. `broke` reports zero loose pieces for a held crack and the number released on shatter. The inherited `struck` applies Breakable's factors for cars and blunt hits first.

Leave `threaded` true in play. The first cut runs on a worker and can arrive several frames later. At most one completed threaded sheet joins the physics world per tick. A waiting pane still has its blocker. The six-pane regression checks this limit and eventual release. With `threaded = false` the cut is synchronous, useful for fixed-tick recordings. A standalone sheet uses up to 44 pieces. The shared global limit in `chunk.gd` can retire older loose shards. On the cloud Linux machine the 43-piece, 2.6 × 1.9 m synchronous cut took about 21–83 ms under varying concurrent load, excluding the subsequent release. One capture measured 74.1 kg combined mass and 162.5 J translation just after a 500 J hit. Target hardware remains unmeasured.

## Town use

Use `Solid.take(town)` before `Ruins.take(town, solid)`. Enable `fronts.breaks` before `fronts.setup()` and assign `ruins.fronts = fronts`. Keep the wall and roof triangles in the town for collision. Ruins listens on section bodies that have no other blow receiver. A hit on the drawn glass opens that bay and forwards the blow to the pane. A nearby blast can open the closest exposed glazed bay within 6 m even when the wall stays intact. Existing open bays and the bays breached by the blast also react. For performance only the bay facing the blast on each wall is considered for this extra opening, with a maximum of one extra room per blast.

Town windows use up to 24 bodies each. The cost of opening a bay is additional. A window can still be too high or small to enter. Save data does not store the condition of individual windows.

Run `godot --headless --fixed-fps 60 --script tests/anka_panes.gd` for a standing and rotated sheet, impact, clearance, blast and body cap. Append `-- WORK/dressed WORK/town_right WORK/town_left` after the town and fronts fixtures have been built to exercise ray hits on two whole facades and a blast below masonry strength.
