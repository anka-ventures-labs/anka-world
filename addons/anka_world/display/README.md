# Display

Sharp pictures on dense panels with a lower-resolution 3D pass.

A Retina Mac has two pixels to a point each way. With `allow_hidpi` off, the
system stretches one pixel over four and everything looks soft: type, faces,
distant buildings. Drawing every pixel takes two to three times as long.
`panel.gd` gives the window the whole panel, draws 3D at one pixel a point as
before, and rebuilds the rest with MetalFX spatial, or FSR 1 on other Forward+ devices. The fallback is bilinear. 2D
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

On macOS, Godot 4.7 fixes the backing scale at the highest display scale
present at launch. A window dragged to an ordinary monitor still uses that
backing scale, as do mouse deltas. Restart after connecting a denser screen
if it exceeds the launch maximum. See the [display server](https://github.com/godotengine/godot/blob/4.7.2-stable/platform/macos/display_server_macos.mm#L1508-L1534)
and [window delegate](https://github.com/godotengine/godot/blob/4.7.2-stable/platform/macos/godot_window_delegate.mm#L222-L251).

## Cost

MacBook Air M2, four Malibu views, uncapped offscreen mean frame time
on a busy machine. Rebuilding 2560 x 1664 from 1280 x 832 took 1.8 to
3.5 ms more than drawing 1280 x 720. This includes the taller picture.
The earlier measurements at native resolution and with temporal upscaling
used a timer that could count extra draws. Repeat before comparing costs.

## Limits

The upscaler sharpens what is there. The first release gave it raw stair
steps and a player saw them on every white railing and as outlines on water
glitter. `fit()` now turns on SMAA, which Godot runs after the tone curve and
before the upscaler, for 0 to 0.4 ms on an M2. With 4x multisampling as well,
thin lines such as plank gaps stop breaking into dots, for 1.2 to 2.6 ms.

Compared with a reference drawn at every pixel, while driving at 55 mph:

| 3D picture | Detail, reference = 1 |
| --- | --- |
| 2x multisampling | 1.19, over-sharpened |
| 4x and SMAA | 1.07 |
| MetalFX temporal | 0.64, soft, faint ghosts of leaves |

Temporal is the calmest in a still view and hides shadow sampling patterns.
It costs 3 to 5 ms more and loses fine detail in motion.

`tests/anka_display.gd` checks the plans headless, and a real window when
there is a display.
