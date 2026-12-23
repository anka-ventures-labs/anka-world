# Photographed people

Turns full-body scans of clothed people into parts a game can combine:
bodies, garments, hair and clips on one shared skeleton and one rest pose.
**Checkpoint.** What works is listed under State.

## Sources

| What | Where | Licence |
| --- | --- | --- |
| Body, skeleton, UVs | [MHR v1.2.2](https://github.com/facebookresearch/MHR/releases/tag/v1.2.2), `mhr-assets-v1-lod1.zip` and `-common.zip` | Apache 2.0 |
| Scans | [HSRD-100](https://huggingface.co/datasets/digitalrealitylab/HSRD-100) LOD0 zips, by Digital Reality Lab (www.digitalrealitylab.com), modified here | CC BY 4.0 |
| Clips | [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) `Assets/Animations`, commit 0943055d, and one avatar's bind pose | MIT |
| Jumps | CMU Graphics Lab Motion Capture Database, subject 16, as [BVH by B. Hahne](https://github.com/una-dinosauria/cmu-mocap) | free for any use |
| Idle and walk, older route | [100STYLE](https://zenodo.org/records/8127870), `Neutral_ID.bvh`, `Neutral_FW.bvh` | CC BY 4.0 |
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
- `motion/raw/` clips read out of FBX by `godot/clips.gd`, `motion/cmu/` BVH
  files, `motion/avatar/rocketbox.glb` the avatar whose bind pose the clips use.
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

## Order

`run.sh KEY STEP ...` is the one way to run a step. Per person: `seg` or
`seg_him` (labels), `body`, `marks`, `body` again, `python marks.py KEY fine`,
copy `labels.npy` to `labels2.npy`, then `run.sh KEY` for the rest of the chain.
`KEY.json` holds what was read off the pictures.

For everybody: `refit.py` fits each garment to each body, `clips.py` puts the
captured clips on the skeleton, `library.py` writes the parts, and
`godot/pack.gd` turns them into resources with distance levels.

## Why there is custom code

| Need | Used | Gap filled here |
| --- | --- | --- |
| Garment weights | robust weight transfer by inpainting (Abdrashitov et al. 2023) on libigl | sleeves that lie on the chest in the scan take the nearest skin facing their way |
| Garment surface | screened Poisson (MeshLab) | opened in the rest pose first, so layers the scan fused come apart; hems cut by a smooth curve |
| Retargeting | clips read by Godot's `FBXDocument` | `SkeletonProfileHumanoid` retargeting needs an imported scene and has no place for MHR's twist bones; `clips.py` is one rotation per bone |
| Distance levels | Godot's `ImporterMesh.generate_lods` | none |

## State on 23 December 2026

- Both people in the rest pose. Bones against MHR's own posing: median 0.9 mm,
  worst 23 mm, because plain skinning lacks MHR's pose correctives.
- Sweater, blouse, two pairs of jeans and two pairs of shoes as clean surfaces,
  each fitted to both bodies at rest with no skin through the cloth. **Not yet
  judged in motion.**
- Clips retargeted. Not yet played on a finished character.
- Her body was fitted under a loose blouse. Shoulders are too broad.
- The blouse still has ragged cuffs and guessed colour on its back.
- `hair.py`, `cards.py`, `export.py` and `motion.py` are the older route, bound in
  the captured pose, and do not run after this change.
