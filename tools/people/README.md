Two ways to make people:

- **[People in a pose](#people-in-a-pose):** still, light figures seen in passing, such as drivers in traffic.
- **[Photographed people](#photographed-people):** people seen close, who move, act and change clothes.

# People in a pose

```sh
export BLENDER=/path/to/blender        # 4.2 or later
python3 tools/people/seat.py recipes/people/rocketbox/f05/recipe.json SOURCES assets/people/rocketbox/f05
godot --path . --script tools/people/person_view.gd -- assets/people/rocketbox/f05 out.png     # from four sides
```

Makes a still, light figure out of a rigged one: a driver at the wheel, a rider on a scooter, a guest on a chair. Arms and legs reach given points as real ones do, with their own lengths,
elbows and knees bent the right way, and fingers closed round what they hold. `people/seated.gd` draws it and turns its head.

1. **Get a person.** The recipes name [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) files by path, commit and SHA-256: 40 women and 40 men who are free to use, and many in
   work clothes. Put the FBX and its two or three pictures (`body_color`, `head_color`, `opacity_color` if it has one) in one folder.
2. **Write the pose** in metres from the point between the eyes. `seat.py` says at the top what a recipe may hold. Copy a driver's and change the names and hashes: the same pose fits any of them.
3. **Run it.** About 6 s. It says how far a hand or foot falls short of its point.
4. **Look at it** from four sides, then where it is to sit. Hands and elbows show a wrong pose first.

| File | Is |
| --- | --- |
| `seat.py` | Pose, wheel, seat, picture. The mesh is thinned and shaded by `tools/vehicles/pack.py` |
| `read_fbx.py` | Blender's part: skeleton, weights and corners as plain arrays. Nothing is drawn or posed there |
| `person_view.gd` | The picture from four sides |

Limits: bones need Rocketbox's names (`Bip01 ...`), which 3ds Max bipeds share. One pose per file. Clothes do not fold anew, so a coat follows the body. The bars of a scooter (`grips`) are
tested on an invented person only: nobody has ridden one yet.

# Photographed people

Turns full-body scans of clothed people into parts a game can combine:
bodies, garments, hair and clips on one shared skeleton and one rest pose.

## Sources

| What | Where | Licence |
| --- | --- | --- |
| Body, skeleton, UVs | [MHR v1.2.2](https://github.com/facebookresearch/MHR/releases/tag/v1.2.2), `mhr-assets-v1-lod1.zip` and `-common.zip` | Apache 2.0 |
| Scans | [HSRD-100](https://huggingface.co/datasets/digitalrealitylab/HSRD-100) LOD0 zips, by Digital Reality Lab (www.digitalrealitylab.com), modified here | CC BY 4.0 |
| Blazer | HSRD-100 `HSR0112-Body-062`, LOD0 zip, SHA-256 0cf1eafc337ff66da0891c6c6ff5202c4c92365f00587ae5dad530f08977b2e7 | CC BY 4.0 |
| White shirt, chinos | HSRD-100 `HSR0023-Body-060`, LOD0 zip, SHA-256 99560767b0d28f67009f9ae6e3c465bd2478d4e6debe88a6eb9245ffd600a135 | CC BY 4.0 |
| Clips | [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) `Assets/Animations`, commit 0943055d, and one avatar's bind pose | MIT |
| Jumps, stairs, lying, eating, housework, backwards and sideways | CMU Graphics Lab Motion Capture Database, as [BVH by B. Hahne](https://github.com/una-dinosauria/cmu-mocap). The data was obtained from mocap.cs.cmu.edu, created with funding from NSF EIA-0196217 | free for any use |
| Face and hand landmarks | MediaPipe `face_landmarker.task`, `hand_landmarker.task` | Apache 2.0 |

SHA-256: `lod1.npz` c49cbd7c…eedebef4, `rig.npz` 58edb549…de276b7.

**Never commit photographs, textures or models made from a scan.** This
repository is public. Whether the people's releases cover an altered likeness
in a game has to be confirmed in writing with Digital Reality Lab before
anything ships.

## Working folder

`$ATUM_HUMANS`, or `~/.local/share/atum-world/humans`. Do not use a cache or
temporary folder. Files from the MHR zips carry 1980 dates, and they vanished
from `~/Library/Caches`, probably to an age-based cleaner. `touch` them.

- `KEY/` one scan and everything derived from it.
- `motion/fbx/` and `motion/cmu/` downloads of `fetch_motion.py`, checked against
  `motion.tsv`; `motion/raw/` clips read out of FBX by `godot/clips.gd`;
  `motion/avatar/rocketbox.glb` the avatar whose bind pose the clips use.
- `library/raw/` parts, `library/textures/`, `library/close/` and `library/game/`
  the Godot resources.
- `work/` run from here: `m/` (Python 3.12 environment), `data/` (`face.task`,
  `hand.task`, `mhr_eyes.npz`), `mhr/assets/`, `stage/` (a Godot project with
  `addons` linked to this repository's).

## The shared rest pose

MHR's own neutral: arms about 45 degrees down, metres, y up, facing +z, bare
soles at y = 0. Every bone rests unturned, so one clip holds for every body and
only the hips' travel is scaled. `rig.py` folds MHR's 127 joints into 75 bones
named as Godot's `SkeletonProfileHumanoid` where it has a name. Bodies share
vertices and texture coordinates, so a garment can say which skin it hides by
vertex number, for anybody.

## People and captures

A capture (`HSR0028-058`) is one scan of a person in one outfit and pose. A person
(`mara`, `owen`) is measured from all their captures; `NAME.json` lists them with
the stated height and weight. `library.json` names people under `bodies` and
captures under `from`.

| Step | Does |
| --- | --- |
| `seg_bare.py KEY` | Labels the two captures with bare arms |
| `person.py NAME` | One identity, one set of bone lengths, a pose for each capture. Bare skin is matched, cloth only bounds the body, the volume agrees with the weight at 1.0 kg a litre, the head keeps its shape. 10 minutes |
| `shape.py NAME` | Writes `NAME/rest.npz` in the shared rest pose with the old head on it, so hair, eyes and face textures still fit |
| `supple.py NAME` | Fits skin weights (four bones) and rest points so that plain skinning comes close to the body model's own pose correction. Run it once more after `shape.py`. 20 seconds |
| `bare.py NAME` | Skin of arms and legs from the capture that shows them |

| | mara before | mara | owen before | owen |
| --- | --- | --- | --- | --- |
| Shoulders with hanging arms, mm off the corrected body, median | 6.7 | 3.0 | 8.5 | 2.8 |

A person's own clothes keep their scanned size on the new body (`fit.settle`) and
only go with the bones. The made tank top and T-shirt take their ease and folds from the
shirt that person wore in a capture (`folds`). `clips.py` no longer points the
collarbones the avatar's way: that stood the shoulders 4 cm too far out.

Garment settings for one-colour shirts: `shy` (drop cloth this near to hair),
`cool` (cloth must be this much bluer than red), `dark`, `level`, `print` (dye over a
white print), `dots` (a print of small dots: wider pale spots are filled), `opened`
(boxes that stay open), `longer` (let the hem down in front and at the back, an estimate),
`carry` (false: do not paste seen cloth over guessed cloth), `facing` (boxes in which
cloth ends where it turns inwards, for half a view of the inside of a collar) and
`unfray` (metres: shreds along an edge that hang on by less than twice this go, and the
edge is drawn smooth). In `library.json`, `room` is how far a top may be moved out over
trousers and `hem` how often its edge is smoothed.

Trousers on somebody else are pulled in to 6 mm off the waist (`WAIST` in `refit.py`).
Without it his jeans stood 36 mm off her, and no shirt could hang over them.

`python fetch_scans.py [KEY ...]` downloads the captures in `scans.tsv`, checks their
SHA-256 and makes the 8K colour the labelling reads.

## Order

`run.sh KEY STEP ...` is the one way to run a step. Per person: `seg` or
`seg_him` (labels), `body`, `marks`, `body` again, `python marks.py KEY fine`,
copy `labels.npy` to `labels2.npy`, then `run.sh KEY` for the rest of the chain.
`KEY.json` holds what was read off the pictures.

For everybody, in this order: `refit.py` fits what our own people wore in their
captures to each body, `library.py fit` does the same for donors, `clips.py` puts the clips named in `clips.json` on the skeleton (45 seconds
for all), `seeclips.py` draws and measures them without Godot, `sewn.py` makes the
tank top and T-shirt, `wear.py` the glasses, cap, watch and bag, `library.py` writes the parts,
and `godot/pack.gd` turns them into resources with distance levels.
`godot/stage.gd` photographs people from the library (`stage/sheets/`), and
`godot/touch.gd` prints how well they touch things in millimetres.

`strands.py` holds what hair and lids need of plain geometry: closing the crown
no camera saw, closing a parting, trimming shreds by their real size, leaving out
hair that a scan's guessed shoulders had swallowed, bending strands over a
shoulder, and shutting an eye. `tests/people_tools.py` runs it on made-up heads.

`mouth.py` makes teeth, gums, a tongue and the hollow of the mouth, about 1,050
triangles. They are made, not captured. It lists each size with its source, and
says which were looked up and which are remembered. It leaves out the 32 faces that
close the mouth of the body model and sews the hollow to the lips there. The
upper set stays with the head; the lower set and the tongue go with the chin as
one stiff piece in every expression. `teeth` in `mara.json` and `owen.json` gives
the shade (L*, a*, b*) and how far the upper teeth show under a resting lip.
Looked for first, on 23 December 2026: MakeHuman's teeth (Ubuntu's
`makehuman-data` 1.1.1) are marked AGPLv3 in the files, and open scans on Zenodo
are patients, human remains or animals.

`lid_fold` in `KEY.json` is how high the upper lid is folded away, in mm along the
skin, read off the picture. `face.py` paints that skin from what lies round it.

[HANDOFF.md](HANDOFF.md) has the exact commands, versions, checksums, what to
do without a GPU, every known fault and the next step.

## Clothes from people who are not in the library

Some captures only lend clothes. Nobody's face or body is taken from them, so
their chain is short, and `library.py fit` then moves the garments to every
body. `KEY.json` needs `stem`, `donor` (the labelling rule in `donor.py`),
`joints` read off a picture, and `garments`.

```sh
python donor.py KEY labels ; python body.py KEY
python donor.py KEY carry  ; python rest.py KEY ; python cloth.py KEY
python library.py fit garments textures
```

| Garment | Captured | Made |
| --- | --- | --- |
| `blazer`, slot `over` | Shape, folds, seams, pockets, black cloth | Its front and hem edges are drawn straight. Any colour but black is a dye |
| `shirt`, and `shirt_in` in slot `under` | Shape, folds, collar, placket and buttons of a striped polo shirt with short sleeves | The colour: stripes, badge and shading taken out, then white. With its own stripes it is not offered, because they do not meet at the shoulders. `shirt_in` is the same shirt drawn in at the waist and cut off below it, for trousers with a waist |
| `chinos` | From the ankles to the top of the thighs, less what lay in the shadow of the hem | Everything above that, which the polo hid: waistband, fly, button, loops and pockets are drawn by `tailor.py` at usual sizes, and the cloth between the thighs is smoothed |
| `blouse` | 64 % of its cloth, each part in its own place: 51 % from its first capture, the rest from four more of the same woman | 36 %: the upper back under the hair, the insides of the sleeves, the sides. The stripes there are carried on from the real ones around them |

There is no white button-up shirt anywhere in the 100 captures.

`beside` in a garment's settings ends the cloth where the scan shows something
else next to it (labels as in `seg.py`), which finds lapels, vents and short
sleeves without a curve for each. `on` in `library.json` names what may be worn
under an outer garment, and the garment is moved out to make room for it.

### Several captures of one garment

One capture never sees all of a garment. Where the same person was captured again in
the same clothes, `more` in the settings names those captures, and `lend.py` takes from
them what the first one did not see:

```sh
python donor.py KEY2 labels ; python again.py KEY2 ; python rest.py KEY2     # `again` in KEY2.json names the first
python cloth.py KEY top
```

`again.py` keeps shape and lengths of the body and finds only the pose. The garment
is put into that pose, laid on the cloth there and slid along it until the pattern both
saw agrees, by 5 to 10 mm. A graph cut chooses which capture each place comes from,
with the seams where the pieces look alike. The height of the cloth over the skin is
taken as well, its loose folds are not, because cloth bunched up at a bent elbow
unfolds badly. `stripe` (metres from one stripe to the next) carries stripes on into
the last gaps: which way they run, how close and how far through the pattern is read
off the real cloth, and solved for in the gap. Without `stripe`, `carry` copies large
pieces from elsewhere on the garment. It takes 5 GB and about eight minutes at 4096.

### More settings

`front` (lines of height and x along which the free edges of a coat are cut), `drawn`
(the height below which they fall in one line), `waist` (metres over the hips' joint: a
made waistband there), `calmed` (boxes smoothed over),
`unclear` (boxes in which no capture is believed), `shadow`, `pale` (cloth no
brighter than this many times the middle), `slit` (metres of edge, shorter holes are
sewn up), `cuffs` (how often the rings of the sleeves are evened out). An `open` curve on an
arm ends the sleeves by itself, `beside` then only ends the trunk. In `library.json`: `tucked` (where a shirt is drawn in and cut, over the hips'
joint), `rise` (the height of a made waist, per body), `looks` (wears the texture of
another garment), `budget` (triangles, where the slot's own would fray it).

Dyes are laid over `NAME_plain_albedo`: the cloth's own light and dark, with the
light it was captured in measured over the surface and divided out.

## Why there is custom code

| Need | Used | Gap filled here |
| --- | --- | --- |
| Garment weights | robust weight transfer by inpainting (Abdrashitov et al. 2023) on libigl | sleeves that lie on the chest in the scan take the nearest skin facing their way |
| Garment surface | screened Poisson (MeshLab) | opened in the rest pose first, so layers the scan fused come apart; hems cut by a smooth curve |
| Retargeting | clips read by Godot's `FBXDocument` | `SkeletonProfileHumanoid` retargeting needs an imported scene and has no place for MHR's twist bones; `clips.py` is one rotation per bone |
| Distance levels | Godot's `ImporterMesh.generate_lods` | hair cards, which a simplifier melts: fewer whole ones instead |
| Hair | Marschner's lobes in Karis's fit; colour and strand direction from the photographs | `hair.py` and `cards.py`. Looked for on 23 December 2026: the maintained card makers are paid Blender add-ons or part of Unreal, and start from a groom, not from a scan. HairDeck (Apache 2.0) makes stylised hair from a portrait. DiffHairCard (2025) is a paper that also needs strands |

## State

What is open, and what is made and not captured, is in [HANDOFF.md](HANDOFF.md).
