# roomlight

Shows light that [tools/roomlight](../../../tools/roomlight/README.md) baked, the same in Forward+ and in the Compatibility
renderer that browsers use.

- `lit.gdshader` is a plain painted surface. Set `tint`, `light_page`, `tint_page`, `light_scale`, `sky_light` and `lamp_light`.
- `roomlight.gdshaderinc` is for finishes of your own. `room_light()` returns sky, lamps, pools, the colour of the bounce and how
  open the place is. `to_emission()` undoes two errors of the Compatibility renderer, which shows dark light too dark.

- `boxes.gdshaderinc` is for reflections in a room that is no single rectangle, see below.

The mesh needs the baked `UV2`. Load the pages lossless, linear and without mipmaps. Day, evening and night are values of
`sky_light` and `lamp_light`, not other pictures.

`tests/anka_roomlight_views.gd` draws every face of a baked room on a real renderer and compares the pixel with the number that
was baked. Both renderers stay within one step of 255.

## Reflections in an L-shaped room

A reflection box fits one rectangle. Where each surface knows only its own, a glossy floor shows a hard edge from one rectangle to the next. Give a finish its own box and up to three that
touch it, and let them mix over 0.6 m:

```glsl
float share = max(box_share(p, low[0], high[0]), .001);          // the surface's own box first
vec3 seen = texture(seen0, box_way(p, d, low[0], high[0], taken[0])).rgb*share;
if (count > 1) { float w = box_share(p, low[1], high[1]); seen += texture(seen1, box_way(p, d, low[1], high[1], taken[1])).rgb*w; share += w; }
seen /= share;                                                    // the same again for the third and the fourth
```

`p` and `d`, the place and the mirrored direction, are in the space of the boxes, so a room that stands askew brings its own matrix. `taken` is where the box's picture was taken.
[neighbours](../../../tools/roomlight/README.md) finds which boxes touch. `tests/anka_roomlight_boxes.gd` holds a whole finish that does it, and draws an L-shaped flat and a hall with
three bays in either renderer.

You bring the pictures: cube maps, or an atlas of your own, since only a direction is needed. Nothing here bakes them. Godot's `ReflectionProbe` mixes too, but takes one picture of the light as it is, while a
player that fades sky and lamps wants one for each. Every box more is another texture and another read, only near a joint: in Mirasa 5 to 12% of a frame in an L-shaped room, on a software renderer.
Two rooms with a wall between them must not be told of each other.

## Limits

Sun, mirrors and gloss are not in the pages. Moving things keep the light of the place they were baked in.
