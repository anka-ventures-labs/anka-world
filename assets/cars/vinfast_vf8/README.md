# VinFast VF 8 Plus, first generation (2022 to 2025)

The electric SUV of Hanoi's streets and taxi ranks: 4.75 m long, 1.93 m wide, 1.67 m high. For the road, the kerb and the player: its front doors open, and it has a cabin with the
wheel on the left.

```gdscript
car.open("res://assets/cars/vinfast_vf8", {"throws": false, "pigment": "#10342b"})     # vehicles/car.gd, for traffic
car.open("res://assets/cars/vinfast_vf8", {"inside": true})                            # the player's own
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `sheet.json` names VinFast's colours in `paints`. The plates take Vietnam's short
number, 330 by 165 mm: the place brings the picture.

- **Measured** in nine photographs and six pictures of VinFast's own papers. The solved corners miss their places in the pictures by 2 to 5 mm in the median.
- **Against VinFast's side drawing** the finished outline is within 11 mm for half of its length and 28 mm for nine tenths, against its front picture within 8 mm on both sides
  for half. The drawing from above is 33 mm shorter at the tail than the side drawing, over the whole width. Apart from that the rear corners follow it within 13 mm,
  but for the last centimetres at the side, which miss by up to 5 cm.
- **Surfaces** are fair sheets with few knots, and folds pressed on top. In return the flank passes some traced lines at a distance: 5 mm in the middle, and the belt line by up to 47 mm
  at its ends.
- **The cabin** is placed from six photographs, to about a centimetre at the screen, vents, gear keys and wheel. Doors and seats are within a few centimetres. Saddle brown is by eye.
- **Estimated:** track, paint colours, how high the folds are and how deep the lamps, where the wipers rest, how much light the screen gives back by night.
- **Invented:** underside, wheel wells, discs, calipers, floor, pillars, headliner, boot, the back seat's exact shape. The tyres carry their size and no maker's name.
- **Missing:** roof rails, the port behind its flap, the head-up display. Rear doors and tailgate do not open.
- **Costs** 135,000 triangles for the body, 189,000 triangles for the cabin, which only the player's own car reads, and 5,794 for the copy beyond 34 m. Parking sensors, the teeth in the
  daytime lamps, the cells of the reversing lamps and the letters on the tyres are in the cabin's file, so traffic does without them.

Made by `recipes/cars/vinfast_vf8`.
