# A VinFast Minio Green, as a Green SM taxi

Everything but its colours is in [recipes/cars/vinfast_minio](../vinfast_minio). Its folder in `assets/cars` builds on that car's and holds only the parts that differ, with their traced shade.
Make it again after every new build of the Minio Green:

```sh
PYTHON=~/car-env/bin/python BLENDER=/path/to/Blender sh recipes/cars/vinfast_minio_taxi/build.sh ~/minio-taxi-build
```

The sides carry bars where the company has its sign and telephone number, placed as on the taxi that was photographed. No mark and no lettering is copied. In the build they are the finishes `decal` and `signal`. `paints.json` holds the cyan.
