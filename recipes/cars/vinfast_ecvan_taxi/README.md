# A VinFast EC Van, as Green SM's delivery van

Everything but its colours is in [recipes/cars/vinfast_ecvan](../vinfast_ecvan). Its folder in `assets/cars` builds on that van's and holds only the parts that differ, with their traced shade.
Make it again after every new build of the EC Van:

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/vinfast_ecvan_taxi/build.sh ~/ecvan-taxi-build
```

The amber and the green band are laid on where one photograph shows them, and fall on themselves in a second. Bars stand where the van carries words, a telephone number and the company's sign: no mark and no lettering is copied.
They are the finishes `band`, `lime`, `dark` and `decal`. The bands' two colours are by eye. `paints.json` holds the cyan.
