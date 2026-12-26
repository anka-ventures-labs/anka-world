# The lead's tools

Written on a Linux machine with four cores and no graphics card. `BENCH` is a folder for work, `WANDERLUST` and `ATUM` are the checkouts. They are kept to be read and taken apart, not to be run blindly.

| File | What it does |
| --- | --- |
| `suite.sh CHECKOUT OUT` | Atum World's whole suite in groups beside each other, without `anka_everyday`, which fails as root. One log each, `OUT/done` at the end |
| `timed.sh CHECKOUT OUT` | The same with a stopwatch round every command: put wrappers called `python3` and `godot` first in `PATH` that write how long the real one took to `$TIMES` |
| `render_queue.sh ARGS` | Godot with a software renderer, in lanes: one large place at a time, and only with enough memory free |
| `freeze.sh MESSAGE LOG` | Takes `hanoi/` as it lies there into a commit, lays that out in a second checkout and runs the place's nine checks on it, so that work can go on meanwhile |
| `syncA.py CHECKOUT COMMIT` | Brings a checkout to a commit without touching what somebody changed in it: merges, or names what it left |
| `update_from_published.sh` | The owner's way: the published version, built, then pulled and built again. It found that a build left changes in Git which refused the next pull |
| `copy_reach.gd` | How far each light copy of a car reaches on both sides, against its body. It found mirrors that had been thinned away |

What went wrong and is worth remembering: a clone that had not pulled made an update test worthless, so compare its commit with the one meant. After a change in plants the group `things` has to run as well as `country`, for the weights are checked there. The suite on GitHub ends after 15 minutes; it took 12 with six groups.
