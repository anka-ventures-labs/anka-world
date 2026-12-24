# VinFast VF 5 Plus, 2023 to 2025

The small electric crossover of Vietnam's streets, for the road and the kerb. No cabin: dark glass with seats and a dash behind it, and room for a driver.

```gdscript
car.open("res://assets/cars/vinfast_vf5", {"throws": false, "pigment": "#dfe0df"})     # vehicles/car.gd
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` holds VinFast's colours by name (`paints`), how often it is
met (`share`), where number plates go (long in front, short behind, as in Vietnam) and where the driver's eyes are. `far.glb.bin` is the light copy for traffic.

- **Published:** 3.967 x 1.723 x 1.578 m, wheelbase 2.514 m. The model is 3.97 x 1.74 x 1.59 m without the mirrors and with its aerial, so 21 mm too wide. Only the
  wheelbase was put in; the rest was measured.
- **Measured** in seven photographs of one car, and checked by drawing the model through their cameras (`check.py`). A traced window edge, lamp or border of paint lies
  1.2 to 2.8 mm from the nearest border of the model, taking the middle of each view's list. That test cannot see door seams, and is kind where borders crowd.
- **Worse:** outlines are 3 to 21 mm off, most at the rear corners and the windscreen's far edge, and the lip below the front bumper 14 to 22 mm.
- **By eye or invented:** depth of pressed folds and lamp insides, relief below the headlamps, underside, wheel wells, brakes, seats and dash.
- **Simpler than the car:** the rear bumper's shoulders and its patterned strip, the spoiler's ends, the folds in the bonnet.
- **Missing:** the two-colour roofs that VinFast sells, badges in the wheels, tyre lettering. Best from 2 m and further.
- **Colours:** eight names and tones from VinFast's brochure, Vinfast Blue and Jet Black from the Philippine price list, Sunset Orange from the photographs' own title.
  All tones are read off pictures, so near and not exact.

Made by `recipes/cars/vinfast_vf5`, which lists the photographs and every step. None of them is in these files.
