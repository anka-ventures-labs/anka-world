# Handoff: people seen close

State on 24 December 2026, for whoever takes over. The addon's
[README](../../addons/anka_world/people/README.md) says how a game uses the people,
the [README here](README.md) how they are made. Delete this file when the list
under "Open" is empty.

The people themselves are made from scans of real persons. They live in a private
data folder, `$ATUM_HUMANS`, and never in this repository: no photographs,
textures, meshes or pictures. Notes for single games, and the persons' own
measurements, are in that folder too.

## What is there

| | |
| --- | --- |
| People | `mara` and `owen`, each measured from two captures, compared with photographs of the same person. `theo` and `zuri`, mixed from four scans by `mix.py`. `theo` is the man by default |
| People out of pictures | `lead`, `grant`, `bea` and `nell`, by `picture.sh`. Nothing on them comes from a scan of a person. `grant`, `bea` and `nell` have no fitted clothes yet: enter them in `wardrobe.json` and run the clothes part of `new.sh`. Their straps and earrings: the swimwear on the skin is torn at the shoulders, studs and hoops are still to be made as things |
| Clothes | 16 garments from scans and 7 clean ones cut and sewn here, which a game should take first, cap, glasses, watch and bag, any of them on anybody |
| Hair | Two styles on any head, any colour, long hair trails |
| Motion | 174 clips for each set, and driving, boarding, sitting, carrying, sipping, reaching, gaze, moods |

Everything was judged on a software renderer (lavapipe), in stills and short films.

## Open

1. **May they ship?** Written confirmation from Digital Reality Lab that the
   releases cover an altered, animated likeness in a game. Not obtained. Nothing
   made from these scans ships before that.
2. **A review by a different model family** than the builder, which is the owner's
   rule. One review by a fresh session of the same family was done, and its
   findings are in the change log.
3. **A real GPU:** frame time in a game for 1, 10 and 30 people at 1280 x 720, on
   the target. The look at the close version, which was never packed.
   Pack the pictures first: `pack.gd -- $ATUM_HUMANS/library game texture.` writes 164 MB
   that the private repository leaves out.
4. **A real game:** `materials()` bound to a place's light, outdoors and indoors.
5. Made, not captured: the upper part of the chinos, the white of the shirt, the
   blue of the blazer, 36 % of the blouse, the waistband of `worn_jeans`, and skin that
   no capture showed bare: both trunks and her legs. Teeth, gums and tongue: sizes from
   Wheeler's table, of which only the first incisors were checked against a quotation,
   the rest are from memory. Check them, or measure a real set. No white shirt with buttons exists in the captures.
6. Pairs to avoid: `blouse` on owen, and `t_shirt` with `shorts` on him, bare his belly.
7. Things in hand for the mimed clips. Sweep, Vacuum, Stir and Eat do not agree with
   a real broom, hose, bowl or spoon. CarryWalk holds one arm out.
8. Cloth does not move by itself. [NeDO](https://github.com/zhojyu/nedo) (Apache 2.0,
   looked at 23 December 2026) is a small learned cloth solver. It needs CUDA and
   PyTorch, has no Godot version, and its weights were trained on SMPL bodies,
   whose licence must be cleared first, or the weights trained again on MHR bodies.
   Best first use: baking a loose garment, not solving it in the game.
9. No swimming, cycling or hugging.
10. `theo` wears owen's haircut. A young man's own is the next thing to make.
11. The clean clothes: the cloth is photographed, but stitches, buttons, pockets and colours are from memory and no garment was laid beside a photograph of a real one, and the blazer is still the scanned one, with uneven edges.
    `Not measured`: how long the one frame of a change takes on a real machine.
12. Mixed people: more faces to mix from (six persons of HSRD-100 are untouched), young men's and curly
    hair, their own way of standing and walking, and `t_shirt`, whose hem and sleeves are ragged on men.

## Clips

174 clips for each set. `stands` in `library.json` names the captures whose upright
stance a set takes. Set `m` had the stoop of one man, who pushed his head some 17
degrees further forward than she did, and everybody who moved by it had it too. It now
stands as two young people did. `level` in `clips.json` levels the shoulders of the
standing clips, which the performers held about 10 mm apart. `clips.json` says where each comes from and how it is cut:

| Key | Means |
| --- | --- |
| `from` | `box:` a Rocketbox file, `?` is the set, or `cmu:` a CMU trial; one for both or one for each set |
| `cut`, `trim`, `find` | seconds from and to; seconds off both ends; look for the best loop this long |
| `loop`, `ease` | closes; over how many frames the gap is shared out |
| `stride`, `back`, `side`, `climb`, `least` | goes on the spot, ahead, backwards, sideways or up; how far a found loop must get |
| `root` | the clip carries the actor: `true` turns too, `way` straight on, `ends` evenly from start to end |
| `whole`, `lies` | keep the capture's own place; let skin and not skeleton lie on the ground |
| `on` | take hips and legs from this clip |
| `curl`, `marks`, `group`, `prop`, `seat` | fingers for a capture without them; where a sip or jump turns; for `mingle`; what is meant to be in hand or under it |

Look at them in seconds, without a GPU. `sheet` draws the bare clips, `film` what
the game makes of them, contacts and all:

```sh
$P $T/clips.py [NAME ...]          # library/raw/clip.*
$GODOT --headless --path . --script $T/godot/pack.gd -- $H/library game clip.
$P $T/seeclips.py measure
$P $T/seeclips.py sheet out.png Wave Talk
$GODOT --headless --path . --fixed-fps 30 --script $T/godot/stage.gd -- $H/library game film.json OUT
$P $T/seeclips.py film OUT/NAME 8 12
```

The same `film.json` without `--headless` gives an MP4. See the top of `stage.gd`.

**Contacts, `touch.gd` on the real bodies, 23 December 2026, mm.**

| | mara | owen |
| --- | --- | --- |
| Palm on the wheel | -2.3 to -2.1 | -3.3 to 0.0 |
| Thumb on the wheel | -0.1 to 0.4 | -1.2 to 0.0 |
| Fingers on the wheel | -1.1 to 1.2 | -2.3 to 4.4 |
| Cup: palm, thumb, fingers | -3.1, 0.5, -2.6 to 4.6 | -5.2, 4.6, -3.0 to 6.4 |
| Walk, deepest sole | -11.4 | 3.3 above |

## Tests

`tests/run.sh` runs `anka_people`, `anka_actor`, `anka_hair`, `anka_garments` and,
with libigl, `people_tools.py`. They use made-up bodies. Passing says nothing about
looks: draw both people with `godot/stage.gd` and look.

## Decisions, and why

- **MHR's neutral A-pose is the rest pose, with every bone unturned.** One clip
  is then one rotation per bone and holds for everybody. Only hips travel is
  scaled, through `Skeleton3D.motion_scale`.
- **127 joints fold into 75 bones**, named as `SkeletonProfileHumanoid` where it
  has a name.
- **Garments say which skin they hide by vertex number** of the shared mesh.
- **Garments are rebuilt**, not cut out of the scan: opened in the rest pose,
  screened Poisson, hems cut by smooth curves.
- **Tight knitwear is sewn on the body mesh** (`sewn.py`), with the ease and folds
  of a shirt the same person wore in a capture.
- **A person is measured from all captures of them**, one with bare arms, and the
  volume is held to the stated weight.
- **Contacts are solved after the clip**, in one `SkeletonModifier3D`, in a fixed
  order: seat or boarding, lean, feet, hips, back and neck, sip, head, hands,
  twists, eyes. `TwoBoneIK3D` keeps the twist it finds and knows no palm.
- **Fingers close until their own skin points touch**, found once per body, hand
  and radius, then kept.
- **Drivers under 1.76 m slide the seat forward** by up to 9 cm.
- **Rocketbox clips** (MIT) first; CMU for jumps, stairs, lying, eating, housework.
- Python writes plain `.part` files and Godot packs them, so distance levels come
  from Godot's own `ImporterMesh`.

## Tried and dropped

- Binding each person in the pose they were captured in: nothing could be swapped.
- Letting the scan's sleeves keep their layers: arms fused to the chest.
- Long smooth ribbons for short hair: looked like shards. A shell cut out along
  the strands with short fine cards over it holds up.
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
| Godot | 4.8.stable.official.6b1d9928d packs and draws. Tests and the packed library also run on 4.7.2 |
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

On Linux add
`--torch-backend cpu` to the install, or it pulls several GB of CUDA. The list
pins both `opencv-contrib-python` (from mediapipe) and `opencv-python-headless`.
They write the same `cv2`; the first needs `libGL.so.1`.

## Order

[README.md](README.md) has the order, and the steps for a new person, for a second
capture of the same person and for clothes from somebody else. `data/mhr_eyes.npz`
comes with the data folder; it was made once with `caps.py`.

## What needs what

| Step | Needs |
| --- | --- |
| `fit.py`, `rig.py`, `trimath.py`, `tests/people_tools.py` | CPU only |
| `body.py`, `hands.py`, `rest.py`, `wrap.py` | PyTorch on the CPU; an OpenGL context for their pictures |
| `skin`, `face`, `limbs`, `eyes`, `cloth`, `hair`, `cards`, `refit`, `clips`, `sewn`, `library` | OpenGL 3.3 context (moderngl); some only because they import `bake.py` |
| `marks.py`, `hands.py` | mediapipe, models in `work/data` |
| `clips.gd`, `pack.gd`, `touch.gd`, `tests/run.sh` | Godot `--headless`, no GPU |
| `stage.gd`, any picture | Godot with Vulkan (Forward+). `--headless` draws nothing |

## Linux without a GPU: things to try

Tried on 23 December 2026 on Ubuntu 24.04 with four cores and no GPU:

1. Packages: `libegl1 libgl1 libopengl0 libgles2 libglx-mesa0 mesa-vulkan-drivers
   xvfb libglib2.0-0`. Without `libopengl0` pymeshlab loses most of its filters.
2. moderngl works as it is: `LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a python ...`.
   `sewn.py`, `library.py garments` and `library.py textures` were run, the last
   takes a minute. PyTorch and mediapipe are not needed for those three. Parts
   come out equal to the Mac's, except the order of bones with equal weight.
3. Godot 4.8 pictures work in Forward+:
   `VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.json xvfb-run -a godot --path . --audio-driver Dummy ...`.
   Four views of 480 x 480 take about 30 seconds. Skin, hair and cloth all draw.
4. Do not measure frame time there. 

## Where the data came from

`fetch.sh` in the data folder downloads the MHR model, `fetch_scans.py` every capture
(`scans.tsv` has address and SHA-256), `fetch_motion.py` every clip (`motion.tsv`). Check with `shasum -a 256`.

| File in `$H` | URL | Licence | SHA-256 |
| --- | --- | --- | --- |
| `work/mhr/assets/lod1.npz` | https://github.com/facebookresearch/MHR/releases/download/v1.2.2/mhr-assets-v1-lod1.zip | Apache 2.0 | `c49cbd7cb05938c9c650b8f52a267769b23eb3a901c4eba272a66336eedebef4` |
| `work/mhr/assets/rig.npz` | .../v1.2.2/mhr-assets-v1-common.zip | Apache 2.0 | `58edb549bda280c0f42a991b5d7f623cf5193c95afc524b252bf0c546de276b7` |
| `work/data/face.task` | https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task | Apache 2.0 | `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff` |
| `work/data/hand.task` | https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task | Apache 2.0 | `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1` |
| `work/data/parts.tflite` | https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite | Apache 2.0 | `c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0` |
| `motion/cmu/16_01.bvh` | https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/016/16_01.bvh | CMU, free for any use | `f989be024ec2b26099300707e182c0b96c22fdf7843757f0ba36e75a475c309c` |
| `motion/cmu/16_05.bvh` | .../016/16_05.bvh | same | `a68f6c5e0db8ac7d5c6e7097fc4cb643a8204e0cce45fb66135eba168b518864` |
| `motion/avatar/rocketbox.glb` | Rocketbox `Female_Adult_03`, saved as glTF | MIT, Microsoft Rocketbox | `1c0a9fc8eb72e0229af30d17d8cd02fcccc3039e54b5fb3225b7bf3da8c264ac` |

`tools/people/motion.tsv` lists every capture that is used, Rocketbox (MIT) and
CMU (free for any use), with address and SHA-256. `fetch_motion.py` gets and
checks them (840 MB), then `godot/clips.gd` reads the FBX into `motion/raw`.

## Under way: people made from pictures, 24 December 2026

`lead` is whole: body, face, eyes, ears, skin and hair out of the owner's pictures, nothing from a scan. The owner said they are computer-generated; the tool and its terms are not written down yet.
Next: `nell`, `bea` and `grant` from the same set, then clothes cut to the pictures. `lead` is 178 cm by the owner's word. His body changed with that: only `crew`, `straight_jeans` and `plimsoll` are fitted to it again, everything else he can wear is stale. His body follows the design targets in `pictures/cast.json` since. `picture.py` and `targets.py` have no test yet, `groom.py` has for its cameras, hairline and hairs. Neck 1.4 cm thinner than the sheet. The sleeve hems of his `crew` came out ragged when it was fitted to 178 cm: sew it again.

## Paused: the clean clothes, 24 December 2026

Stopped on the owner's word to try people made from pictures first. Sleeves are now laid along the arms before sewing
(`drape.along_arms`) and cuffs are checked at the wrist. Sewn with that: T-shirts, trousers and trainers on everybody, `oxford` and `bomber` on `theo`.
To sew again: `drape.py oxford mara owen zuri` and `drape.py bomber mara owen zuri`. On `zuri` the first tries for the bomber fail at the upper arm.
Then `library.py garments`, `pack.gd`, and look at cuffs, hems and all poses. The packed library still has the version before.
