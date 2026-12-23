# weather

Rain that falls round the eye, ground and walls that get wet and dry, and roofs that keep it off. `rain` is a number from 0 to 1 that the game decides.

```gdscript
var wet := Wet.new()                      # wet.gd
var rain := Rain.new()                    # rain.gd

func _ready():
	town.materials = {"road": wet.over(scans.surface("asphalt_02"), {"level": true}), "wall": wet.over(plaster, {"puddles": 0.0})}
	add_child(rain)
	rain.setup(roofs)                     # shelter.gd, may be left out
	wet.shelter(roofs)

func _process(dt):
	wet.step(dt, amount)
	rain.sync(dt, camera.global_position, amount, rig.day)
	rig.cover = amount
	car.show_at(dt, camera, {"rain": amount, ...})
```

- `wet.over(material)` makes a wettable copy of a standard material. Dry, it looks the same: on scanned asphalt, plaster and pavement the mean difference is 0.05 of 255 steps. Wet, it darkens as far as it
  is `porous`, mirrors at low angles, and puddles stand in the low places of level ground, with rings while it rains.
- It soaks in half a minute and dries in some minutes (`soaks`, `dries`). A real street takes an hour or more.
- A shader of your own includes `wet.gdshaderinc` and joins with `wet.adopt(material)`.
- Drops stand in the world, not on the camera: whoever drives sees them come, whoever stands sees them fall. A cut of the camera is no gust.
- Without a photographed cloud deck a covered sky is the CIE standard overcast sky, three times as bright overhead as at the horizon.

Not here: snow, thunder, water that runs down gutters, umbrellas. The sound of rain is a bed in `audio/`.
