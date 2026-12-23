# Land Rover Defender 110 Station Wagon

With roof rack, bull bar, a spare wheel and a cream roof over any body colour. For the road and the kerb. It has no cabin, and its glass is dark.

```gdscript
car.open("res://assets/cars/defender_110", {"throws": false, "pigment": "#46523f"})     # vehicles/car.gd
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` holds the colours it is seen in (`paints`)
and how often it is met (`share`).

- **Real:** the published wheelbase sets the scale, and length, width and height are within 5 % of 4.6 x 1.791 x 2.032 m.
- **By its author's eye:** all shapes. The author's mistakes are still in it.
- Made by `tools/vehicles/adopt.py`. Credit is a condition of its licence: see `CREDITS.md`.
