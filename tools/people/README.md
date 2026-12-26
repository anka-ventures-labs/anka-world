Two ways to make people:

- **[People in a pose, and people who stand about](#people-in-a-pose-and-people-who-stand-about):** light figures seen in passing, such as drivers in traffic and visitors at a lookout.
- **[Photographed people](#photographed-people):** people seen close, who move, act and change clothes.

# People in a pose, and people who stand about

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

## Somebody who stands about

```sh
python3 tools/people/stand.py recipes/people/lookout/f17/recipe.json SOURCES assets/people/lookout/f17
godot --path . --script tools/people/standing_view.gd -- assets/people/lookout/f17 out.png     # moments of every motion. From behind: add 205
```

`stand.py` takes recorded motions from anybody with the same bones, turns each bone as it turned there, and keeps the person's own lengths. The result is a mesh with four bones for each
corner and a small picture of turns and ways, by which the graphics card bends it: no skeleton in the scene, one draw each. `people/standing.gd` draws one, `people/visitors.gd` sets
several down.

1. **Copy a recipe** and change the files and hashes. The first motion's first frame is the stance. Take motions that begin and end near it: the tool says how far off they are, and stops where it is too far.
2. **Something held** by both hands in one motion, such as a telephone (`holds`), stays in one of them in all others.
3. **Look at every motion from the front and from behind.** Hands, hair and feet show mistakes first.

4. **Who sits** wants `"seat": 0.46` in the recipe, the height of the seat they are to have. The recorded actors sat on one of 0.54 m. The hips come down, the knees bend, the feet stay.

| File | Is |
| --- | --- |
| `stand.py` | Motions, stance, thing in the hand, mesh and picture |
| `read_motion.py` | Blender's part: how each bone lies in each frame, as plain arrays |
| `standing_view.gd` | A sheet of moments |

## A day at a place

```sh
python3 -m tools.people.gathering day.json game/data/gathering.json
```

Takes the marks of [tools/measuring/scattered.py](../measuring/README.md) and makes people and things of them for `people/gathering.gd`. The photograph says where, how many, how large and of what colour. Who sits there and what
a small dark spot is, the plan says by shares and a seed: write that into its `about`. Chairs go into the shade of a parasol, two who stand together talk, nobody sits beside their twin, and whatever belongs together comes and goes together.

Limits: bones need Rocketbox's names (`Bip01 ...`), which 3ds Max bipeds share. One pose per file for who sits. Clothes do not fold anew, so a coat follows the body. The bars of a scooter (`grips`) are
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
| Sewing patterns | [GarmentCode](https://github.com/maria-korosteleva/GarmentCode) by Maria Korosteleva and others, commit 3b3c23cf. Only its pattern programs and default measurements of cut, none of its body models | MIT |
| Cloth: denim, twill, plain weave, knit | ambientCG [Fabric069](https://ambientcg.com/view?id=Fabric069), [Fabric077](https://ambientcg.com/view?id=Fabric077), [Fabric070](https://ambientcg.com/view?id=Fabric070) and ShareTextures fabric 104, as kept in [MatSynth](https://huggingface.co/datasets/gvecchio/MatSynth) at 5d5c84bb. SHA-256 of each in `fetch_cloth.py` | CC0 |
| Trainers `plimsoll` | "Materials Variants Shoe", © 2021 Shopify, from the [Khronos glTF samples](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/MaterialsVariantsShoe), changed here: stripes, heel patch and loops left off, colours made plain. SHA-256 e1d7cb19…1265a7. Its logos are not covered and not used | CC BY 4.0 |
| Face and hand landmarks | MediaPipe `face_landmarker.task`, `hand_landmarker.task` | Apache 2.0 |
| Hair, skin, cloth and wall in a picture | MediaPipe [`selfie_multiclass_256x256`](https://storage.googleapis.com/mediapipe-assets/Model%20Card%20Multiclass%20Segmentation.pdf), float 32, as `data/parts.tflite` | Apache 2.0 |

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
  `hand.task`, `parts.tflite`, `mhr_eyes.npz`), `mhr/assets/`, `stage/` (a Godot project with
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
| `seg_bare.py KEY` | Labels captures with bare arms, and those that lend only a face |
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
All trousers are pulled up between the legs (`fit.raised`) until they part 3 to 7 cm under
where the legs do. Where thighs touch no camera saw the cloth, and it hung 6 to 15 cm low.

`python fetch_scans.py [KEY ...]` downloads the captures in `scans.tsv`, checks their
SHA-256 and makes the 8K colour the labelling reads.

## New people out of several real ones

`mix.py` makes somebody who was never captured. `NAME.json` holds the recipe under
`mix`, and `new.sh NAME` runs everything from there to the packed library, some four
minutes on four cores. `theo.json` (a lean, tall man in his twenties) and `zuri.json`
(a woman of average build with dark skin) are the two made so far.

| Key | Means |
| --- | --- |
| `survey` | Whose build: `sex`, `age`, `stature` in metres and `weight` in kg, each from and to. The body takes the mean measures of the people in the US Army's survey who are like that. Fetch it once with `fetch_measures.py` |
| `like` | Whose body the search starts from, in shares. The model's zero is neither a man nor a woman, so give a woman's body for a woman |
| `shape` | Whose face, in shares that add up to 1: `all`, and if wanted `brow`, `eyes`, `nose`, `mouth`, `jaw`, `ears` on their own |
| `more` | Above 1 moves the face away from the plain mean of everybody used, which looks bland |
| `tone`, `shade` | Whose skin colour, in shares, and a factor for red, green and blue |
| `detail` | Whose brows, lips, pores and creases: the regions above and `crown` and `neck`. One person for each, or the features blur |
| `scalp`, `eyes`, `body` | Whose hair roots, irises, and skin below the neck |

It works because everybody shares one mesh and one texture layout: a point, or a
texel, is the same place on each of them. `tape.py` measures a body the way the
survey did. The width, height and length of the head, the distance of the eyes and
the girth of the neck are brought to the survey's too, or a heavy man's cheeks
would stay in a lean man's face. A capture lends its face after `seg_bare.py`,
`body.py`, `marks.py`, `body.py`, `marks.py KEY fine`, and
`run.sh KEY wrap skin face eyes rest`, with `body2.npz` copied to `body3.npz`.

Nobody stands straight in a scanner, and a game wants even people. So the face of a mixed
person is made alike on both sides in shape and broad tone (`even`, 1 unless given), and moles
and brows stay as they are. Every captured garment is straightened the same way after it is
fitted (`fit.evened`, `straight` 0 to 1 in a garment's settings): each point goes halfway to
its counterpart on the mirrored garment, edges to edges, and the folds stay. Against their own mirror
image the tops and trousers of `theo` lie within 4 to 12 mm (95 of 100 points), before it was 8 to 24. One hem
hung 38 mm lower on one side, now 9 at most. A garment that would have to move more than 10 cm is
left alone and says so.

`drape` in `NAME.json` ({"top": 0.012}) holds the captured clothes of heavier people
closer to somebody slim. `ATUM_ONLY=theo` limits `refit.py`, `sewn.py`, `wear.py` and
`library.py` to one body.

| | survey | theo | survey | zuri |
| --- | --- | --- | --- | --- |
| Height, cm | 184.4 | 183.7 | 167.9 | 167.9 |
| Weight, kg, body at 1 kg a litre | 73.4 | 73.6 | 64.5 | 64.6 |
| Chest, cm | 95.7 | 93.9 | 90.8 | **83.9** |
| Waist, cm | 80.8 | 79.6 | 81.1 | 83.0 |
| Hips, cm | 94.6 | 93.9 | 98.9 | 98.8 |
| Neck, cm, set afterwards | 37.0 | 37.0 | 32.4 | 32.4 |
| Crotch, height in cm | 90.2 | 86.6 | 81.5 | 80.4 |
| Wrist, cm | 17.4 | 16.5 | 15.6 | 15.5 |

Limits. This is an offline step, a game cannot ask for a new face while it runs. The
faces can only be as different as the people they come from, four so far. The body
has 20 numbers for its shape, so not every measure is reached: see the table. Hair
is still one of two styles, and motion one of two sets, so everybody in a set walks alike. A mixture may still resemble somebody it was made from,
and it is made from their scans, so the terms of the scans hold for it as well.

## Order

`run.sh KEY STEP ...` is the one way to run a step. Per person: `seg` or
`seg_him` (labels), `body`, `marks`, `body` again, `python marks.py KEY fine`,
copy `labels.npy` to `labels2.npy`, then `run.sh KEY` for the rest of the chain.
`KEY.json` holds what was read off the pictures.

For everybody, in this order: `refit.py` fits what our own people wore in their
captures to each body, `library.py fit` does the same for donors, `clips.py` puts the clips named in `clips.json` on the skeleton (45 seconds
for all), `seeclips.py` draws and measures them without Godot, `sewn.py` makes the
tank top and an older T-shirt, `wear.py` the glasses, cap, watch and bag, `library.py` writes the parts,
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

## A person out of pictures

`picture.sh NAME` makes a whole person from pictures drawn by a computer, so nobody is scanned and nothing on them is
anybody else's. Seven so far: `lead` (dark, swept), `grant` (fair, wavy), `bea` (tight curls), `nell` (long, highlighted), `mina` (sleek, parted), `imogen` (long waves, made from pictures with glasses on) and `cass` (a tail). `rory`, `vera` and `lucia` have only their first settings. The pictures and everything made
from them belong to the private data. Somebody has to say that they show no real person, and under which terms their maker allows a game: `$ATUM_HUMANS/pictures/README.md`.

| Picture, in `pictures/NAME/` | Shows |
| --- | --- |
| `suit` | Front, side and back in one row, in tight clothes, barefoot, arms off the body, plain ground, even light |
| `swim` | The same in swimwear. It stays on them as part of the skin, so nobody is ever bare |
| `face` | Front, three quarters and right side, as large as possible |
| `hairline` | Two rows of three: front with the hair moved aside, right side, left side; bowed head from above, nape, back from an angle. Without it a fringe hides where hair begins |
| `angles` | Two by two, of which the first is used: the left side |
| `hair` | In place of the last two for all but the hairline: left side, back from an angle, back, above |
| `../cast.json` | A sheet of design targets: height, girths and lengths by person, as `targets.py` reads them |

**One command does all of it:** `python make.py NAME PACK`. PACK is a folder or a zip with a `cast.json` (id, measures, which file shows what)
and the sheets. It files them, reads eyes, ear, kind of hair and the cut of the clothes off the pictures, fits, grows, sews a first set of clothes,
packs, draws, corrects the colour of the hair, and ends with `NAME/report.png` (the pictures beside the person) and one line for each measure: `fine`
or `LOOK`. Nothing is asked in between. It stops at the first step that fails, says why, and goes on with `make.py NAME from STEP`.

| It decides | From | In |
| --- | --- | --- |
| Whose body the fit begins at, eyes, head, ear | measures, profile | `draft.py` |
| Kind of hair, one of eight (short, ringlets, curly, loose, long, sleek, tied, braid), and its thirty numbers: how far it falls, waves, parting, side of the fringe, light roots, freckles | `face` | `style.py` |
| Whether anything is worn on the face, and the skin under a fringe | `face` against `hairline` and `angles` | `unworn.py` |
| Figure | `suit`, at every height | `features.py` | The finished face beside its picture, feature by feature in millimetres: eyes, brows, nose, lips, jaw. `make.py` runs it after the first drawing and lets lids that are drawn too far open rest lower (`lids.json`, `measures.lids`) |
| `figure.py` |
| Skinny, straight or flared, and the colours | `body` | `dress.py` |

The eight kinds of hair in `style.py` are what the first seven people ended with after days by eye. Somebody new gets the nearest and their own numbers in it.
What `NAME.json` says already is never changed, so a value set by hand stays; `look.json` in the person's folder likewise, for clothes of their own.
`picture.sh` runs the makers alone, without the decisions.

| Step | Does | On four people |
| --- | --- | --- |
| `picture.py NAME fit` | `body` moves the shape, lengths and posture of the body model until its outline lies on the three outlines and its girths are those of the sheet. `head` does it with 478 points of the face, the profile and the far cheek, then point by point. `whole` puts them together, ears and lids as pictured. Then `targets.py` measures, and a second round asks for what was off on top | Of 18 measures 17 of `bea`, 16 of `nell`, 11 of `grant` and 10 of `lead` within 0.5 cm, all within 1.1 but the necks of `grant` (2.3) and `lead` (1.4) and the weight. `supple.py` afterwards moves the resting body by up to 2.5 cm at ribs and arms so that joints bend rightly: `targets.py` prints both. Outlines 6 to 9 mm off, points of the face 1.5 |
| `shell` | A shell round the skull, blown up until it fills the hair in seven pictures, with the pictures on it. `hair.py` reads the strands off it | 1 to 3 mm at the outline. Three quarters of it seen |
| `groom.py NAME hairline` | Lays the close pictures over the known ones and traces how thick hair grows, place by place, on the skull | Alike by 0.82 to 0.96. Against points set by hand the line moved by 1 mm |
| `groom.py NAME grow` | Every lock starts at a root on the skull and rises to the outside of the hair, over a closed layer that lies on the skin at the hairline. Neighbours swing together | About 1,000 locks, 24,000 triangles, up to 46,000 for long hair and curls, 50 seconds, 1.8 GB |
| `picture.py NAME skin trunk` | Lays the pictures on head and body. What hair covers comes from the other half, roots from the hairline | A third to a half of the head seen |

| Tool | For anybody |
| --- | --- |
| `hairmask.py` | Where hair is in a picture, of any colour and curl. A small model says roughly where, colours say exactly |
| `targets.py NAME ID` | A tape measure for any body of the shared mesh against a sheet |
| `beside.py NAME drawn.png` | Colour of hair and skin in a drawn head beside its pictures, and the factor that is missing |
| `groom.same_view` | Where a close picture lies in another of the same view, by skin, ears, brows and eyes alone |

What a style is, stands under `groom`: `long`, `wave` (how far locks swing in metres, over which length, and 0 for a flat wave to 1 for a corkscrew), `hangs` for long hair (its locks run from the root over the head to the cut, as many at the bottom as over the top, and are laid beside the face as the pictures from the front and from three quarters show; `hanging`, `layered`, `before`, `forward`, `thick`), `streaks` for how much of its own hue each place keeps, `triangles`, `rows` of points along a lock (at
least four to a wave), `locks`, `line`, `single`, `fringe`, `broad`, `rise`, `fill`, `warm`. Tight curls are made another way: `ringlets` many short ones with some `turns` each, off a layer that is thick right behind the hairline (`ramp`). `parting` is two points where hair parts, front and crown. Under `picture`: `sheet`, `like` a person to start from, `hair` how high it stands,
`pupils`, `head`, `neck`, `crown` and `aim` are what `fit` found, `apart` names views in which the hair is worn differently, such as a nape with the hair pinned up: they serve the hairline only. `freckles` keeps the picture's own spots. `ear` and `scar` are boxes in `face`, `fringe` the side it falls to ("none" where no hair hangs over the brow, or the brow there is cut away with it), `reach` and `off` how far down and out long hair goes.

Limits: the pictures are not quite the same person each time, so no view fits perfectly. Pictures of a whole body drew the head a tenth too small: trust the picture of the face and the sheet. Pores are made up,
because the picture's own grain is curls and not skin. Read by eye: `ear`, `scar` and the parting. Jewellery is taken off the skin and has to be made as a thing of its own, which nobody has done yet. Long hair trails behind a moving head but goes through shoulders. The locks need a picture 4096 wide in the game too, 21 MB on the card.
`hairmask.py` puts the model right within a 64th of the picture's height, not further. Only `lead` has clothes that fit. Seen on a software renderer only, nothing is measured on a real graphics card.

## Clean clothes, cut and sewn here

Scanned clothes keep the wearer's posture, the light of the studio and torn edges. For a
game's everyday wardrobe these are cut from sewing patterns instead, sewn round
each body and drawn, so they are even, whole and take any dye:

| Garment | Slot |
| --- | --- |
| `crew`, a T-shirt | `top` |
| `oxford`, a shirt with collar, placket, buttons and pocket; `oxford_in` is the same tucked in | `top`, `under` |
| `bomber`, a jacket with zip, ribbed collar, cuffs and hem | `over` |
| `straight_jeans`, `slim_chinos` | `legs` |
| `plimsoll`, plain trainers from a published model | `feet` |

| Step | Does |
| --- | --- |
| `fitting.py [NAME]` | Takes the thirty measures a tailor would, off each body |
| `patterns.py [GARMENT]` | GarmentCode cuts the panels to them. One mesh for all bodies: the first in `wardrobe.json` is filled with triangles, which are carried onto everybody's own panels, so one picture fits all. Seconds |
| `drape.py GARMENT [NAME]` | Sews the panels round the body drawn in on its bones, lets the body fill it, and hangs it. Checks that every limb is in its sleeve or leg and starts again wider if not. 45 to 150 seconds for each on one core |
| `fetch_cloth.py` | Fetches the pictures of real cloth. Once |
| `fabric.py [GARMENT]` | Lays the photographed cloth on the flat pattern at its own scale and draws seams, stitches, buttons and pockets on it, in centimetres, some 30 texels to one |
| `shoes.py` | Scales the trainers to length and breadth of each foot |

`wardrobe.json` holds the cut (GarmentCode's own names), the cloth, how it hangs, the
collar and the colour. A new garment of a kind GarmentCode knows is an entry there, one in
`library.json` with `"from": "hung"`, and a few lines in `fabric.py` for its details.

GarmentCode wants an older numpy, so `patterns.py` runs in an environment of its own:

```sh
git clone https://github.com/maria-korosteleva/GarmentCode && git -C GarmentCode checkout 3b3c23cff7fb541238da3bfa3dbe8263ab8a97eb
python3 -m venv gc && gc/bin/pip install pygarment==2.0.2 'numpy<2'
GARMENTCODE=$PWD/GarmentCode gc/bin/python patterns.py
```

Considered and not used: GarmentCode's own simulator, a fork of Warp that wants an NVIDIA
card; NeDO, see [HANDOFF.md](HANDOFF.md); clothes of MakeHuman, whose cut is plain to see.
The solver here is some sixty lines on [Warp](https://github.com/NVIDIA/warp) (Apache 2.0),
which runs on any processor. It does not see cloth touching cloth. The collar is
stiff and laid, not hung. `tests/people_clothes.py` sews a skirt round an invented post.

### Built as in the pictures

`targets.py` holds a body to the girths of the sheet, `build.py NAME` to the pictures: how broad across the shoulders at each height, how thick
neck, upper arms, forearms, wrists and calves, in the same pose and through the same camera. Look at both. A body can meet every girth and still
look slight, because a sheet says nothing about the shoulders or the forearms.
Where they disagree the pictures win: put what they show under `picture.instead` in NAME.json (`ipd_mm`, `head_cm`, `biceps_cm`, `forearm_cm`,
`shoulder_joints_cm` and so on. The neck is made broader by `neck`, a factor), let the pictures weigh more with `views` [3, 5, 3] and run `picture.py NAME fit` again.
Lengths are held to the sheet (`lengths`, 1.5), girths loosely (`sheet_weight`, .3): asked for all nine tapes at once the body model meets them with a shape that nobody has.
A body whose girths are right can still lean and have a belly: the lines from the side say so. Not measured: anything below loose hair.

### Hair that is combed, tied or under glasses

| Tool | Does |
| --- | --- |
| `tress.py` | Loose long hair, lock by lock: bends without corners, lies on temple and shoulder, ends in tufts. With `hangs` |
| `figure.py` | The figure of the pictures on the fitted body: outline read at every height from three sides, trunk and thighs moved to it, what stands out most moves most. `fit` ends with it; `figure` 0 leaves it out; `figure.py NAME off` takes it back. Needs a body whose posture is right: a leaning back is not straightened but bent |
| `make.py` | A pack in, a dressed person and a report out |
| `style.py`, `dress.py`, `report.py` | What it decides about hair and clothes, and what it says at the end |
| `neutral.py` | The body everybody begins from: the open body model with its mean shape, standing as our own people do on average. Needed once, before the first `fit` |
| `bearing.py` | How somebody holds themselves, off the picture of their whole body. `fit` ends with it. Where no face is found in that picture, how far a neck leans is half a guess |
| `seen.py` | What is read off a picture or a skin with numbers alone. Kept apart from `picture.py`, which needs PyTorch, so that it is tested everywhere |
| `proof.py`, `godot/stance.gd` | What has to hold of everybody who is finished, measured on the body, on the drawing and, for how they hold themselves, in the engine after every correction. `make.py` ends with it and stops when a rule is broken or could not be measured. `debts.json` holds faults that are known and accepted by hand (`python proof.py NAME accept`): they may not get worse. `LEDGER` names each fault that was ever found and what guards it. These are checks of the people that were made, not a proof about those to come |
| `ear.py` | An ear put where the profile has it: it travels round the head and takes the skin along. Up to 36 mm tried |
| `combed.py` | Sleek hair from a parting (`parted`), behind the ears (`tucked`), before and behind the shoulders (`shoulders`), and hair tied to a tail with its band, strands and wisps (`tail`) |
| `unworn.py` | Finds glasses in a picture of a face, takes them off and fills in the skin from pictures without them |
| `quick.py` | Head and hair in seconds, without the engine. Good for shape, not for colour |

Limits: locks are ribbons and look it up close, hairlines are harder than real ones, a trace of the glasses stays under the eyes, and a tail
comes apart in fast motion, because `person.gdshaderinc` keeps all hair from moving against its own surface.
The ear is found twice, by `draft.py` for a new pack and by `picture.py` when no box is given: these should become one.

### Clothes out of a picture

A person is one shape, a garment has to go round many and come off, so a picture is not turned into cloth. It is the measure a
sewn garment is held against.

1. `python outfit.py NAME` finds how the known body stands in `pictures/NAME/body.png` (dressed, from the front, the side and
   the back), tells top, legs and shoes apart by colour, and prints hems, sleeves and widths in centimetres.
2. Put the cut into `wardrobe.json`. Beside GarmentCode's own names there are `neck`, `tail`, `knee` (`narrow` and `hem`, shares of the width as cut: skinny .8 and .7, flared .74 and 1.12), `open`, `turnup` and `finish`, all in
   centimetres, `for` (made for these people only) and `shoe` (what the legs fall over). `finish` says where buttons, pocket,
   yoke and pleat sit: read them off the picture.
3. `patterns.py`, `drape.py`, then `python outfit.py NAME top=GARMENT legs=GARMENT`: the hung garment in the pose of the picture,
   measured the same way, side by side, with both outlines in `work/outfit.png`. Change the cut by the difference and repeat.
4. `python cobbler.py NAME AS` makes the shoes out of the same three views: outline from the side, breadth from the front and
   the back, colour from all three. `shoes` in NAME.json says what is read by eye.

Limits: a sheet 1024 pixels high holds 5 pixels to a centimetre, enough for a cut, not for a weave or a stitch. The body fitted
into the clothes is off by some 8 mm, and heels lengthen its legs. Cloth does not feel other cloth. A turned-up sleeve or leg is laid,
not hung. Laces are colour, not shape.

What is real in them and what is not:

| Part | From |
| --- | --- |
| Cut of the panels | GarmentCode's programs, on measures taken off each body |
| Width and length on a man of size M | Published sizes of garments, see below |
| Threads, streaks, colour of denim's threads | Photographs, evened out so that no light and no repeat shows. The height of the weave was worked out from the photograph by its makers, except the plain weave, which is a scan |
| Scale of denim | Its 463 warp threads counted in the picture, against 55 to 64 to the inch for [14 ounce denim](https://cottonworks.com/learning-hub/denim/denim-basics/) |
| Scale of the other cloths, the knit as the jacket's shell | **Stand-ins**, estimated |
| Seams, stitches, buttons, zip, pockets, where jeans are worn pale, all colours | **Stand-ins**, drawn from memory at usual sizes |

| On `theo`, cm | Cut here | Published for M or 32 |
| --- | --- | --- |
| T-shirt round the chest, length | 99, 71 | 100 to 104, [70](https://asos.com/discover/size-charts/men/tshirts-polo-shirts) to [75](https://shop.mq.edu.au/products/jay-t-shirt) |
| Shirt round the chest, length | 112, 75 | [109, 76](https://bonobos.com/products/stretch-oxford-shirt-white) to [117, 80](https://www.ralphlauren.co.uk/en/classic-fit-oxford-shirt-100049313.html) |
| Bomber round the chest, length | 115, 76 with its band | up to [134, 67](https://www.rothco.com/upload/dealertools/Size%20Charts/MA1_Flight_Jacket_Size_Chart.pdf). Longer here so that a T-shirt does not show below it |
| Jeans round the hem | 43 | 39 to [44](https://www.shopbop.com/90s-relaxed-straight-leg-jeans/vp/v=1/1550937839.htm), 41 for [Levi's 514](https://www.levi.com/NL/en/p/005141286) |
| Chinos round the hem | 37 | no published size found |

`looks` in `library.json` are whole descriptions the library brings along. `man` is `theo` in
the clean clothes: who comes when a game asks for a man and names nobody.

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
