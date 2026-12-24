# VinFast VF 8 Plus, first generation (2022 to 2025)

The electric SUV of Hanoi's streets and taxi ranks: 4.75 m long, 1.93 m wide, 1.67 m high. For the road and the kerb. Its glass is dark, with a lining, seats and room for a driver
behind it. Its doors do not open and there is no cabin.

```gdscript
car.open("res://assets/cars/vinfast_vf8", {"throws": false, "pigment": "#10342b"})     # vehicles/car.gd
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` names VinFast's colours in `paints`. The plates take Vietnam's short
number, 330 by 165 mm: the place brings the picture.

- **Measured** in nine photographs and six pictures of VinFast's own papers. The solved corners miss their places in the pictures by 2 to 5 mm in the median.
- **Against VinFast's side drawing** the finished outline is within 10 mm for half of its length and 28 mm for nine tenths, against its front picture within 8 mm on both sides
  for half. The drawing from above is 33 mm shorter at the tail than the side drawing, over the whole width. Apart from that the rear corners follow it within 13 mm,
  but for the last centimetres at the side.
- **Surfaces** are fair sheets with few knots, and folds pressed on top. In return the flank passes some traced lines at a distance: 5 mm in the middle, and the belt line by up to 35 mm
  at its ends.
- **Estimated:** track, paint colours, how high the folds are and how deep the lamps, where the wipers rest.
- **Invented:** underside, wheel wells, discs, calipers, lining, seats. The tyres carry their size and no maker's name. **Missing:** roof rails.
- **Costs** about 255,000 triangles and 9 MB, and 5783 triangles for the copy beyond 34 m.

Made by `recipes/cars/vinfast_vf8`.
