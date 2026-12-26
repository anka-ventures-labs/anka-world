# The models that five cars were made from

Other people's whole cars, unchanged and only packed with `xz`, kept here so that these five can be built again if their addresses die. They lie on this backup branch alone, not in the engine: 111 MB that no game needs.

| File | Title and author | Page |
| --- | --- | --- |
| `defender_110.glb.xz` | "Land Rover Defender 110" by meeww | https://sketchfab.com/3d-models/land-rover-defender-110-5773ec04488b46148816b5f7a9f3f44f |
| `porsche_930.glb.xz` | "FREE 1975 Porsche 911 (930) Turbo" by Karol Miklas, as the file itself says. The recipe and the car's CREDITS.md name lionsharp (Lionsharp Studios) for the same page | https://sketchfab.com/3d-models/free-1975-porsche-911-930-turbo-8568d9d14a994b9cae59499f0dbed21e |
| `volvo_s90.glb.xz` | "Volvo S90 Recharge (Free)" by lazercar | https://sketchfab.com/3d-models/volvo-s90-recharge-free-9462b07c10244fd4a28d86846dc9e3a9 |
| `vw_t1.glb.xz` | "VW Van" by jesseroberts | https://sketchfab.com/3d-models/vw-van-718f8f0185bb4ce1b34242796b19418c |
| `wrangler_jk.glb.xz` | "Jeep Wrangler 3D Model" by Suyogmodak | https://sketchfab.com/3d-models/jeep-wrangler-3d-model-531f120594d946be8cd9d87b5095f856 |

All five: Creative Commons Attribution 4.0 International, https://creativecommons.org/licenses/by/4.0/, as each file states in itself. Fetched on 26 December 2026 from the Objaverse collection, https://huggingface.co/datasets/allenai/objaverse. The authors do not endorse the engine or a game. The makers of the real cars did not make, endorse or supply them.

```sh
cd masters/cars && xz -dk *.xz && sha256sum -c SHA256SUMS
python3 tools/vehicles/adopt.py recipes/cars/vw_t1/recipe.json masters/cars/vw_t1.glb OUT      # needs Blender: BLENDER names the program
```
