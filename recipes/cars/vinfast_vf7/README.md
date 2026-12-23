# A VinFast VF 7 Plus AWD

**State: the way from lines to a loadable car works. The lines are placeholders.** `draft.py` wrote them from published
sizes and descriptions, because no photograph had arrived. Nothing in this folder is measured yet.

| File | What |
| --- | --- |
| `draft.py` | The placeholder lines, in the form that `measured/lines.json` will take |
| `sheets.py`, `body.py` | Large sheets, panels cut along traces, glass, wheels. A trace names its photograph, or a flat view in metres |
| `seats.py`, `dash.py`, `steering.py`, `tub.py` | The cabin, hung on the body's glass lines so that it follows them |
| `export.py`, `cabexport.py` | Traced light, the GLB files and the sheet |
| `build.sh` | All of it, in a folder of your choice |

## To make it the real car

1. Solve cameras with `photos.solve` (the nine grey frames first) and save them as `measured/cameras.json`.
2. Solve the lines named in `draft.py` with `photos.line` into `measured/lines.json`; give each trace its photograph's name and pixels.
   `build.sh` then takes these and leaves the draft alone.
3. Draw the sheets onto them with `Sheet.fit`, and onto outlines with `skim.fit`. Add folds with `crease.Creased`.
4. Replace the invented wheel, lamps, mirror, rear end and seats, put paints read from photographs in `measured/paints.json`, and compare with `tools/vehicles/look.py`.

Sizes and their sources: length, width, wheelbase and tyres are VinFast Vietnam's
([brochure](https://static-cms-prod.vinfastauto.com/statics/shared/10042026-Brochur-%20VF-7.pdf), read through search extracts),
the track is [Autocar India's](https://www.autocarindia.com/car-reviews/vinfast-vf7-road-test-review-440434).
