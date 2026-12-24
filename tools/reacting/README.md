# People who can be hit

Makes what [reacting](../../addons/anka_world/reacting/README.md) needs, from open sources. The result is in [assets/walkers](../../assets/walkers/rocketbox).

```sh
python3 tools/reacting/fetch.py WORK                                                     # 20 files, checked against fetched.tsv. Needs Pillow
godot --headless --path . --script tools/reacting/make.gd -- WORK OUT                    # two people and 12 clips, 2 s
python3 tools/reacting/bring.py SOURCE                                                   # the ragdoll, from its repository at the pinned commit, with 17 changes
```

- `people.json` names the people and the clips. Another person of Rocketbox is one more line, another recording too.
- Every clip is turned onto one body with unturned bones, by how each bone turned from a pose known for both. Hips are in hip heights, so one
  library serves all.
- A `loop` from a long recording is the stride that ends most like it began, with its ends drawn together. An `up` is cut where it starts to move and
  ends standing over the origin.
- `bring.py` holds each change to the ragdoll as old text, new text and why. A change that no longer fits stops it.

To see them: `godot --path . --script tools/weapons/range.gd -- MODELS ak`, to the right of the steel. `--people` plays by itself.
