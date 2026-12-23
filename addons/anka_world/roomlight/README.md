# roomlight

Shows light that [tools/roomlight](../../../tools/roomlight/README.md) baked, the same in Forward+ and in the Compatibility
renderer that browsers use.

- `lit.gdshader` is a plain painted surface. Set `tint`, `light_page`, `tint_page`, `light_scale`, `sky_light` and `lamp_light`.
- `roomlight.gdshaderinc` is for finishes of your own. `room_light()` returns sky, lamps, pools, the colour of the bounce and how
  open the place is. `to_emission()` undoes two errors of the Compatibility renderer, which shows dark light too dark.

The mesh needs the baked `UV2`. Load the pages lossless, linear and without mipmaps. Day, evening and night are values of
`sky_light` and `lamp_light`, not other pictures.

`tests/anka_roomlight_views.gd` draws every face of a baked room on a real renderer and compares the pixel with the number that
was baked. Both renderers stay within one step of 255.

Sun, mirrors and gloss are not in the pages. Moving things keep the light of the place they were baked in.
