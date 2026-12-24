# VinFast VF 3

A tiny square two-door of Vietnam's streets, on sale since 2024. 3.21 m long, 1.68 m wide without its mirrors, 1.62 m high. With a cabin for whoever drives it.

```gdscript
car.open("res://assets/cars/vinfast_vf3", {"throws": false, "paint": sheet.paints["Rose Pink"]})     # vehicles/car.gd
car.open("res://assets/cars/vinfast_vf3", {"inside": true})                                          # the player's own
```

`streets/ride.gd` and `Fleet.beside()` find it by themselves once it lies beside the player's car. `paints` holds the seven colours that VinFast sells in Vietnam: Summer Yellow, Rose Pink and
Sky Blue under a white roof, Infinity Blanc, Zenith Grey, Solar Ruby and Urban Mint with a roof of the same colour (`"also": {"roof": "same"}`). A `pigment` alone leaves the roof white.
The doors open. `cabin.glb.bin` is read with `inside` only, so traffic stays as light as before.

- **Measured** in 12 photographs: seams and edges to 1 to 5 mm, the outline of roof and bonnet mostly within 15 mm, at worst about 30. The scale is the published wheelbase and two number plates.
- **Cabin:** dash, screen, vents and wheel measured in four photographs, seats and doors read off one, colours by eye. Floor, pedals, linings, belts and boot are guesses.
- **Estimated:** the ends to 2 cm, depth of lamps and recesses, colours by eye from photographs. **Invented:** underside, wheel wells, what is behind the glass.
- Number plates: 520 by 110 mm in front, 330 by 165 mm behind, as in Vietnam. The place brings the picture. Its lamps are halogen, and there are none by day.
- Built by `recipes/cars/vinfast_vf3`, where the numbers and the photographs' makers are.
