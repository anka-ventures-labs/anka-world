# A VinFast Herio Green, as a Green SM taxi

The fleet version of the VF 5. Everything but its numbers is in [recipes/cars/vinfast_vf5](../vinfast_vf5). Its folder in `assets/cars` builds on the VF 5's
and holds only the parts that differ, with their traced shade. Make it again after every new build of the VF 5:

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/vinfast_herio/build.sh ~/herio-build
```

What photographs show to differ from the VF 5 Plus: black covers on 16 inch wheels, the name on the tailgate, and on the taxis the post between the doors in
the body's colour and a sign on the roof. Bumpers, lamps and body are the same. The sign is plain here, and no firm's mark is copied: a place hangs its own words.

In the build the taxi's own things have nodes of their own: `name_chrome` (the VF 5 has one too, with its own name), `post_paint` and `post_gap`, `sign_sign` and
`sign_signband`, and in each wheel `cover`, `black` and `rubber` in place of `rim`, `metal`, `black` and `rubber`.
