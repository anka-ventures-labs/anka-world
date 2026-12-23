# Weapon roster: where it stands

23 December 2026, branch `claude/eager-cori-ik2kx3`, which holds all of `feat/weapon-roster`. Written so that a session on another machine can go on with
nothing but this repository. Delete this file in the pull request that finishes batch 1.

## What was asked

A roster with the variety of GTA 6 (about 53 guns, 4 thrown, 7 to 9 melee, plus attachments), reusable by several games. The owner's rules:

- The look matters more than hard real-world fidelity. Adopt mechanics others have solved; no deeper ballistics without a new ask.
- **Modern guns first.** Then Chinese weapons (dao, straight sword, polearms, crossbow), the remaining guns and attachments,
  grenades and launchers, modern melee.
- No makers' names on a gun and none in engine code. Built models stay out of Git.
- One independent review for the whole batch, by a different model family than the one that built it. Then one pull request, checks
  green on its exact head, and the owner's yes before the merge.

## Done

- On main (pull request 20): `addons/anka_world/weapons/`, `dress.py`, the sniper rifle's recipe. Its model rebuilds in two minutes
  with the commands in [README.md](README.md).
- On this branch: 42 roles picked and two spares in [models.json](models.json), all CC BY 4.0. Six were downloaded, hashed, drawn in Godot and
  found usable. `look.py` fetches them, lists parts, unpacks textures. The boxes under `marks` were checked by eye against colour and
  normal map; pressed-in names on the carbine's magazine and sight show only in the normal map.

- The carbine, from trigger to hole: recipe, sheet, automatic and burst fire, flash, cases, red dot and shots from a real .223 rifle.
  `tests/anka_weapons_range.gd` fires it and records a film with sound.

- The AK, the same way: recipe, sheet, rocking magazine, selector, cases thrown forward. Its shot is the .223 recording as a stand-in.

## Still open on the carbine and the AK

- Look at it on a real graphics card and at the lower quality level, and listen to it. Compare gun, flash and cases with photographs and film.
- No sound for magazine, bolt and empty click. The bolt does not stay back on an empty magazine.
- No free recording of an AK. [assets/sounds/guns](../../assets/sounds/guns/README.md) names two that must not be used.
- The carbine's sheet describes a 14.5 in barrel, the model has about 11 in. Bullet, powder, group and recoil have stand-ins, listed in the sheet.

## Not started

The pistol, submachine gun and shotgun, and the sniper's case and sounds.

## Batch 1: pistol, submachine gun, pump shotgun, carbine, AK

1. Teach `dress.py` five things, each with a case in `tests/weapon_dress.py`:
   - DONE. Keep a material's own colour, roughness and normal pictures when it has no `finishes`, still applying `blank`, with an optional
     lift for the submachine gun's near-black colour. These sources are painted well; the sniper's was not.
   - Turn specular/gloss materials into metal/rough ones (pistol).
   - DONE, as `loose`. Cut a merged mesh into loose pieces (weld by position, then connected components in scipy) and pick them by boxes in the recipe:
     bolt, trigger, magazine and pump of the submachine gun, shotgun and carbine.
   - Make up missing tangents (the pistol's glass).
   - Pass through see-through, untextured and glowing materials (sight glass, dot, lamp, front sight).
     Sight glass is DONE for lenses that were painted solid, as `glass`. Untextured and glowing ones are not.
2. Five recipes, the carbine's and the AK's are DONE. Scale from the real length with its source beside it. Same nodes as the sniper: `Muzzle`, `Eye`, `Ejection`, `Grip`,
   `Fore`, `Shoulder`, and `Slide`, `Bolt` or `Pump` to move. The pistol's sight, suppressor and lamp are the first attachments: own nodes.
   Still to look at: the lettering on both loose shotgun shells, unless `leave` takes them out (one reads FEDERAL PREMIUM TACTICAL in colour, not in `marks`).
   The AK shows no maker's name; its selector letters, the round counts on magazines and the click values on the sight may stay.
3. Engine: automatic and burst fire are DONE. Pump action, shells loaded one at a time and interruptible, several pellets a shot, a data sheet each.
4. DONE. Muzzle flash, and spent cases thrown from `Ejection`.
5. Sounds through `addons/anka_world/audio/` and `tools/sound_bank.py`, not a second system. Known source: Zenodo 7004819, gunshots,
   CC BY 4.0. It holds a Glock 17, a .38 revolver, a Remington 870 and a Ruger AR-556, and the last is DONE. Take the MiniDSP array: the phones
   are clipped. For the submachine gun and the AK a source is still missing.
6. README files, PLAYBOOK table, change log, credits. Then the review.

## Working from the cloud

```sh
git fetch origin && git switch claude/eager-cori-ik2kx3
python3 -m pip install numpy==2.3.5 pillow==11.3.0 scipy==1.16.3
python3 tools/weapons/look.py fetch  ~/weapons pistol smg shotgun carbine ak
python3 tools/weapons/look.py parts  ~/weapons/carbine.glb
python3 tools/weapons/look.py sheets ~/weapons/carbine.glb
python3 tools/weapons/look.py marks  ~/weapons/carbine.glb
```

- Godot 4.7.2 for Linux with its hash: copy the step in `.github/workflows/native.yml`, which also lists the packages for the full `tests/run.sh`.
- The network must allow huggingface.co and the CDN it redirects to (us.aws.cdn.hf.co when tried), GitHub release downloads and PyPI.
  sketchfab.com only for reading a model's page; zenodo.org for the sounds.
- **Stills and films work without a GPU.** `apt-get install mesa-vulkan-drivers`, then `xvfb-run -a godot ...` as in `tests/anka_weapons_views.gd`
  and `tests/anka_weapons_range.gd`: half a minute for seven stills, 45 s for eight seconds of film. A GPU is still needed for the final look and for costs.
- **Look close at every side before calling a gun free of brands.** The first survey missed two marks on the carbine's hand stop.
- Built models on a cloud disk vanish with it. The recipe is what must be pushed.

Next step: the pistol. Its parts are separate and its sound is recorded, but it needs specular/gloss turned into metal/rough and made-up tangents first.
