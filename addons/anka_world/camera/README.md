# camera

`boom.gd` follows a person through rooms. It feels to both sides of the arm, so it shortens before a corner arrives instead of when it crosses, and it eases length and shoulder offset. Call `place()` once per drawn frame with a function that says whether a camera fits at a point. Call `reset()` before a cut.
