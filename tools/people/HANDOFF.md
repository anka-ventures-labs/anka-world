# Handoff: people for atum-world

Written 23 December 2026 for someone with this repository and a copy of the
data folder, and nothing else. Branch `feat/photo-humans`. No pull request yet.
Delete this file in the pull request that finishes the work.

## Start here in a cloud session

The session needs two repositories: this one, and the private
`anka-ventures-labs/atum-world-assets`, which **is** the data folder.

```sh
git -C atum-world fetch origin && git -C atum-world switch feat/photo-humans
git clone https://github.com/anka-ventures-labs/atum-world-assets ~/humans   # 0.7 GB
export ATUM_HUMANS=~/humans
sh ~/humans/fetch.sh          # body model, 0.7 GB, checked against its SHA-256
sh ~/humans/fetch.sh scans    # original scans, only to redo skin, cloth or hair
```

Then follow "Setting up" and "Linux without a GPU" below. Godot for Linux with
its hash is in `.github/workflows/native.yml` on main. The network must allow
github.com and its release downloads, huggingface.co and the CDN it redirects to,
pypi.org, files.pythonhosted.org and download.pytorch.org.

- **Push results before the session ends.** Code goes here. Anything made from a
  scan, pictures included, goes to `atum-world-assets` and nowhere else.
- First find out whether a picture can be drawn at all (lavapipe under
  `xvfb-run`). If not, do tools, engine and headless tests there, and leave
  every "looks right" for a machine with a GPU.
- `origin/main` has moved on since this branch began (weapons, cars, recorded
  sound, walking, measuring, a starter). Merge it early and rerun `tests/run.sh`.
  Tried on 23 December: only `CHANGELOG.md` and `tests/run.sh` conflict, both
  because each side added lines. Keep both sides.
- `library/game` was packed with Godot 4.8; the workflow on main uses 4.7.2. Use
  4.8 for this work, or pack again if an older engine refuses the files.

## Open besides the slices

- **Owner's rule for finishing:** one independent review of the whole batch by a
  different model family than the builder (Codex Astra; Claude built this), which
  also fixes what it finds. Then one pull request, checks green on its exact head.
- **Likeness:** somebody must write to Digital Reality Lab. Not sent.
- **The man:** the dataset has no young, dark-haired, fair-skinned man. He is a
  50-year-old with his hair made dark, until a closer capture is found or shot.
- **MetaHuman is retired** by the owner (23 December 2026). Wanderlust still says
  otherwise in `art/metahuman/README.md` and `HANDOFF.md`. Needs its own small
  change there.

## What the owner asked for

> "Basically, what we want is a human asset system - customizable at least for
> clothing, hair, accessories etc. we also want different poses - sitting,
> running, jumping, holding and drinking a coffee, driving a car with hands on
> the wheel etc. (look at wanderlust for all the different things that a
> character does). We don't just want a pretty 3D picture - we want a full range
> human asset to use in your atum-world-based games."

These people replace the Microsoft Rocketbox avatars in Wanderlust (a road trip)
and Mirasa (walkable homes). The owner says those "belong in old video games 10
years ago". The first two should be close to Wanderlust's defaults:

- `pf`: woman, East Asian face, black hair, tank top, blue jeans.
- `pm`: man, dark hair, blue blazer, white shirt, beige trousers.

Rules that still apply:

- The repository is public. Nothing derived from a scan of a person goes in it:
  no photographs, textures, meshes or pictures of them.
- Fit to captured people and captured motion. Never author body shape or posture
  by eye; an earlier hand-made character was rejected as "awkward and ugly".
- Remove maker's marks. Do not modify either game.
- Not allowed: BONES-SEED, LAFAN1, SMPL-X, MetaHuman, anything non-commercial.
- Written confirmation from Digital Reality Lab that the releases cover an
  altered likeness in a game is needed before anything ships. Not obtained.

## State of the eight slices

"Seen" means a picture was looked at. The names are files in `shots/` in the
data folder. The two bodies are `mara` (`HSR0028-058`) and `owen`
(`HSR0040-037`).

| # | Slice | State | Evidence and gaps |
| --- | --- | --- | --- |
| 1 | Shared rest pose, part format | **Works** | Against MHR's own posing: owen median 0.83 mm, worst 15.2; mara 0.88, worst 23.1 (plain skinning has no pose correctives) |
| 2 | Swap proof | **Works in rest, walk and sit**, with faults | `swap.png`, `swap_walk.png`, `swap_walk_back.png`, `swap_sit.png`, `swap_him_sit.png`. No skin through cloth seen. The sweater has a dark hole behind her arm in the walk |
| 3 | Hair swap, colour, his dark hair | **Works, close up not good enough** | `h_her_both.png`, `h_him_both.png`, `hair_swap_her.png`, `hair_swap_him.png`. Not seen in motion, except mara's long hair in the actions |
| 4 | Wardrobe | **Partly** | Colour, glasses, watch and bag work. Tank top, T-shirt and cap have clear faults. Standing only: `k1.png`, `k2.png`. No blazer or shirt for him |
| 5 | Actions | **Partly** | See the next table |
| 6 | Runtime API | **Partly** | `people.gd`, `actor.gd`, `props.gd`, README section. Never bound to a real environment field or room, never used in a game |
| 7 | Cost | **Not started** beyond triangle budgets and distance levels | Close version never packed. No frame time measured |
| 8 | Integration note | **Not started** | Facts collected below |

### Actions

The contact numbers from real bodies are from `touch.gd`, **run before the last
changes** to the thumb, seat slide, hands on thighs, walk direction and
boarding. Run it again before you quote them. The test numbers on made bodies
are current.

| Action | State | Seen |
| --- | --- | --- |
| Drive, wheel at 0 and ±0.75 rad, feet on pedals | Works | `a_drive.png`, `a_drive_in.png` |
| Sip standing and while driving | Works | `a_sip.png`, `l_dsip.png` |
| Sit, hands on thighs | Works | `a_sit.png`, `a_sit_f.png`. One of her hands hangs beside the chair |
| Pick up, put down | Works | `l_pick.png` (her), `l_put.png` (him) |
| Board, leave | Works in one run each | `l_board.png`, `l_leave.png`, both her. The male clip is used for both sets |
| Window: DriveLift, Sill, Reach, Lean | Partly | `l_window.png`. The body leans, but the blouse slides off the shoulder |
| Idle, Walk | Works | Several |
| Run, jump (gather, tuck, landing) | Clips play | `act_run.png`, `act_jump.png`, from before later changes |
| Serve | Only `reach`, `pick_up` and `put_down` exist | No |
| Sit down, rise, sit-and-sip | Coded; contacts of the seated sip measured | No |
| TurnLeft, TurnRight, Door, carrying while walking or running | Clips and code exist | **Never looked at** |
| Blink, gaze, nod, expressions | Gaze is tested on made bodies | **Never looked at on the real ones** |

No videos were made. Everything above was judged from still frames.

## Tests

```sh
ATUM_HUMANS_PYTHON=$H/work/m/bin/python tests/run.sh
```

Exit 0, everything passed, on macOS with Godot 4.8, including `ANKA ACTOR OK` and
`PEOPLE TOOLS OK`. Without a Python that has libigl the people tools are skipped,
not failed. Passing says nothing about looks: no test covers the hem, the cap or
any picture. The boarding limit of 40 mm is loose.

## Measurements

`tests/anka_actor.gd`, two made bodies, worst in mm: soles on the floor 0.0, palm
on the wheel 1.0, fingers on the wheel 5.3, pedal 0.0, seat 0.0, palm on the cup
1.8, fingers on the cup 2.7, rim to lips 0.0, foot slip per frame 0.0, set down
0.0, boarding start 0.0, **boarding end 35.5** (the test allows 40).

`touch.gd` on the real bodies, mm, negative is inside:

| | mara | owen |
| --- | --- | --- |
| Palm on the wheel, ±0.75 rad | -0.5 to 0.8 | **3.1 to 4.1** |
| Fingers | -1.2 to 1.9 | -3.0 to 4.3 |
| Thumb | **-1.4 to -10.1** | 4.4 to 6.8 |
| Pedals | 0.2 | 0.0 |
| Car seat, chair (cloth folds in) | -9.7, -14.6 | -4.5, -10.4 |
| Cup: palm, fingers | 1.2, -1.4 to 4.4 | 3.0, -2.1 to 6.5 |
| Rim to lips, cup to face | 0.0, 0.7 to 1.2 | 0.0, -0.3 to -0.2 |
| Walk, deepest sole | -16.8 | 0.4 |
| Run, deepest sole | -6.1 | -5.5 |
| Walk, slip over a cycle | 109 and 60 | 6 and 0 |

Wanderlust's own tolerances are 12 mm on the wheel, 1 mm palm, 3 mm finger pads
and 1 mm into a slab. Thumbs and owen's palm fail them. Her walk slip was one
frame at release; in stance it was at most 0.6 mm a frame. Fixes for her sole,
the thumb cost and his hands (41 mm inside his thighs) came after this run.

`sewn.py`: at most 0.3 mm of cloth inside the skin at rest.

Game version, triangles before covered ones are left out: head 5,504, body
12,902, eyes 700, lashes 600, blouse 4,036, sweater 8,031, jeans about 5,540,
shoes about 5,050, tank 3,276, T-shirt 4,878, bag 1,920. Hair: long cap 5,000 and
ribbons 8,858; short cap 9,000 and ribbons 2,688 to 3,552. The short ribbons are
over budget and get simplified, which harms their look.

## Known faults

**Wardrobe, seen in the last pictures**

- Tank top and T-shirt end in a torn zigzag above the jeans, with skin showing
  in the gap. This is the next step, below.
- T-shirt neckline stands off the shoulders in two points. A thin grey line runs
  parallel to the neck binding.
- Tank straps have dark specks at the shoulder, and its armhole shows a slit
  from the side.
- Her shoulders and upper arms look too strong in the tank top. The body was
  fitted under a loose blouse, so this is a guess of the fit, not a measurement.
- Cap: his hair stands out behind and above it. From the front the peak hangs
  down in the middle over the glasses. It should curve down at the sides.
- Bag: the strap sinks into the sweater on the chest, and her hand and sleeve go
  into the bag.
- The watch sits over the sleeve. The T-shirt was cut to be tucked in, there is
  no version worn out.
- Dyed garments keep pale blotches from the captured light, clear on the red
  sweater.

**Captured garments**

- Blouse: dark patches under the arms, dark holes on the cuffs, no stripes on
  the back, colour partly guessed. It slides off the shoulder when she leans.
- Sweater: dark hole under the arm at the back, cracked pattern on the shoulder.

**Hair**

- His: pale swirling highlights, jagged edge, blocky from behind.
- Hers: flat brown under thin ribbons at the temple, a few stray wisps.
- Neither swings.

**Body and motion**

- Joints pinch, because MHR's pose correctives are not used.
- He is about 50. Only his hair was made darker.
- On the seat, boarding ends up to 35.5 mm from where driving starts.

## Decisions, and why

- **MHR's neutral A-pose is the rest pose, with every bone unturned.** One clip
  is then one rotation per bone and holds for everybody. Only hips travel is
  scaled, through `Skeleton3D.motion_scale`.
- **127 joints fold into 75 bones**, named as `SkeletonProfileHumanoid` where it
  has a name.
- **Garments say which skin they hide by vertex number** of the shared mesh.
- **Garments are rebuilt**, not cut out of the scan: opened in the rest pose,
  screened Poisson, hems cut by smooth curves.
- **Tight knitwear is sewn on the body mesh** (`sewn.py`), because no scan shows
  bare arms and shoulders.
- **Contacts are solved after the clip**, in one `SkeletonModifier3D`, in a fixed
  order: seat or boarding, lean, feet, hips, back and neck, sip, head, hands,
  twists, eyes. `TwoBoneIK3D` keeps the twist it finds and knows no palm.
- **Fingers close until their own skin points touch**, found once per body, hand
  and radius, then kept.
- **Drivers under 1.76 m slide the seat forward** by up to 9 cm.
- **Rocketbox clips** (MIT) for everything but jumps; CMU for jumps.
- Python writes plain `.part` files and Godot packs them, so distance levels come
  from Godot's own `ImporterMesh`.

## Tried and dropped

- Binding each person in the pose they were captured in: nothing could be swapped.
- Letting the scan's sleeves keep their layers: arms fused to the chest.
- Long smooth ribbons for short hair: looked like shards. Pieces of 3.5 to 5.5 cm
  are better, still not good.
- Hair cap from the scan alone: a hole on the crown. The unseen top is now filled
  from the skull.
- Reading the palm depth from a bone offset: 18.8 mm wrong on him. It now comes
  from the farthest skin of the palm.
- Her own sitting-into-a-car clip: bent into the wheel. Both use the male one.
- The first tank and T-shirt pattern: hidden skin reached past the cloth and left
  holes, square neckline, moiré in the knit.

## Traps

- GDScript lambdas copy plain values. Box what must change (`bar[0]`).
- MHR zips carry 1980 dates. Files vanished from a cache folder. `touch` them.
- Freeing the scale in `body.py` collapses the fit to a dot with a tiny error.
- The scan can be turned against its cameras, about 24 degrees in one capture.
- Hair must be masked out before `wrap.py`.
- Rocketbox avatar `f03.glb` is used as the bind pose for the male clips too.
- `bake.py` opens an OpenGL context on import, and `rest`, `cloth`, `hair`,
  `cards`, `refit`, `clips`, `sewn` and `library` all import it or `gl.py`.
- `library.py bodies` reads `library/raw/clip.f.Sit.part`. Run `clips.py` first.
- `library.json` and the list in `refit.py` both name the captures.
- `limbs.py`, `eyes.py` and others save progress pictures under the same names
  (`o1.png`, `o2.png`) in `work/`, so look before you run the next one.
- After `sewn.py` run `library.py garments textures` and pack again, or the
  old cloth stays.
- `seg.py` holds her capture's name and thresholds. `seg_him.py` holds his. A new
  person needs new labels.

## Setting up

`$H` is the data folder (`$ATUM_HUMANS`), `$R` this repository.

| Tool | Version used |
| --- | --- |
| Godot | 4.8.stable.official.6b1d9928d. Older addon tests were first passed on 4.7.2 |
| Python | 3.12.12, packages in `requirements.txt` |
| uv | any recent |

```sh
export ATUM_HUMANS=$H GODOT=godot
uv venv --python 3.12 $H/work/m
uv pip install --python $H/work/m/bin/python -r $R/tools/people/requirements.txt
mkdir -p $H/work/stage
cp -R $R/tools/people/stage/. $H/work/stage/
ln -sfn $R/addons $H/work/stage/addons
```

The Mac's `work/m` does not run on Linux. Make a new one. On Linux add
`--torch-backend cpu` to the install, or it pulls several GB of CUDA. The list
pins both `opencv-contrib-python` (from mediapipe) and `opencv-python-headless`.
They write the same `cv2`; the first needs `libGL.so.1`.

## From a raw scan to a person in Godot

The commands were run one by one over a day, not in one go. The order comes from
what each step reads. `body.py` and `marks.py` were not rerun after the repo
became the source.

```sh
P="$H/work/m/bin/python -W ignore"; T=$R/tools/people
K=HSR0028-058            # or HSR0040-037

# one person. Unpack the LOD0 zip into $H/$K, make color8k.jpg (see below),
# write $T/$K.json from the pictures
$P $T/seg.py             # hers. For him: $P $T/seg_him.py HSR0040-037
$P $T/body.py $K
$P $T/marks.py $K
$P $T/body.py $K
$P $T/marks.py $K fine
cp $H/$K/labels.npy $H/$K/labels2.npy     # hands.py reads it before relabel
$T/run.sh $K             # hands wrap relabel skin face limbs eyes rest cloth hair cards

# everybody. clips.py needs motion/raw, see below
$P $T/refit.py
$P $T/clips.py
$P $T/sewn.py
$P $T/library.py         # bodies garments hair textures

cd $H/work/stage
$GODOT --headless --path . --script $T/godot/pack.gd -- $H/library game
$GODOT --headless --path . --script $T/godot/pack.gd -- $H/library close     # never run

# look and measure
$GODOT --path . --audio-driver Dummy --script $T/godot/stage.gd -- \
  $H/library game $T/stage/sheets/tank.json $H/shots
$GODOT --headless --path . --script $T/godot/touch.gd -- $H/library game mara owen
```

`limbs.py` imports `skin.py`, so it bakes the head again and takes as long.

**Two files no current step writes:**

- `KEY/color8k.jpg`, read by the labels, `marks.py` and `hands.py`. It is the
  scan's diffuse PNG made smaller with Pillow: RGB, 8192 x 8192, Lanczos, JPEG
  quality 93.
- `HSR0028-058/out/lash_albedo.png`, the lashes of everybody. Only the retired
  `export.py` wrote it (near line 62). Keep the copy in the data folder, or move
  those lines into `library.py`.

`data/mhr_eyes.npz` comes with the data folder. It was made once with
`caps.py 28 2` in an older layout; today its second argument is a capture key.
Pack one part with its name at the end: `... game tank tee`.

Clips from FBX, only if `motion/raw` is lost:
`$GODOT --headless --path $H/work/stage --script $T/godot/clips.gd -- FBX_DIR $H/motion/raw`.

### What needs what

| Step | Needs |
| --- | --- |
| `fit.py`, `rig.py`, `trimath.py`, `tests/people_tools.py` | CPU only |
| `body.py`, `hands.py`, `rest.py`, `wrap.py` | PyTorch on the CPU; an OpenGL context for their pictures |
| `skin`, `face`, `limbs`, `eyes`, `cloth`, `hair`, `cards`, `refit`, `clips`, `sewn`, `library` | OpenGL 3.3 context (moderngl); some only because they import `bake.py` |
| `marks.py`, `hands.py` | mediapipe, models in `work/data` |
| `clips.gd`, `pack.gd`, `touch.gd`, `tests/run.sh` | Godot `--headless`, no GPU |
| `stage.gd`, any picture | Godot with Vulkan (Forward+). `--headless` draws nothing |

### Linux without a GPU: things to try

None of this has been tried.

1. Packages: `libegl1 libgl1 libgles2 libglx-mesa0 mesa-vulkan-drivers
   libosmesa6 xvfb libglib2.0-0` (Debian and Ubuntu names).
2. moderngl: change `gl.py` line 4 to
   `moderngl.create_standalone_context(backend='egl')` and set
   `LIBGL_ALWAYS_SOFTWARE=1` (Mesa llvmpipe). If EGL fails, leave the line as it
   is and use `xvfb-run -a -s "-screen 0 1280x720x24"`. OSMesa is the last resort.
   `anisotropy` and float render targets should work on llvmpipe. `hair.py` uses
   an 8,192-pixel texture.
3. Godot pictures: `xvfb-run -a godot --path . --audio-driver Dummy ...` with
   lavapipe, chosen by `VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json`
   (some systems call the file `lvp_icd.x86_64.json`). Slow, so use small sheets
   and raise `wait` only if needed. `--rendering-method gl_compatibility` is a
   fallback for shape and pose, not for skin, hair or colour.
4. Do not measure frame time there. Slice 7 needs a real GPU.

### Mac-only things to change

- `work/stage/addons` is a link to a folder on the Mac. Make it again.
- `work/build.sh`, `touch.sh`, `tile.py`, `chain.sh` and `h.py` hold absolute Mac
  paths. They only wrap the commands above. Do not port them.
- `stage/shot.sh` names `/opt/homebrew/bin/godot` and belongs to the older route,
  with `shot.gd` and `stage/a/`.

## Where the data came from

`fetch.sh` in the data folder downloads the MHR model and the scans. Everything
else is already in that repository, or was downloaded by hand from here. Check with `shasum -a 256`.

| File in `$H` | URL | Licence | SHA-256 |
| --- | --- | --- | --- |
| `work/mhr/assets/lod1.npz` | https://github.com/facebookresearch/MHR/releases/download/v1.2.2/mhr-assets-v1-lod1.zip | Apache 2.0 | `c49cbd7cb05938c9c650b8f52a267769b23eb3a901c4eba272a66336eedebef4` |
| `work/mhr/assets/rig.npz` | .../v1.2.2/mhr-assets-v1-common.zip | Apache 2.0 | `58edb549bda280c0f42a991b5d7f623cf5193c95afc524b252bf0c546de276b7` |
| `HSR0028-058/*_LOD0.obj` | https://huggingface.co/datasets/digitalrealitylab/HSRD-100/resolve/main/data/HSR0028/HSR0028-Body-058/scans/HSR0028-Body-058-Scan-LOD0.zip | CC BY 4.0, Digital Reality Lab | `1bf0419e615f2886547b1c9a6b19374ab25fd86e879c02718c316cac1cd23c23` |
| `HSR0028-058/*_diffuse.png` | same zip | same | `933a6e8c512cc1dcaea4d532f99fbcd1986cf8b36f78b16cc2bc794a3af7ec86` |
| `HSR0040-037/*_LOD0.obj` | .../data/HSR0040/HSR0040-Body-037/scans/HSR0040-Body-037-Scan-LOD0.zip | same | `ac8bfd06222a6807036cafa1ea775cb74c67be4460355cda8234f871353c2a41` |
| `HSR0040-037/*_diffuse.png` | same zip | same | `5b0563d555004cf6d5a2988afec37d5b505f8d8e9c0e3d0fb50914e6e2416032` |
| `*/*-Square.jpg`, `*_metadata.json` | beside each capture in the same dataset | same | not needed by any script |
| `work/data/face.task` | https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task | Apache 2.0 | `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff` |
| `work/data/hand.task` | https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task | Apache 2.0 | `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1` |
| `motion/cmu/16_01.bvh` | https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/016/16_01.bvh | CMU, free for any use | `f989be024ec2b26099300707e182c0b96c22fdf7843757f0ba36e75a475c309c` |
| `motion/cmu/16_03.bvh` | .../016/16_03.bvh, unused | same | `6cab2d9485e5c449670bbbf7fdd184b6eabf5cc461ef766811b3d4bd89ae3a25` |
| `motion/cmu/16_05.bvh` | .../016/16_05.bvh | same | `a68f6c5e0db8ac7d5c6e7097fc4cb643a8204e0cce45fb66135eba168b518864` |
| `motion/cmu/16_06.bvh` | .../016/16_06.bvh, unused | same | `21a97c7ec3336f381bfa829efa856a08a5944abac74ecff63140388f047c9a40` |
| `motion/Neutral_ID.bvh` | https://zenodo.org/records/8127870, `100STYLE.zip` | CC BY 4.0, older route only | `71aead2e3246bdb47a5b839cb3e60e0574e9a1a046c071cc147e2922a35f259f` |
| `motion/Neutral_FW.bvh` | same zip | same | `2f28800baa299547c42c257d1c926172542a1e69b46a3d3e6aa0aded0e9b40f6` |
| `motion/avatar/rocketbox.glb`, `work/stage/pf/f03.glb` | Wanderlust repository, `src/assets/rocketbox/f03.glb` | MIT, Microsoft Rocketbox | `1c0a9fc8eb72e0229af30d17d8cd02fcccc3039e54b5fb3225b7bf3da8c264ac` |
| `work/stage/pf/m07.glb` | same, `m07.glb` | MIT | `359f0b82a053fd0172d3dde798096666c2b75183aeb8db075359a2dcbab1ee8b` |
| `work/rb/src/f003_*.tga` | https://media.githubusercontent.com/media/microsoft/Microsoft-Rocketbox/0943055db6ec570bcef9f2c8b41c9e5467c808f9/Assets/Avatars/Adults/Female_Adult_03/Textures/ | MIT | comparison only |

`motion/raw/*.bin` and `.json` were read from Rocketbox FBX files (MIT) and the
FBX files deleted. They are at
`https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/0943055db6ec570bcef9f2c8b41c9e5467c808f9/Assets/Animations/all_animations_max_motextr_GROUP/NAME.max.fbx`.
For each of `f` and `m`:

- GROUP `static`: `idle_neutral_01`, `sit_chair_idle_neutral_01`,
  `sit_table_idle_neutral_01`, `drink_drinking`, `drink_idle`,
  `try_door_outwards`
- GROUP `xy`: `walk_neutral_01`, `run_neutral_01`
- GROUP `xyz`: `sit_down_chair_01`, `sit_stand_up_chair_01`, `turn_left_90`,
  `turn_right_90`, `sit_down_table_right`, `sit_stand_up_table_left`

NAME is `f_` or `m_` and then the name above.

## Facts for the integration note

Not checked in either game.

- Strides at stature 1 (hips at 0.870 m): walk 1.422 m (`f`) and 1.185 m (`m`),
  run 2.070 m and 2.062 m. `actor.stride()` scales them. Natural speeds 1.185 and
  0.988 m/s, 2.70 and 2.81 m/s.
- mara is 1.648 m tall with hips at 0.870 m; owen 1.825 m and 0.986 m, bare feet.
- Clips in each set: Idle, Walk, Run, Sit, Seat, SitDown, Rise, Drink, TurnLeft,
  TurnRight, Door, BoardIn, BoardOut, Jump, Leap.
- Wanderlust's `godot/malibu/people.gd` uses names these do not have: IdleSip,
  SitSip, Serve, Pickup, Drive, DriveSip, DriveLift, DriveSill, DriveReach,
  DriveLean. Here they are `sip()`, `pick_up()`, `put_down()`, `drive()`,
  `reach()` and `lean`.
- Its car: wheel centre (-0.398, 1.031, -0.392), radius 0.18, section 0.0195, tilt
  -0.29. (`props.gd` uses 0.0185.) Hands at π - 0.273 and 0.273, turning ±0.75.
  Pedal soles (-0.539, 0.32, -0.47) and (-0.251, 0.32, -0.47). Sill x -0.9 to
  -0.66, top 0.385. Window ledge about (-0.881, 1.06, -0.255). Door pivot
  (-0.933, 0.54, -0.951), opening -1.14, pull (-0.782, 0.88, 0.046).
- An actor faces +Z and the car faces -Z.
- It drives its materials with `anka_windows`, `cabin`, `cabin_sky` and
  `cabin_fill`, and writes the crouch and tuck of a jump by hand.
  `actor.materials()` and `leap()` should replace both. Unproven.

## The exact next step

**Fix the torn hem of the tank top and T-shirt.**

`people.gd` leaves out the made-up cloth above the jeans' waistband when no `top`
is worn (`about.extra`). The jeans still hide everything under that cloth,
through `cover` and `rim`. So the top is cut where no denim is drawn. This is
the likely cause from reading the code, not yet proven.

1. In `library.py`, for the slot `legs`, also store `cover` and `rim` counted
   without the triangles marked `extra`.
2. In `people.gd`, use that pair for the skin and for `under` when `extra` is
   left out.
3. Run `library.py garments`, pack `garment`, and photograph
   `stage/sheets/tank.json`. Look at the waist from all sides, then in Walk and
   Sit.
4. Add the case to `tests/anka_actor.gd`: an under-shirt must reach below the
   drawn edge of the waistband.

## Then, in this order

1. Slice 4: cap (hair outside it, peak), necklines and armholes, bag strap over
   the top and hand outside the bag, watch under or on the sleeve, blotches in
   dyed cloth. Measure her shoulders against bare-armed captures of the same
   person if the dataset has one.
2. Slice 5: run `touch.gd` for both bodies again. Look at everything marked never
   looked at, for both bodies. Bring the thumbs and owen's palm within
   tolerance. Fix the hand beside the chair. Add Serve. Make short videos.
3. Slice 3: highlights and edge of his hair, her temple, budget of short ribbons.
4. Slice 2: dark holes in blouse and sweater.
5. Slice 6: bind `materials()` to a real environment field and room light, in one
   outdoor and one indoor scene.
6. Slice 7, on a real GPU: pack and view the close version, frame time at 1280 x
   720 against `work/stage/pf/f03.glb` and `m07.glb`, aim for 20,000 to 40,000
   triangles.
7. Slice 8: write the note for both games.
8. A blazer, shirt and beige trousers for him, which needs another capture.
