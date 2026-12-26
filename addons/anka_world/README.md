# The modules, and what stands on what

Each folder is a module. It may need others of its own layer and of the layers before it, never one of a later layer, and none ends in a circle. So a tree works without a road, and a place that wants only rooms can
read on past the systems. Whoever changes a module looks who needs it: `python3 tests/circles.py --who`, in the engine's repository. Without `--who` it reads this page and holds to it. To need is to name a file of
another module. Whoever is handed a thing and asks it something, as `audio/car_sound.gd` asks a car how far its windows are down, does not need its module.

A new module gets its row here, `| [name](name/README.md) | What it is |`. Which layer? One that serves whatever stands there, with light, weather, sound, picture, finish, measure, keys or feet, is a basic. One that
is about things of one kind, or of several that have nothing to do with each other, is a thing. One that joins several kinds and keeps them going is a system. What knows a name, a coordinate or a story belongs to the place.

What lies loose beside this page is no module, needs none, and is there for all: `origin.gdshaderinc` for patterns in a world that moves, `finite.gdshaderinc` for places on the horizon that have no value, `pictures.gd` for pictures from files, `threads.gd` for work on other threads, `matter.gd` with
`matter.json` for what things are made of, `underfoot.gd`, which says what may be asked of the ground, `blow.gd`, which says what a blow is and how whatever is hit answers, `surroundings.gd` for what paint and glass mirror, and
`lamplight.gdshaderinc` for the light of street lamps on whatever they reach.

## Basics

Light, weather, sound, picture, finish, measure, keys and feet, for whatever stands there.

| Module | Is |
| --- | --- |
| [audio](audio/README.md) | Recordings played where and when the thing happens |
| [camera](camera/README.md) | An eye that follows somebody through rooms |
| [display](display/README.md) | A sharp picture on dense screens |
| [dressing](dressing/README.md) | Finishes put on a model by the names of its parts |
| [environment](environment/README.md) | How much sky each spot sees, bounced light and lamps in rooms and under roofs, an eye that adapts, scanned surfaces |
| [interface](interface/README.md) | Keys and their hints, marks, saves, photographs |
| [interior](interior/README.md) | Light that comes in through glass, and furnished rooms out of a file |
| lab | Records of a camera, a picture, the time and the memory that a frame takes |
| [lighting](lighting/README.md) | Sun, sky, air and exposure from one model |
| [measuring](measuring/README.md) | What a finger points at, a tape between two points, and whether furniture fits |
| [roomlight](roomlight/README.md) | Light that was baked for a room |
| [walking](walking/README.md) | A body on foot, and its way round things |
| [weather](weather/README.md) | Rain, and what it wets |

## Things

What stands, grows, moves or is met, each for itself.

| Module | Is |
| --- | --- |
| [architecture](architecture/README.md) | Frames, panes, walls and lit windows for buildings whose shape is known |
| [breaking](breaking/README.md) | Panes, crates and walls that come apart where they are hit |
| [fronts](fronts/README.md) | Fronts and roofs for every building of a town |
| [handling](handling/README.md) | Doors, curtains, taps, seats and small things to pick up |
| [lagoon](lagoon/README.md) | Lakes, canals and pools with sloping shores |
| [landscape](landscape/README.md) | Ground from a grid of heights, as far as one sees |
| [outlook](outlook/README.md) | The view out of a window high up |
| [paving](paving/README.md) | The level ground of a town: asphalt, pavers, kerbs, lawn and road paint from one table |
| [people](people/README.md) | Skin, hair and clothes, and those who stand, sit and lie about |
| [planting](planting/README.md) | Trees, shrubs and lawn known by place and kind |
| [props](props/README.md) | Benches, lamps, boats, cables and beach things from their dimensions |
| [reacting](reacting/README.md) | People who feel it when they are hit |
| [roadside](roadside/README.md) | What stands along streets, on beaches and in parks, out of numbers |
| [shore](shore/README.md) | Sand that was walked on, and what the tide left |
| [stones](stones/README.md) | Scanned stones laid where a place has them |
| [vegetation](vegetation/README.md) | Wild plants and litter near the eye, from a map of cover |
| [vehicles](vehicles/README.md) | Whole cars, drawn, lit, sprung and driven |
| [water](water/README.md) | The sea, its ripples, and what floats |
| [weapons](weapons/README.md) | Guns, launchers, thrown things and blades |

## Systems

Several kinds of things, joined and kept going.

| Module | Is |
| --- | --- |
| [finish](finish/README.md) | A mapped town that opens with aged ground, weathered fronts, stocked shops, trees and litter |
| [onward](onward/README.md) | A road longer than one place, driven without a stop |
| [streets](streets/README.md) | A town out of a map: its lanes, its traffic, the player's car, its car parks and bridges, and the ground under all of them |

## The place

Stands on all of this and is not here: its map, names, story, rules and assets. `starter/` in the engine's repository is one that is ready to be filled.
