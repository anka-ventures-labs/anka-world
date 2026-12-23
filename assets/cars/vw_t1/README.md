# Volkswagen Type 2 T1 bus, 1960s

White above, any colour below. For the road and the kerb. It has no cabin, and its glass is dark.

```gdscript
car.open("res://assets/cars/vw_t1", {"throws": false, "pigment": "#2f8f96"})     # vehicles/car.gd
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` holds the colours it is seen in (`paints`)
and how often it is met (`share`).

- **Real:** the published wheelbase sets the scale, and length, width and height are within 5 % of 4.28 x 1.72 x 1.94 m.
- **By its author's eye:** all shapes. The author's mistakes are still in it.
- Made by `tools/vehicles/adopt.py`. Credit is a condition of its licence: see `CREDITS.md`.
