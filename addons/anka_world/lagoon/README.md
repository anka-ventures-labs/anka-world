# lagoon

Lakes, canals and pools with sloping shores and a bed that is seen as far as the water is clear. `tools/lagoon` cuts the shores from outlines, `lagoon.gd` dresses them.
For a coast with tides and surf use `shore/` and a sea of its own.

```gdscript
lakes.open("res://data/shores.glb.bin", kinds, "res://assets/scans")
```

A kind: `level` of the water, `bed` {scan, metres, tone, tiles}, `shore` {scan, metres, low, high, relief}, `loss` (share of red, green and blue lost in each metre), `body`
(what deep water sends back), `wind` in m/s and `lap` in metres. `shelf`, `depth` and `reach` are read by the tool.

The surface is opaque. Its colour is worked out: the bed where the bent ray meets it, light gathered by ripples, what is lost on the way down and up, then the mirror of the
sky by `water/surface.gdshaderinc`. So it needs no second picture of the scene and lies under fog, shadows and screen-space reflections like any ground. Thirteen waves,
each at its own true speed, fade out where a pixel cannot hold them.

**Limits.** Nobody can be seen under the surface, and nothing that stands in the water shows through it. It mirrors the sky alone unless the scene's environment draws
screen-space reflections. The bed is a slope from the shore, not a sounding. No waves from boats or swimmers.
