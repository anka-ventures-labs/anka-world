# Display

Sharp pictures on dense panels for the price of ordinary ones.

A Retina Mac has two pixels to a point each way. With `allow_hidpi` off, the
system stretches one pixel over four and everything looks soft: type, faces,
distant buildings. Drawing every pixel takes two to three times as long.
`panel.gd` gives the window the whole panel, draws 3D at one pixel a point as
before, and rebuilds the rest with MetalFX spatial, or FSR 1 elsewhere. 2D
drawing is at full resolution. Ordinary screens are left alone.

```gdscript
const Panel_ = preload("res://addons/anka_world/display/panel.gd")
# project.godot: display/window/dpi/allow_hidpi=true
Panel_.fit(get_window(), Vector2i(1280, 720)) # window size in points
```

A Mac export needs `application/high_res=true` in its preset as well. Either
setting alone leaves the app stretched, and a run from the editor hides it.

Use `canvas_items` stretch so the interface keeps its size. Godot biases
texture detail for the upscaler by itself. A viewport of your own, such as a
mirror, keeps its own settings.

## Cost

MacBook Air M2, 2560 x 1664, four Malibu views, median frame time against
1280 x 720 stretched by the system, with other work running on the machine:
1.6 to 3.1 ms more, of which about 1 ms is the taller picture. Every pixel
drawn: 28 to 37 ms more. MetalFX temporal at the same scale costs 5 to 6 ms
more. Its edges are calmer, but type and faces were softer.

## Limits

The upscaler sharpens what is there, including stair steps on very bright
edges. More multisampling (4x) adds about 1 ms and helps little with those.

`tests/anka_display.gd` checks the plans headless, and a real window when
there is a display.
