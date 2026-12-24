# VinFast city bus of VinBus, 2021

The lime electric bus of Hanoi's Ocean Park, the 10 m class, for streets, stops and the depot. Doors on the right. Seen through its windows: plain seats, rails, the driver's place.

```gdscript
car.open("res://assets/cars/vinfast_vinbus", {"throws": false, "shows": {"route": picture, "number": picture}})     # vehicles/car.gd
```

`sheet.json` lists `displays`: the route in lights in front, behind and beside the exit door, and the bus's number in white behind and on both sides. They stay dark or bare
until the place brings pictures. `tools/vehicles/shows.py` draws them. Number plates are the short kind at both ends. `far.glb.bin` is the light copy, without seats and rails.

- **Size:** 10.47 m between the bumpers, 2.50 m wide, 3.16 m high, 5.56 m between the axles, 2.9 m over the mirrors. Measured here, for nobody seems to publish it: the scale is that of
  the number plates (330 x 165 mm). The tyres agree with it. Published is only the class of 10 m. See `specs.json` in the recipe.
- **Measured** in six photographs of two buses, whose cameras were solved together: the walls, every border of green, black and blue, windows, doors, lamps, arches, wheels.
- **By eye:** how deep the panels, louvres, plate field and lamps lie, the mirrors' arms and heads, wipers, the colours, which are samples from pictures in daylight.
- **Invented:** everything inside, the air conditioning on the roof, wheel wells, underside, the second, dustier lime. The names of both paints are ours.
- **Missing:** the words VINBUS and GREEN, door signs, the telephone number, the camera and grilles behind, dust. Doors do not open, and no light burns
  inside at night. The far copy has plain vents and a slightly uneven roof, which shows if it is looked at with a long lens. Best from 3 m and further.

Made by `recipes/cars/vinfast_vinbus`, which lists the photographs and every step. None of them is in these files.
