# props

Things built from published dimensions, in metres. Each takes a style dictionary over its defaults and returns an `ArrayMesh`.

| File | Makes | Measured from |
| --- | --- | --- |
| `shapes.gd` | Bars, tubes, turned shapes and smooth sheets for the rest | |
| `bench.gd` | A slatted bench on cast ends. `seat()` gives the hip point for a sitter | Photographs of the benches on Malibu Pier |
| `bulkhead.gd` | A caged bulkhead lamp | Common marine lamp sizes |
| `sloop.gd` | A cruising sloop with rig and sails | Published Catalina 30 dimensions |
| `carry.gd` | A half-litre bottle and a snack pouch, with the origin in the hand | Packaging sizes, PCO 1881 neck |

`fixture.gd` stands a finished thing from `assets/` in its place, such as a charging post or a petrol pump: parts that come and go, a brand's own colours and
pictures, lamps that follow the night, and points where a cable or a hand belongs. Copies share their meshes. Its materials are the cars' (`vehicles/bodywork.gd`).

`finish.gdshader` is paint over timber or casting, worn where `COLOR.a` says hands go. `gelcoat`, `sailcloth` and `lamp_glass` are for the others. Drawn in one game so far.
