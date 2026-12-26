# VinFast city bus of VinBus, 2021

The lime electric bus of Hanoi's Ocean Park, the 10 m class, for streets, stops and the depot. Doors on the right. Seen through its windows: plain seats, rails, the driver's place.

```gdscript
car.open("res://assets/cars/vinfast_vinbus", {"throws": false, "shows": {"route": picture, "number": picture}})     # vehicles/car.gd
```

`sheet.json` lists `displays`: the route in lights in front, behind and beside the exit door, and the bus's number in white behind and on both sides. They stay dark or bare
until the place brings pictures. `tools/vehicles/shows.py` draws them: `"*7* STATION"`. Number plates are the short kind at both ends. `far.glb.bin` is the light copy, without seats and rails.

- **Size:** 10.47 m between the bumpers, 2.50 m wide, 3.16 m high, 5.56 m between the axles, 2.9 m over the mirrors. Measured here, for nobody seems to publish it: the scale is that of
  the number plates (330 x 165 mm). The tyres agree with it. Published is only the class of 10 m. See `specs.json` in the recipe.
- **Measured** in six photographs of two buses, whose cameras were solved together: the walls, every border of green, black and blue, windows, doors, lamps, arches, wheels.
- **By eye:** how deep the panels, louvres, grilles, plate field and lamps lie, the mirrors' arms and heads, wipers, the colours, which are samples from pictures in daylight.
- **Invented:** everything inside, the air conditioning on the roof, wheel wells, underside, the second, dustier lime. The names of both paints are ours.
- **Read off the photographs and drawn again:** VINBUS and the mark over it, GREEN, the hotline and the signs over the doors. The words on black are in Inter, a letter a little wider than the bus's.
- **Doors** open at a stop (`streets/buses.gd`): both leaves of the exit and the front door swing in. How they really open no photograph shows.
- **By night** lamps over the seats light the inside, which is invented too. The signs glow by themselves, also in the light copy.
- **Missing:** the sign for wheelchairs, the camera behind, dust. The light copy has the vents as lines and shut doors. Best from 3 m and further.

Made by `recipes/cars/vinfast_vinbus`, which lists the photographs and every step. None of them is in these files.
