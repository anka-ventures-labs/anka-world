# Where real things come from

What earlier places used, how, and under which terms. Read the terms again at the address before the first use:
they change, and one collection can hold several. Record each use in the place's `CREDITS.md`.

**Used** means a place shipped with it. **Not used yet** means the terms were looked up in December 2026 and nobody here has worked with it.

## Ground, roads and buildings

| Source | Gives | Terms | Experience |
| --- | --- | --- | --- |
| [OpenStreetMap](https://www.openstreetmap.org/copyright), as vector tiles from [OpenFreeMap](https://openfreemap.org/) | Streets with class, direction, bridge and tunnel level, building outlines, water, parks, names, everywhere | ODbL: credit, and share a derived database alike | Used. Zoom 14 tiles hold about 0.6 m of detail. Dated snapshots expire, so keep the tiles you built from. Heights are mostly guesses |
| OpenStreetMap through [Overpass](https://wiki.openstreetmap.org/wiki/Overpass_API) | The same with every tag: lanes, turns, widths, storeys, lights, crossings | ODbL. The server is shared: ask rarely, for small boxes, and keep the answer | Used by `tools/streets`. Better than tiles for streets. Few widths and heights anywhere. Pavements are often drawn as lines of their own |
| [Microsoft building footprints](https://github.com/microsoft/GlobalMLBuildingFootprints) | Outlines, some heights | CDLA Permissive 2.0 for the release used. Check yours | Used where OpenStreetMap was empty |
| [Google Open Buildings](https://sites.research.google/open-buildings/) | Outlines in Africa, Latin America, South and South-East Asia | CC BY 4.0 or ODbL, your choice | Not used yet. Its height product is a separate dataset. Check its terms and cover |
| [Overture Maps](https://docs.overturemaps.org/guides/buildings) buildings | OpenStreetMap, Microsoft, Google and Esri outlines in one | ODbL | Not used yet. Height only where a source had it. Outlines from pictures are less exact |
| [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) | Bare ground at 1 m and lidar points, United States | Public domain | Used, also for single boulders: `tools/measuring/lidar.py` reads the [points](https://usgs.entwine.io) of any box in seconds. The best ground there is. Other countries' mapping agencies may have the like |
| [CoNED](https://www.usgs.gov/special-topics/coastal-national-elevation-database-applications-project) of USGS and [CUDEM](https://www.ncei.noaa.gov/products/coastal-elevation-models) of NOAA | Land and seabed in one model, 1 m and 3 m, coasts of the United States | Public domain | CoNED used for Malibu's beach and bed: `tools/measuring/ground.py` reads the part you need [over the network](https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/dem/). CUDEM not used yet. For other seas EMODnet (Europe) and GEBCO (400 m) |
| [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) | Heights everywhere, 10 to 30 m | Mixed, see its [credits](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) | Used for far ridges. Too coarse for a street |
| [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/) | Heights at 30 m, nearly everywhere | Free under its own licence, with a notice to print | Not used yet. It is the top of roofs and trees, not the ground. In a dense city it is no street level |
| [PLATEAU](https://www.mlit.go.jp/plateau/) | Measured city models of Japan | Public Data License 1.0 | Tried on one district |
| [NAIP on Microsoft's Planetary Computer](https://planetarycomputer.microsoft.com/dataset/naip) | Aerial photographs of the United States at 0.3 to 1 m, one every two or three years | Public domain | Used for a car park: its outline, its paint and, over four years, its stains. At Bixby Creek for the ground's colour and, with its infrared, for what is green |
| [NOAA Digital Coast imagery](https://coast.noaa.gov/digitalcoast/data/coastalimagery.html), files at `coastalimagery.blob.core.windows.net/digitalcoast` | Aerial photographs of the coasts of the United States of many years, read over the network. `CoastalCA_2009_1168` shows all of California's coast at 0.3 m between August and November 2010, `LagunaPointCA_MHW_RGBN_2024_13811` the south at 0.25 m | Public domain or CC0, said for each set | Used for who is on Malibu's beach on a summer's day. **Look up the date**: the 2024-25 set was partly flown after the fires of January 2025 |
| [NOAA Emergency Response Imagery](https://registry.opendata.aws/noaa-eri/), files at `noaa-eri-pds.s3.amazonaws.com` | Aerial photographs after storms, floods and fires in the United States, laid true, down to 7 cm a pixel, read over the network | Public domain (NOAA) | Used: 2.7 km of Malibu's highway of 28 January 2025, its surface and every word on it. The finest there is where there has been a disaster. `2025_California_Fires/20250128a_RGB` is cut into sheets of 45 seconds of arc, named by their north-west corner. It shows the place as it was that week: soldiers, lorries, mud, burnt houses. Nothing of people or homes belongs in a game |
| [USGS 3DEP lidar products](https://planetarycomputer.microsoft.com/dataset/group/3dep-lidar) on the Planetary Computer | Heights of plants and houses above the ground (`hag`), bare ground (`dtm`), 2 m, United States | Public domain. Needs a free token, `sign` in the plan | Used for 21,800 trees and the scrub of Bixby Creek. Bridges count as tall plants, cliffs too, and nothing below knee height shows |
| [Caltrans Standard Plans](https://dot.ca.gov/programs/design) 2024 with the revisions of April 2025, sheets ES-4B, 4C, 5C, 6A and 7E | Sizes of Californian signal heads, buttons, lamps, posts and masts with their arms | Facts and numbers. Do not copy the drawings | Used for `streets/signal_standards.json`. Other states and countries publish theirs. The timing follows the MUTCD (mutcd.fhwa.dot.gov) |
| Caltrans Standard Plans 2024, sheets A87A and A88A | The section of kerb and gutter A2-6, driveways, ramps and their bumps | Facts and numbers. Do not copy the drawings | Used for `streets/kerb_standards.json` and `streets/kerb.gd` |
| [National Bridge Inventory](https://geodata.bts.gov/datasets/national-bridge-inventory/about) of the Federal Highway Administration, by the [map service](https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0) of the Department of Transportation | Every road bridge of the United States from 6 m on: year, kind, spans, longest span, length, widths, place | Public domain | Used by `tools/streets/crossings.py`. The place is good to some 30 m, the lengths to a decimetre. It does not say where columns stand or how a railing looks |
| [Sentinel-2](https://planetarycomputer.microsoft.com/dataset/sentinel-2-l2a) true colour | The whole earth at 10 m, every few days | Free. Print "contains modified Copernicus Sentinel data" and the year | Used for hills from 2 to 24 km away. Pick a clear day in the season of the nearer photograph |
| National orthophotos, such as [USGS imagery](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer) | Colour of the ground, roof shapes, what stands where | Per publisher | Used for hill colour and for placing things |

## Photographs that measure

| Source | Gives | Terms | Experience |
| --- | --- | --- | --- |
| [Wikimedia Commons](https://commons.wikimedia.org/) and [Openverse](https://openverse.org/) | Photographs of nearly everything from many sides | Per picture | Used: 43 of them measured the Model Y, 8 a charging post and a petrol pump. Full size keeps the lens data. Their servers refuse a hurried reader: one request every few seconds, and 1280 pixels where that is enough |
| [Mapillary](https://www.mapillary.com/) | Street pictures with position and direction | CC BY-SA. Data derived from it carries conditions of its own | Not used yet. Good for frontages, widths and signs |
| [iNaturalist](https://www.inaturalist.org/pages/api+reference) | Which plants and animals grow and live at a place, with photographs of them | Per picture: take CC0 and CC BY. Most are CC BY-NC. What grows in gardens and streets is recorded as well, but only `captive=any` counts it. The API asks for no more than about one request a second | Used for the plants of a beach: sightings within 6 km said which grow there, four photographs gave the leaves. A count says what people noticed, not how much there is |
| Your own pictures and video | Exactly what is missing, at a known distance with a ruler in view | Yours. Faces and number plates stay private | Best of all. Film a walk and a drive for pace, cadence and light |
| Makers' specifications and owner's manuals | Sizes, tyre marks, clearances | Facts may be used. Their pictures may not be passed on | Used. Three known lengths fix the scale of a set of photographs |
| Standards and building codes | Kerbs, rails, steps, signs, lamp posts, lane paint | Facts | Used. Each country has its own |
| Stock footage pages | How people move, time and lean | Usually view only | Used to time getting in and out of a car |

## Surfaces, things and skies

| Source | Gives | Terms | Experience |
| --- | --- | --- | --- |
| [Poly Haven](https://polyhaven.com/license) | Scanned materials with real sizes, props, sky photographs | CC0 | Used for most surfaces, plants, props and every sky. `tools/polyhaven.py` finds, brings, pins and credits them. With `--heights` also a surface's relief, whose depth in metres `tools/measuring/relief.py` works out |
| [ambientCG](https://docs.ambientcg.com/license) | Materials | CC0 | Used for leaves and fronds (LeafSet, Foliage, PineNeedles). Some materials are scans and some are made, and only a scan is evidence |
| [PD12M](https://huggingface.co/datasets/Spawning/PD12M) | 12 million photographs and pictures with captions, address, licence and holding collection for each | Each public domain or CC0, the list itself CDLA-Permissive-2.0 | Used to measure 314 hands on weapons and tools, `tools/weapons/hand_poses.py`, and to count the cracks in two broken panes, `breaking/patterns.gd`. Search the captions: they say what is seen and seldom a model's name. People can be recognised, so the photographs stay out of Git and out of builds |
| [Khronos sample assets](https://github.com/KhronosGroup/glTF-Sample-Assets) | Test models | Per model | Used once |
| [Sketchfab](https://sketchfab.com/), and its open models by [Objaverse](https://huggingface.co/datasets/allenai/objaverse) without an account | Cars, furniture, nearly anything | Per model. Take CC0 and CC BY only | Used for five cars in traffic and 41 sources of the weapons, `tools/weapons`. Maker, page and licence stand inside each file, textures are 1K, and Sketchfab itself refuses scripts. Of some twenty cars looked at, most were left: ripped from a game or put together from others' work under a free licence that was not theirs to give, or poor. One of 40 weapons carried a game's file names and was left too. The names of parts and materials tell. Sizes are off by up to a fifth: scale by a published length |

## People and motion

| Source | Gives | Terms | Experience |
| --- | --- | --- | --- |
| [MakeHuman](https://static.makehumancommunity.org/about/license.html) core assets and packs | Bodies, hair, clothes, teeth, eyes | CC0 for the packs used. Community add-ons differ | Used |
| [CMU motion capture](http://mocap.cs.cmu.edu/faqs.php) | Walking, running, sitting, and much that is hard to find elsewhere: getting up from the ground, limping, falling from a pulled rug, stumbling | Free to use and change. They ask for a line of thanks, see `assets/walkers` | Used for walking and running, and for get-ups and hurt walks. [As BVH](https://github.com/una-dinosauria/cmu-mocap) with an index one can search |
| [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) | Adult bodies with skeletons, and captured clips: sitting down, standing up, turning, opening a door | MIT | Used for the cast, for getting in and out of a car, for the drivers in `assets/people/rocketbox` and for who stands about in `assets/people/lookout`, and for `assets/walkers` |

## Crashes

The US government tests new cars and publishes each report with measurements and photographs: `https://nrd-static.nhtsa.dot.gov/reports/vehdb/v10000/v11200/v11288R001.pdf` is test 11288, a Model Y. Look for *crush profile*, *vehicle profile
measurements* and *post-test observations*. Used here: 11288 (front, 56.6 km/h), 14439 (front, a car that got deeper), 10083 (side), 5088 (rear). Numbers only. The photographs show dummies, plates and the laboratories' people and
stay out of Git: reference only. The mean strength of 2,072 cars is from J. S. Held, *Vehicle frontal crush stiffness coefficients trends*, as quoted by a search: the site refuses scripts, so the page itself was not read.

Of cars that hit houses no such series was found that could be read from here. The engineers' rule that brickwork over an opening bridges it but for a triangle of 45 degrees, given wall enough beside and above, is taken from summaries of a search, not from a book.

## Sound

| Source | Gives | Terms | Experience |
| --- | --- | --- | --- |
| [FSD50K](https://zenodo.org/records/4060432) | 51,000 labelled recordings | **Per clip**. Take the CC0 ones | Used for 51 sounds, shared in `assets/sounds/everyday`, and for the waterfall in `assets/sounds/falling_water`. Freesound itself refuses scripted downloads, this set is made for reuse |
| [iNaturalist](https://www.inaturalist.org) | Animals recorded by whoever saw them, with place and day, checked by others ("research grade") | **Per sound**. Take the CC0 ones | Used for the nine birds in `assets/sounds/central_california`. The API filters by licence, kind and distance: `observations?sounds=true&sound_license=cc0&lat=..&lng=..&radius=..`. Take .wav only. Phones hiss: compare a call with what is around it before taking it. Its counts of sightings near a place say roughly how common a kind is, less so for one that hides |
| [Gunshot/Gunfire Audio Dataset](https://zenodo.org/records/7004819) | Pistol, revolver, pump shotgun and .223 rifle, 2,100 clips from many microphones | CC BY 4.0 | Used for all four, in `assets/sounds/guns`. The phones are clipped, the MiniDSP array mostly not, but many of its takes cut to silence 20 to 200 ms after the shot. 1.6 GB in one archive, from which `tools/sound_bank.py` takes single files |
| Your own recordings | The place's real voice | Yours | Not used yet. Nothing else has the right street in it |

## Air, sun and sea

| Source | Gives | Experience |
| --- | --- | --- |
| Latitude and date | Sun and twilight, solved by `lighting/atmosphere.gd` | Used |
| [AERONET](https://aeronet.gsfc.nasa.gov/) | Haze as aerosol depth, by month, near most big cities | Not used yet. Haze is the one number about the air worth measuring for a new region |
| Published measurements | Wave slopes, water reflectance, traffic noise in dB(A) | Used, named in the modules |
| Tide tables and buoys | Swell height, period, tide | Per agency |

## How a source becomes part of a place

1. Read the terms at the maker's own page. Free to download settles nothing.
2. Save the original outside Git with its SHA-256, and a row in `CREDITS.md`.
3. Align it: its own frame, units, datum and date, then the place's metres.
4. Sample it with a script that anybody can run again. Commit script and result.
5. Check the result against a number that was not used to make it.
