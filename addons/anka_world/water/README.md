# water

- `surface.gdshaderinc`: averages the ripples a pixel cannot show, so distant water is neither gravel nor streaks. Cox and Munk slopes, Bruneton mean Fresnel. Needs the wind speed and the pixel's width on the water.
- `float.gd`: rides a hull on the same wave formula the shader draws. One object per hull; call `ride()` every frame.
- `vessels.gdshaderinc`: lets the water mirror a few boats without a second render.
