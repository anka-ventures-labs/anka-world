# dressing

Puts finishes on a model by name. The model is one glTF file whose nodes are called `<part>_<finish>`, such as `door-fl_paint`, and a sheet says what each finish is. Cars, petrol pumps and charging posts are dressed this
way, and people are read with the same `read()`, so it lies below all of them and knows none.

```gdscript
const Bodywork := preload("res://addons/anka_world/dressing/bodywork.gd")

var body := Bodywork.new()
var model := Bodywork.read("res://assets/cars/model_y/body.glb.bin")
add_child(model)
body.setup(model, sheet)          # "finishes": {"paint": {"kind": "paint", "pigment": "#20304a"}, "tyre": {"kind": "trim", ...}}
body.weather(0.6)                 # beads and wet on paint and glass
body.light("lamp", 2.0)           # times a white card in the same light
```

| `kind` | Shader | Is |
| --- | --- | --- |
| `paint` | `paint` | A coat with flake in it under a clear one, wet in the rain |
| `glass` | `glazing` | Passes a share of what is behind it and mirrors the rest. Throws no shadow |
| `trim` | `trim` | Moulded plastic, rubber, bare and coated metal |
| `lamp` | `lamp` | A light guide or a lens that is lit from behind |
| `print` | `print` | A printed or lit face, from `picture_folder` or, for a place's own, `pictures` |
| `inside` | `upholstery` | Hide, cloth and carpet from a scanned relief in `scan_folder`, in the light that comes through `../interior/windows.gdshaderinc`. Whoever draws it says where the windows are and how bright, as `../vehicles/cabin.gd` does |

`setup` may be called again for another model of the same thing, such as a cabin. Everything else in a finish's row goes to its shader by name, text as a colour and a pair as a vector.

It lay in `vehicles` until 25 December 2026. `vehicles/bodywork.gd` still leads here, as a script that extends this one: whoever tests or types `car.body` or `fixture.body` against it loads the new path. The cost is that of the cars, see [vehicles](../vehicles/README.md). A finish that the
sheet does not name is told by an `assert`, which an exported game leaves out.

All of them bend: `bent.gdshaderinc` moves a model by a coarse grid, and `broken.gdshaderinc` leaves out panes and lamps and draws cracks. Off unless `vehicles/wreck.gd` turns them on, and then it costs four lookups for each corner.
