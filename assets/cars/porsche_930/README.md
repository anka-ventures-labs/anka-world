# Porsche 911 Turbo (930), 1975

The one with the wide arches and the whale tail. For the road and the kerb. It has no cabin, and its glass is dark.

```gdscript
car.open("res://assets/cars/porsche_930", {"throws": false, "pigment": "#9d140e"})     # vehicles/car.gd
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` holds the colours it is seen in (`paints`)
and how often it is met (`share`).

- **Real:** the published wheelbase sets the scale, and length, width and height are within 5 % of 4.291 x 1.775 x 1.311 m.
- **By its author's eye:** all shapes. The author's mistakes are still in it.
- Made by `tools/vehicles/adopt.py`. Credit is a condition of its licence: see `CREDITS.md`.
