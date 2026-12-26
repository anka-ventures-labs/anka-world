# What was made beside the engine, and is worth keeping

Scenes that measure, programs that judge pictures, and notes on what did not work. From two days on light, shade, shop windows, grounds and walks. None of it is part of a game and none runs in a test.

**How to call them.** `ATUM` is a clone of atum-world with its assets, `GAME` the `game` folder of a place, `KEEP` this folder, `OUT` a folder that exists.

```sh
godot --path $ATUM --script $KEEP/light/patches.gd -- $OUT even       # a scene of its own. Needs a renderer: --headless draws nothing
godot --path $GAME --script $KEEP/cost/memory_by_name.gd -- drive-day  # "in a place": it opens the game's main.tscn and data/views.json
cd $ATUM && python3 $KEEP/walks/plans.py $GAME/data/town $OUT/%d.png   # programs that read a town run from the root of atum-world
```

The first line in each file says its words. Python needs numpy and opencv, some scipy, shapely, trimesh or embreex. **State:** all scenes compile against eba623c, but I did not draw them again there. Of the programs I ran `plans`, `lines_on_road`, `gate_views`, `yard_traced`, `dark_true`, `dark_fit` and `beside` in this form.

## light

| File | What it does |
| --- | --- |
| `patches.gd` OUT [even] | Matt patches in the open against theory. **The first thing to draw when walls look wrong** |
| `wall_in_street.gd` quick\|even | A white wall in a street of 14 m, with and without the field of the ground |
| `yard_lab.gd` SETTINGS OUT.json | Each spot of `tests/yard.json` under any setting of shade and light from the screen. `yard_settings.json` has those that were tried |
| `yard_traced.py` YARD [OUT.json] | The true light for that yard. Run it after moving a box |
| `yard_table.py` YARD OUT.json... | Both beside each other, and how far off each setting is |
| `crowns.gd` OUT DEPTH, `plant_forms.gd` OUT | Trees and shrubs by sun, cloud and night. The second says how bright their upper and lower halves are in all three forms |
| `ball_traced.py` | What a solid shrub and crown should get, for `plant_forms.gd` |
| `leaf_slopes.gd` | 30 cases of leaves that lean. Says BAD if one is lit from the wrong side |
| `dark_under_things.gd` OUT [taa,small,fsr,none,wet,hill] | Cars at a kerb, a leg, a wall: close views to look at |
| `dark_at_rims.gd` OUT, `rims.py` FOLDER... | The same with 16 samples a pixel and with ours, and how many pixels are off, engine by engine |
| `thin_lines.py` BASE BOXES.json PICTURE... | Bright lines at sills, tyres and kerbs that the picture without any dark has not |
| `dark_true.py` ASSETS OUT KIND/NAME... | Light on the road under a vehicle, traced |
| `dark_traced.gd` OUT VEHICLE,... and `dark_traced.py` PICTURES TRUE | What is drawn there, held against it |
| `dark_fit.py` ASSETS TRUE NAME... | Numbers for the formula in `lighting/foot.gdshader`, for a vehicle of another shape |
| `headlights.gd` OUT | Lamps on a wall by night, with light from the screen and without |
| `fade_of_thrown.gd` | Does that light go without a step? |
| `lacquer.gd` OUT, `paint_in_street.gd` OUT | What paint mirrors by angle, against theory, and in a street |
| `probe_after_frames.gd` OUT, `first_mirrors.gd` OUT shared\|own | From which picture on a car mirrors its street, and what it shows before |
| `far_shadows.gd` OUT [light\|own], `sealed_shadow.gd` OUT FOLDER | Shadows of light copies from near to 200 m, and without slits |
| `shop_windows.gd` OUT [TRADE TRADE] | Every trade behind glass by day and night, or what two of them cost |

## cost

| File | What it does |
| --- | --- |
| `light_copies.gd` OUT | 300 vehicles in view: draws, and processor time with and without their dark |
| `depth.gd` | Processor time of each part of `rig.depth()` |
| `gathering_the_sky.gd` fast\|even\|even128 | What each way costs and how soon new light is there |
| `probe_in_street.gd` OUT VIEW,... | Draws and triangles of one picture for paint. In a place |
| `coarse_copies.gd` OUT | 341 cars with and without the coarse form |
| `memory_by_name.gd` VIEW,... | What holds the memory, by kind and one by one. In a place |
| `card_after_walk.gd` OUT | Is what lies on the card still right after a walk? In a place |
| `every_vehicle_ready.gd` TIMES | Every vehicle made ready on other threads, again and again. Finds what hangs |

Draws, triangles and memory part by part are in the engine: `tools/play/cost.gd`. Time on a real computer: `tools/play/numbers.gd`.

## starting

| File | What it does |
| --- | --- |
| `tick.py` FILE.gd FUNC... | Puts a clock after each statement of a function, in a copy of the engine |
| `clockt.gd` | That clock. `say()` prints the dearest 45. Linux |

## walks

| File | What it does |
| --- | --- |
| `walk_lab.gd` | 160 people for 7.5 minutes in a place with grounds: through gates, through walls, into things. Runs with `--headless`, in some 8 minutes |
| `plans.py` TOWN OUT%d.png [OVER.json] | Each ground drawn from above with its report, in seconds |
| `lines_on_road.py` TOWN PATHS.json [METRES] | Which lines lie on a carriageway, by the picture of the ground |
| `gate_views.py` GAME/data | Three views of each gate for `views.json` |
| `two_schools.json` | A finish with what two photographs say of a school and a kindergarten: name in two colours, court of two stones, lattice gate |

## ground, pictures

| File | What it does |
| --- | --- |
| `ground_alone.gd` OUT VIEW,... [--move 4 METRES] | The ground of a place without anything on it, still or as the eye moves on. In a place |
| `moved.py` DIR VIEW METRES VIEWS.json | How much of its grain changes between two such pictures, beyond the moving |
| `turned.py` VIEWS.json FIRST ID TURNED ID | Does the rim of the picture change when the eye turns? |
| `patches_of_photograph.py` PICTURE BOXES.json | Light in boxes of a photograph as numbers, so that it can stay where it is |
| `beside.py` OUT COLUMNS WIDTH PICTURE... | Before and after in one picture |

## notes

| File | What it holds |
| --- | --- |
| `tried.md` | What was tried and did not work, and why |
| `open.md` | What is open in light, grounds, planting, streets and houses |
| `unfinished_branch.md` | The branch of 24 December, commit by commit |
