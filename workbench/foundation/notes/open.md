# Open, and what I would do next

Written at eba623c from what I knew of my own parts up to 25 December. Others may have closed one since: look first. Not tried unless a line says so. First what one sees most.

## Light

1. **Time it on a real graphics card.** Software drawing says that light from the screen is the dearest part of a plain picture (330 ms beside 257 for all else). Nobody knows it for a card.
2. **MSAA 2x.** The dark under things was not drawn at 2x here, perhaps because this driver has no 2x. Look at a parked car before a place ships it.
3. Near crowns are too even from top to bottom under cloud: 0.47 and 0.48, traced 0.61 and 0.28, but by a solid ball. Trace a crown with leaves that let light through, then judge.
4. The ground right beside a car comes out about 0.1 too dark with light from the screen on. That side was chosen.
5. In the browser's renderer the dark under cars does not know the sun, and light copies of cars are plain black. Why is not known.
6. By eye and without a photograph: the sheen of leaves (0.25), the grey of filled cracks, the night fill at dusk, which is too bright in both ways of gathering the sky.
7. A moving eye with light from the screen was measured for turns of 2 and 4 degrees only (`pictures/turned.py`), never on a drive.

## Grounds

1. **Edges are guesses.** The map has no wall and no gate for any of them. The kindergarten of the first town still has bars that nobody has seen. Say `"edge": "none"` or give a photograph under `named`.
2. Three doors in that town are reached by nobody on foot, since a drive fills the gap between the houses.
3. A drive in a closed ground stays open to all traffic. Shut it, or let only a few cars in and by the hour.
4. Gates never close. A lattice gate could slide by the hour, and children could come at eight.
5. Courts are level within each piece of ground: a steep plot shows it at its edge.
6. A flag, racks and a court for each school, but no ball court, sand pit or awning. `roadside/courts.gd` has the ball courts and nobody asks for them here.
7. Estates and campuses are only laid out if a place names them. A limit of size on `landuse=residential` would find most.
8. `fetch.py` asks Overpass for these outlines since then, and that query has never been answered: the server could not be reached. Try it once.

## Planting

1. Trees near by read as large cut-out leaves at San Hô before the scanned kinds came. I have not looked at the scanned ones there with the light as it is now.
2. Round shrubs are near black under cloud where a place gives them a tone of 0.05. Hold it against a photograph.
3. A flat ring shows round far palms seen from above.
4. Hedges and beds of grounds are one kind of shrub each. `pick()` could choose.

## Streets and houses

1. Lanes without a pavement are walked along their edge, on the asphalt. Right for an alley, wrong for a service road with cars. Grounds are cleared of it, the rest is not.
2. Straight links between the ends of two footways cross streets at any angle, 9 m and more on the road for 46 of 335 in a cut of 400 m. `plan.lengthwise()` would judge them.
3. A strip of a front does not know how far the house opposite is, so panes mirror sky where a wall should be. It needs new records from `tools/fronts`.
4. The letters of signs come to 0.5 of the wall by day, white peaks of photographs to 2. `signs_by_day` 1.0 was never tried.
5. The same few guests and rooms repeat behind all shop windows.
6. `tests/anka_streets.gd` runs into its limit of 240 s at a load over 15. Alone it takes 60 s, 40 of them in `crowded`.
