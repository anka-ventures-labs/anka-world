# Photographed people

Turns one full-body scan of a clothed person into a skinned character: skin,
eyes, hair, and separate garments on one shared skeleton. **Checkpoint, not a
finished tool.** Scripts still expect the working folder described below, and
clothes and hair are fitted to one person in the pose they were captured in.

## Sources

| What | Where | Licence |
| --- | --- | --- |
| Body, skeleton, UVs | [MHR v1.2.2](https://github.com/facebookresearch/MHR/releases/tag/v1.2.2), `mhr-assets-v1-lod1.zip` and `-common.zip` | Apache 2.0 |
| Scans | [HSRD-100](https://huggingface.co/datasets/digitalrealitylab/HSRD-100) LOD0 zips, by Digital Reality Lab (www.digitalrealitylab.com), modified here | CC BY 4.0 |
| Idle and walk | [100STYLE](https://zenodo.org/records/8127870), `Neutral_ID.bvh`, `Neutral_FW.bvh` | CC BY 4.0 |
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

- `KEY/` one scan and everything derived from it. `KEY/out/person.glb` is the result.
- `motion/` the BVH files.
- `work/` run from here: `m/` (Python 3.12 environment), `lab/` (these scripts),
  `mhr/assets/`, `stage/` (Godot, with `addons` linked to this repository's).

## Order

`seg.py` or `seg_him.py` (labels, written per person), `body.py`, `marks.py`,
`body.py` again, `marks.py KEY fine`, copy `labels.npy` to `labels2.npy`, then
`all.sh KEY`, which runs hands, wrap, relabel, cloth, skin, face, limbs, eyes,
hair, cards, export. Run `motion.py` before `export`. `KEY.json` holds what
was read off the pictures: joints, garment heights, marks to remove, areas of
the face texture not to trust. `caps.py` makes `mhr_eyes.npz` once.

## State on 23 December 2026

- HSR0028-058, woman: complete, idle and walk. About 113,500 triangles.
  Known faults: hard hairline at the temple and parting, ragged cuffs, and gaps
  under the left arm in motion. Cost in a game is not measured.
- HSR0040-037, man: body, face shape, hands and clothes. No skin, hair, eyes or export.
