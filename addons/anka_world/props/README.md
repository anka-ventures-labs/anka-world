# props

Things built from published dimensions, in metres. Each takes a style dictionary over its defaults and returns an `ArrayMesh`.

| File | Makes | Measured from |
| --- | --- | --- |
| `shapes.gd` | Bars, tubes, turned shapes and smooth sheets for the rest | |
| `bench.gd` | A slatted bench on cast ends. `seat()` gives the hip point for a sitter | Photographs of the benches on Malibu Pier |
| `bulkhead.gd` | A caged bulkhead lamp | Common marine lamp sizes |
| `street_lamp.gd` | A street lamp with a bent arm. `lens()` says where its light comes out | Height and arm of the lamps at Malibu's car park, off a laser survey. The head is a common size |
| `sloop.gd` | A cruising sloop with rig and sails | Published Catalina 30 dimensions |
| `beach.gd` | Parasols, towels, folding chairs, cool boxes and surfboards. `lay()` joins all within 40 m into one mesh | Common sizes. How wide a parasol is and which colours it has, an aerial photograph says |
| `carry.gd` | A half-litre bottle and a snack pouch, with the origin in the hand | Packaging sizes, PCO 1881 neck |

`fixture.gd` stands a finished thing from `assets/` in its place, such as a charging post or a petrol pump: parts that come and go, a brand's own colours and
pictures, lamps that follow the night, and points where a cable or a hand belongs. Copies share their meshes. Its materials are the cars' ([dressing](../dressing/README.md)).

`finish.gdshader` is paint over timber or casting, worn where `COLOR.a` says hands go. `gelcoat`, `sailcloth` and `lamp_glass` are for the others. Drawn in one game so far.

`cable.gd` is a cable, hose or rope between two ends. Give it a few points to be laid along and the height of the ground, and it falls, comes to rest within a
few seconds and then costs nothing. Until then it takes about 1.5 ms a frame for 6 m on an M2. It passes through walls and cars, so lay it round them: `Cable.around()` gives the
shortest way past a rectangle.
