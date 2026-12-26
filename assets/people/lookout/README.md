# Ten people who stand about

Five women and five men who look round, talk, listen or take a picture: visitors at a lookout, a queue, a corner. For three metres and further. Their mouths do not move and
their clothes do not fold, so whoever the player speaks with needs more than this.

```gdscript
visitors.set_down([{"at": [12.0, 4.5], "yaw": 1.2, "who": "f17", "habits": {"stand": 3, "look": 2, "picture": 1}}], "res://assets/people/lookout", town.footing)
visitors.step(delta, eye)          # every drawn frame
```

| | |
| --- | --- |
| `f17`, `m01`, `m16` | `stand`, `look`, `look2`, `picture`. A telephone in the right hand all the time |
| `f03`, `f08`, `f12`, `f13`, `m04`, `m06`, `m09` | `stand`, `look`, `look2`, `talk`, `listen`. Put two or three together, a metre apart, turned to each other |
| Each | 4,700 to 6,400 triangles in one draw, 0.7 to 1.6 MB |
| Origin | On the ground between the feet, -Z ahead, metres, as tall as the original |

- Bodies, clothes and motions are those of [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox). The motions were recorded from people. Nothing of them is made up, except the half second that leads into the stance.
- `f03`, `f08`, `f13`, `m04`, `m06` and `m09` can also walk, 1.3 m/s the women and 1.4 m/s the men: `people/walking.gd`. Their recipe has `walk`.
- The telephone is a plain dark slab of 147 x 72 x 8 mm, a usual size.
- Two who talk do not know of each other: at times both talk.

Another person or motion: [tools/people](../../../tools/people).
