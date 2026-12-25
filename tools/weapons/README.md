# Weapon models

[ROSTER.md](ROSTER.md) lists all 47 weapons, whom to credit for each, and which are weak.

Many good guns are free to use, and most look like toys in a game: one flat colour per finish, paint marked as bare metal, a
maker's name on the side. `dress.py` keeps the shape of such a model and paints it again. It also names the parts that move,
levels the barrel and brings the whole to metres. A recipe holds what is particular to one model.

```sh
curl -L -o source.glb "$(python3 -c 'import json; print(json.load(open("tools/weapons/chassis_rifle.json"))["source"]["file"])')"
python3 tools/weapons/dress.py tools/weapons/chassis_rifle.json source.glb out/chassis_rifle.gltf
godot --path . --audio-driver Dummy --script tests/anka_weapons_views.gd -- "$PWD/out/chassis_rifle.gltf" pictures
```

`python3 tools/weapons/build.py WORK OUT` builds the rest, or those named after it, and
`python3 tests/weapon_ranges.py OUT` then fires, swings and throws them all in ten seconds, without drawing. To look at one from every side, with its parts moved:

```sh
godot --path . --audio-driver Dummy --script tools/weapons/inspect.gd -- OUT/ak.gltf pictures/ak res://addons/anka_world/weapons/sheets/ak.json
```

The rifle above takes two minutes on an M2. Needs numpy, scipy and Pillow, no Blender, and meshoptimizer for the four recipes with `most`. The model stays out of this repository: 14 MB that a game
builds or copies. The recipe refuses a different file or a part prefix that matches nothing. Mirrored parts keep their
outside faces and normal maps. The pictures need a GPU, or Mesa's software Vulkan (`apt-get install mesa-vulkan-drivers`) under `xvfb-run -a`.

## A range to play on

```sh
python3 tools/weapons/build.py WORK OUT
godot --path . --script tools/weapons/range.gd -- "$PWD/OUT" bolt_300wm
```

Steel from 25 to 800 m, a wall of each surface, posts to strike, crates, windows, a brick wall, a slab and a plaster board that break, five people who feel it, a car to shoot at and one that comes through (K), wind, slow motion, and all 47 weapons on Q and E. The keys are on the screen. It makes them all ready first, 18 s on a cloud machine
and some 2.2 GB of memory; `--quick` skips that and stops for a moment at each new weapon instead. The brackets make the kick stronger or weaker: that number belongs into the
sheet as `hold.feel`. `--break` shoots at the things that break by itself, `--people` at the people, `--cars` at a car and sends one through, and each fails if nothing comes of it. What a shot feels like can only be judged here, with a mouse and ears:

- the kick of each gun by the brackets, the wander and the breath behind the scope (aim lying down, hold Shift),
- the sound: one's own shot, the hit coming back from far steel, stand-ins such as the bolt and the magazine,
- hands in motion: a bolt, a magazine, shells one by one, a row of sword blows, a thrust,
- the stop when a blade bites, the shock of a grenade near and far, a flash,
- skin, sleeves (G) and marks on the walls on a real graphics card, and how many frames a second.

### A street whose houses break

```sh
python3 tests/streets.py WORK && python3 tests/fronts.py WORK town_right      # an invented quarter, and fronts for it
godot --path . --script tools/weapons/range.gd -- "$PWD/OUT" launcher_rocket --quick --street WORK/town_right WORK/dressed/town_right
```

Any town by `tools/streets` will do, and without the last folder its walls are plain plaster. W A S D walks, into opened rooms too, K gets into the car beside you and out again when it stands, Space is the handbrake. Shoot rockets, throw charges, drive into walls. With `--film` it plays by itself and fails
if no wall gives, the car stays outside, or the house stands. To be judged by eye and ear: how large holes are, how fast a house comes down, dust and noise, and how long the picture stops when it does.

## What it does

- **Wear follows the shape.** Paint leaves the outside corners, dirt sits in the inside ones. Both come from how sharply the
  surface turns, measured between neighbours in space, so they cross the cuts in the texture. Noise in space breaks them up.
- **Paint is paint.** Each flat colour of the source becomes a finish with its own colour, roughness, metal, grain and wear.
- **Brands go.** `blank` boxes are smoothed over from what lies round them, in colour, surface and shape. A fifth entry "out" fills a box from outside alone, for dense
  lettering that smoothing would only smear. `called` gives a material named after a maker another name in the result.
- **Good paint stays.** A material without `finishes` keeps its maker's pictures at their own size, less its `blank` boxes. `lift` brightens one
  that is too dark. Judge the paint in a render, not in the texture: the carbine's looks flat there and is not.
- **Parts.** Pieces are gathered by name into nodes whose origins are where they turn. `turned` adds a tube the source lacks.
- **Parts of a joined mesh.** `loose` picks separate bodies out of one mesh by a box in metres that holds them wholly. A box that holds nothing is refused.
- **Which pieces.** `only` and `leave` choose from a source that shows several things. `moved` brings back a part shown apart, `copied` fills a cylinder with rounds.
- **Any source.** The older specular/gloss materials, meshes without tangents, missing pictures, glowing and see-through materials. `most` thins a heavy mesh,
  `double` draws a scope's tube from inside too.
- **Glass.** `glass` picks lenses the maker painted solid and makes them clear. Give the surface named `Glass` the shader `weapons/dot.gdshader`.

## Looking at a new model

`models.json` lists the free models that were looked at, their authors and pages, and where makers' names sit on those already looked at. `look.py` downloads
one by its id, lists its parts and the separate bodies in a joined mesh (`loose`), unpacks its textures and shows pressed-in lettering. 
Then draw it with `inspect.gd` and read both sheets, enlarged. Lettering hides under rails, on magazine floors and on the back of a grip, and some of it exists only in the
normal map. On the carbine two marks were missed at first.

## What a game gets

Metres, muzzle to -Z, +Y up, the origin on the bore above the trigger. Plain glTF materials, so any Godot renderer draws them.

| Node | |
| --- | --- |
| `Body`, `Scope`, `Suppressor`, `Bipod` | Hide what is not fitted. `Bipod` turns about X to fold forward; its legs stay spread |
| `Bolt`, `Slide`, `Pump`, `Lever`, `Cylinder`, `Hammer`, `Barrels`, `Magazine`, `Trigger`, `Selector` and others | Moved by `addons/anka_world/weapons/moves.gd` as the sheet says |
| `Sight`, `Light`, `Foregrip` | More attachments to hide |
| `Round`, `Pin` | The round a launcher sends off, the pin of a grenade |
| `Base`, `Tip`, `Scabbard` | Hand weapons: where the striking part begins and ends. Hide the scabbard when the weapon is drawn |
| `Muzzle`, `SuppressedMuzzle`, `Eye`, `Ejection`, `Grip`, `Fore`, `Shoulder` | Empty, to put flashes, cases, cameras and hands on |

In a Godot project set the pictures' import to VRAM compression with mipmaps, and the `_normal` ones as normal maps. Godot does
that by itself only when the editor first draws them.

## The carbine

41,600 triangles, 0.76 m with the stock in, four 1K materials, fifteen seconds to build. `recipes/carbine.json`. Nodes as above, without a bipod or a
suppressor, and with `Sight`, which can be hidden. Made from:

> "SLR AR-15" (https://sketchfab.com/3d-models/slr-ar-15-429b6ef8516b46dca8992e78c4bf7a55) by AlexFinsher (https://sketchfab.com/AlexFinsher),
> licensed under CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/). Changed: turned, parts separated, brands removed, lenses made clear.

**A game that ships it must show that credit.** Its size is MEASURED: the slots of its rail repeat every 10.0 mm, the standard says 10.008. Its barrel is about
11 in, shorter than the 14.5 in on the data sheet `carbine.json`, whose bullet is therefore a little too fast for it. Round counts, selector signs and the sight's click
values are still on it. It has not been compared with a photograph.

## The AK

16,800 triangles, 0.94 m, one 1K material, seconds to build. `recipes/ak.json`. It has a `Selector`, which lies on safe until `moves.gd` turns it. Made from:

> "AK-74M Assault Rifle" (https://sketchfab.com/3d-models/ak-74m-assault-rifle-9084c3bae8224d338103997bc3101480) by FJH
> (https://sketchfab.com/FJH), licensed under CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/). Changed: levelled and scaled, loose round
> and case left out.

**A game that ships it must show that credit.** MEASURED: 942.8 mm long, published as 943 mm, and both sights 48.4 mm above the bore. No maker's name was
found on any side. A serial number and the selector's letters are still on it. One 1K picture for the whole gun is thin close to the eye. The stock does not fold.
Not compared with a photograph.

## The chassis rifle

45,000 triangles, 21,000 of them in the bipod, 1.35 m with the suppressor. Made from:

> "Sniper Rifle" (https://sketchfab.com/3d-models/sniper-rifle-e5930a4ddbec4cae9909706e29c8d55a) by awakov_dawid
> (https://sketchfab.com/awakov_dawid), licensed under CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/). Changed: scaled
> and levelled, parts regrouped, brands removed, all surfaces repainted, a suppressor added.

**A game that ships it must show that credit.** The file used is the copy in Objaverse, which has 1K textures. The author
describes modelling it by hand. Its size is an ESTIMATE: the original is a .50 rifle, drawn here at 0.256 instead of 0.295 m a
unit so that it suits a .300, and its length comes from the picture, not from a drawing. Not the rifle on the data sheet
`bolt_300wm.json`, only of its kind.
