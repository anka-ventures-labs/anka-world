# Scripts beside the cars' recipes

Written while the vehicles of Atum World were built from photographs. What builds a vehicle is in the engine, in `recipes/` and `tools/vehicles/`; these only look, measure and compare. Working tools, tersely written, tried again on 26 December 2026 unless marked.

```sh
export ENGINE=/path/to/atum-world PYTHON=python3 GODOT=godot OUT=/tmp/cars
. keep_cars/env.sh            # says what each variable is for
cd $ENGINE
```

| Script | What it does and how it is called |
| --- | --- |
| `env.sh` | The variables of all the others |
| `stripes.py` | Two builds of one car with mirroring stripes, before beside after: `stripes.py OLD_FOLDER NEW_FOLDER OUT.png` |
| `copies_sheet.py` | Light copies beside their bodies and how many degrees they look another way: `copies_sheet.py OUT_FOLDER [NAME ...]` |
| `gloss.py` | The drawing under both (`buffers`, `shine`), and by itself the numbers of one folder: `gloss.py ASSET_FOLDER OUT.png` |
| `truth.py` | For import: `uneven` says how far a thinned panel looks off the surface it was cut from |
| `spikes.py` | Paint triangles that carry a rim's direction into a face: `spikes.py BODY.glb.bin ...` |
| `sides.py` | Outline of the light copies against the body, in millimetres; finds lost mirrors: `sides.py [NAME ...]` |
| `sizes.py` | Triangles and bytes of all light copies: `sizes.py OUT.json [EARLIER.json]` |
| `all_copies.sh` | All light copies again with one build of the tool, with sizes before and after: `all_copies.sh`. Not run as a whole in this form |
| `clicks.py` | A piece of a photograph enlarged with its pixel numbers, to read places off: `clicks.py PHOTO x0,y0,x1,y1 OUT.png [scale] [step]` |
| `overlay.sh` | A built car's outlines on its photographs, for the relief cars: `overlay.sh CAR WORK VIEW ...`, with `PHOTOS` set |
| `fit_car.sh`, `seams_seen.py` | A relief car's hull alone, and how far its seams lie from where they were traced: `fit_car.sh CAR WORK`, with `PHOTOS` set |
| `seams_compare.py` | Two results of it side by side: `seams_compare.py OLD.json NEW.json` |
| `joints.py` | Steps between the hull and bonnet, roof, hatch and screen, run in WORK: `joints.py CAR shape.npz ...` |
| `fitlab.py` | A relief car's hull with other stiffness, drawn with stripes: `fitlab.py CAR OUT.png now:0,0,0 trial:.15,0,0,10`, that is ends, two stiffnesses, doors; `WORK` and `PHOTOS` set, `PRESS=1` with the folds. The recipes already hold what was chosen |
| `vf6_wall.py` | The VF 6's wall alone with other smoothing, two minutes: `vf6_wall.py OUT.png now:.12 loose:.4`, with `WORK` set |
| `vf6_behind.py` | The VF 6 against clicks in two photographs that its solver never had; its head says how |
| `panes.gd` | How the wreck code sees each car's glass: `godot --headless --path . --script panes.gd` |
| `stage.py`, `street.sh` | A car on a street of the Hanoi game, old beside new: `street.sh CAR OLD_FOLDER NEW_FOLDER [#colour]`, with `GAME` a copy that may be written to. Put together from what was used, not run in this form |
| `car_tests.sh` | The engine's tests that a changed car has to pass: `car_tests.sh [TOWNS]`. The same tests one by one, not run in this form |
| `trial_build.sh` | Can a vehicle be built from the repository alone? `trial_build.sh COMMIT cars/vinfast_vf7 bikes/honda_vision ...` |

Overlays and enlarged pieces show other people's photographs. They belong in no repository.

## Not in the repository, and to be fetched again

- **The photographs.** Each recipe's `photographs.json` has their addresses. No build needs them, only measuring again.
- **The five downloaded models** (Defender, Porsche 930, Volvo S90, VW T1, Wrangler). Each `recipe.json` has address and sha256. There was no copy of them on the machine where this was written and the address could not be tried from there. Should it die, these five
  can no longer be built, only their finished files used. Their licence, CC BY 4.0, allows keeping a copy.
- **Blender** for the traced shade, a C compiler, and Python with numpy, scipy, opencv, shapely and meshoptimizer: see `tools/vehicles/README.md`.

## What is open, by vehicle

| Vehicle | Open |
| --- | --- |
| VF 6 | Reflections below the rear lamps are knotted. One or two hair-fine ticks under the rear window. The lower corners of the tail: the side view wants them 1 to 3 cm further back than the views from behind. The bow under the glass is inferred. No cabin; `photographs.json` marks two pictures as of the inside only |
| VF 8 | 163,000 triangles, the heaviest of the VinFasts; with about 150,000 the tail and sides mirror worse |
| VF 9 | No cabin |
| Limo Green and taxi | Height of the folds by eye. No cabin and no photograph of one in the list |
| Minio Green and taxi | Rear corners only a little calmer. The worst tenth of its seams misses by 15 mm. No cabin and no photograph of one |
| Morning, Grand i10 | Seams miss by 2.1 and 1.8 mm in the median, 6 mm in the worst tenth. Colours' Vietnamese names not checked. No cabin and no photograph of one |
| CX-5 | Seam between bonnet and wing is weak, the sills stand 4 cm, at worst 8, off what was solved, a chink of 1 cm beside the wipers. No cabin and no photograph of one |
| Vios | Which face is common in Hanoi. Height of the folds by eye. No cabin and no photograph of one |
| EC Van and taxi | The front rests on one blurred photograph, 1 to 2 cm off, at worst 4. Nobody photographed the roof. No cabin and no photograph of one |
| VF e34 and taxi, Herio, VinBus | No cabin of their own to sit in. The Herio's roof sign has no words |
| VF 3, VF 5, VF 7 | Cabins from few inside photographs (four, three and two with solved cameras); what those do not show is by eye |
| Model Y | Rear touchscreen and vents missing; less sure behind the front seats |
| Volvo, Porsche, Defender, Wrangler, VW T1 | Models by others, see above. The Volvo is the heaviest body, 241,000 triangles |
| All | Underside and wheel wells invented. Not timed on a real graphics card since the bodies changed |
