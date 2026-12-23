# Ten people at the wheel

Five women and five men who drive the cars of the traffic. Seen through glass from two metres on, up to 80 m. Not for close by: nobody blinks or speaks.

```gdscript
fleet.drivers = Fleet.people("res://assets/people")    # one of them in every car. streets/ride.gd does it by itself
car.open("res://assets/cars/volvo_s90", {"driver": "res://assets/people/rocketbox/f05"})
```

| | |
| --- | --- |
| Each | About 5,000 triangles in one draw, 0.35 MB, one picture of 1152 x 400 |
| Seat | A mesh of its own, `chair`. It stands behind the driver and at the empty place |
| Origin | Between the eyes, -Z ahead, metres |
| Moves | The head, round the neck. The rest is still, so the hands stay where they are when the car turns |

- The people are the real scans and drawings of [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox), in their own clothes and proportions.
- The pose is a judgement, from how cars are laid out: back 24 degrees, wheel 46 cm ahead of the eyes and 31 cm under them. It was looked at in six cars.
- The wheel is a plain one, the same in every car.
- Everybody drives with both hands. For a car driven from the right the same person moves over.

Another pose or another person: [tools/people](../../../tools/people).
