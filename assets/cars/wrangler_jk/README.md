# Jeep Wrangler JK, two doors, 2010s

Off-road tyres and a black hard top, without the spare wheel on its tail. For the road and the kerb. It has no cabin, and its glass is dark.

```gdscript
car.open("res://assets/cars/wrangler_jk", {"throws": false, "pigment": "#e4e5e3"})     # vehicles/car.gd
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` holds the colours it is seen in (`paints`)
and how often it is met (`share`).

- **Real:** the published wheelbase sets the scale, and length, width and height are within 5 % of 4.173 x 1.872 x 1.801 m.
- **By its author's eye:** all shapes. The author's mistakes are still in it.
- Made by `tools/vehicles/adopt.py`. Credit is a condition of its licence: see `CREDITS.md`.
