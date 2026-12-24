# VinFast VF 5 Plus, 2023 to 2025

The small electric crossover of Vietnam's streets. With a cabin for whoever drives it. Traffic has dark glass and a driver.

```gdscript
car.open("res://assets/cars/vinfast_vf5", {"throws": false, "pigment": "#dfe0df"})     # vehicles/car.gd
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` holds VinFast's colours by name (`paints`), how often it is
met (`share`), where number plates go (long in front, short behind, as in Vietnam) and where the driver's eyes are. `far.glb.bin` is the light copy for traffic.

- **Published:** 3.967 x 1.723 x 1.578 m, wheelbase 2.514 m. The model is 3.975 x 1.722 x 1.593 m without the mirrors and with its aerial. Wheelbase and width were
  put in, for the photographs alone gave 21 mm too much width, most at the rear arches. The rest was measured.
- **Measured** in seven photographs of one car, and checked by drawing the model through their cameras (`check.py`). A traced window edge, lamp or border of paint lies
  0 to 3.6 mm from the nearest border of the model, taking the middle of each view's list. That test cannot see door seams, and is kind where borders crowd.
- **Worse:** outlines are 3 to 19 mm off, most at the windscreen's far edge, and the lip below the front bumper up to 19 mm.
- **Traced, with their height by eye:** the shoulder, the edge of the scoop in the doors, the ring over the rear wheel, the rear bumper's ledge, plate field, strip
  and lip, the handles in their recesses.
- **By eye or invented:** lamp insides, relief below the headlamps, folds of the bonnet, underside, wheel wells, brakes.
- **Cabin:** dash, tablet, vents, wheel and console measured in three photographs, front door read off one, colours by eye. Back doors, bench, boot, floor, pedals, belts and linings are
  guesses, the seats are shared ones. The front doors open. `cabin.glb.bin` is read with `inside` only.
- **Missing:** the woven pattern of the rear bumper's strip, tyre lettering, the sticker on the rear glass. The rear corners are rounder than the car's. Best from 2 m and further.
- **Colours:** eight names and tones from VinFast's brochure, and from its pictures the white roof and mirrors of Aquatic Azure and Iris Berry and the black ones of Summer
  Yellow (finish `roof`, see "Two colours" in vehicles/README.md). Vinfast Blue and Jet Black are named in the Philippine price list, Sunset Orange in the photographs' own
  title. All tones are read off pictures, so near and not exact, and Jet Black is by eye.

Made by `recipes/cars/vinfast_vf5`, which lists the photographs and every step. None of them is in these files.
