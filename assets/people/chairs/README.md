# Six people who sit

Three women and three men on a chair, a bench or a wall. They breathe, look round, ease their legs and talk with their hands. For three metres and further: their mouths do not move and their clothes do not fold.

```gdscript
visitors.set_down([{"at": [12.0, 4.5], "yaw": 1.2, "who": "chairs/f03", "habits": {"sit": 3, "rest": 3, "look": 2}}], "res://assets/people", town.footing)
```

| | |
| --- | --- |
| All | `sit`, `rest`, `look`, `ease`, `talk` |
| Origin | On the ground **under the hips**, -Z ahead, metres. The feet are 0.4 to 0.6 m ahead of it |
| Seat | 0.46 m high, `seat` in the sheet: [height of the underside, how far ahead of the origin it is]. That is a camp chair, a park bench or a café chair |
| Each | 5,300 to 6,700 triangles in one draw, 1.6 MB |

- Bodies, clothes and motions are those of [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox). The actors sat on a chair 8 cm higher: hips were lowered and knees bent for it, feet stayed.
- They bring no chair. `props/beach.gd` has a folding one that fits, `props/bench.gd` tells where its seat is.
- Rocketbox has nobody who lies down or wears swimming things. A beach of them looks like a mild day.

Another person or motion: [tools/people](../../../tools/people).
