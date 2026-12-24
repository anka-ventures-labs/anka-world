# VinFast VF 8 Plus, first generation (2022 to 2025)

The electric SUV of Hanoi's streets and taxi ranks: 4.75 m long, 1.93 m wide, 1.67 m high. For the road and the kerb. Its glass is dark, with a lining, seats and room for a driver
behind it. Its doors do not open and there is no cabin.

```gdscript
car.open("res://assets/cars/vinfast_vf8", {"throws": false, "pigment": "#10342b"})     # vehicles/car.gd
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` names VinFast's colours in `paints`. The plates take Vietnam's short
number, 330 by 165 mm: the place brings the picture.

- **Measured** in nine photographs and six pictures of VinFast's own papers. The solved corners miss their places in the pictures by 2 to 5 mm in the median.
- **Against VinFast's side drawing** the finished outline is within 9 mm for half of its length and 28 mm for nine tenths. Against its front picture half of the sides is within 5 mm on the right and 12 mm on the left.
  Against the drawing from above the rear corners stand out 38 mm too far, but that drawing is itself 28 mm shorter than the side drawing.
- **Estimated:** track, paint colours, how deep the lamps and folds are.
- **Invented:** underside, wheel wells, discs, calipers, lining, seats, what is behind the lamp glass. **Missing:** wipers, tyre lettering, parking sensors, roof rails.
- **Costs** about 130,000 triangles and 5 MB, and 6,000 triangles for the copy beyond 34 m.

Made by `recipes/cars/vinfast_vf8`.
