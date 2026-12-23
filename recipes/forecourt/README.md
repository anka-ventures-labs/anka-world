# Forecourt recipes

Fixtures built from measures of photographs. No photograph and no downloaded mesh ends up in the result.

1. `photographs.json`: where the pictures are, who took them, under which licence, and what sets the scale.
2. `measure.py`: corners marked in each picture. `tools/solids/measured.py` finds the cameras and the measures together. With the pictures at
   hand it also flattens them into drawings, from which places on a face are read. Writes `measures.json`.
3. `build.py OUT`: the shape as rules over those measures (`tools/solids/field.py`, `tube.py`, `lathe.py`), then `tools/vehicles/pack.py`. A minute each.
4. `godot --path . --script tools/solids/fixture_view.gd -- FOLDER OUT.png [CAMERAS.json]` to look at it, or to draw it as each photograph saw it.

```sh
export BLENDER=/path/to/blender
python3 recipes/forecourt/charging_post/build.py assets/forecourt/charging_post/body.glb.bin
python3 recipes/forecourt/fuel_dispenser/picture.py assets/forecourt/fuel_dispenser
python3 recipes/forecourt/fuel_dispenser/build.py assets/forecourt/fuel_dispenser/body.glb.bin
```

`fuel_dispenser/picture.py FOLDER PLACE.json` draws the same face with a place's own grades, prices, number and colours.

## What went wrong, so that it need not again

- **A guess held as a measure bends everything else.** The arch of the post's steel was first held near 1.2 m. The solver obliged by tilting two
  cameras, every marked corner still fitted within a few pixels, and the arch came out at 1.2 m. It is at 1.32 m. What gave it away was the finished
  model drawn through the solved cameras: its top was 40 pixels off in a place where nothing had been marked. So mark both ends of what you want to
  know, and always make that comparison.
- **Pictures from the front do not hold depths.** Take them from another source and say so.
- **Two pictures of the same thing at two places are worth more than ten of either.** The two dispensers wear different colours and agree in every joint.
