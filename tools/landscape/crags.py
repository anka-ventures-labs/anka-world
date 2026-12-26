"""Rock that a survey of plants took for trees: python3 -m tools.landscape.crags HIGH.npz TOPS.npz MAP_FOLDER

A sheet of how high plants stand ("3dep-lidar-hag") counts from a ground of its own, and that one is smoothed. It cuts off the tip of a crag, and a sea stack or a sharp headland then bears trees of fifteen metres
that are its own bare rock. Two things together tell: the surface that the same laser saw ("3dep-lidar-dsm") lies on the ground of the map there, and that ground juts out of what is around it about as far as
the tree is said to be high. Neither is enough by itself. On a wooded slope that surface runs metres too low in some surveys, and on many a ridge there are trees.
How much of a tree the surface shows is measured first, for each survey: all of it at Big Creek, half at Bixby Creek.

HIGH.npz and TOPS.npz come from tools/measuring/ground.py over one grid, with "fit": false and the sheets of the same surveys in the same order, TOPS with an `else` above every mountain, as no survey says nothing. MAP_FOLDER has heights.npz.
HIGH.npz is written anew. What is lower than a tree stays as it is. It is marked, so a second run leaves it alone. Needs numpy and scipy.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

from ..streets.build import surveyed
from ..streets.ground import Slope

TREE = 3.0      # metres. What is lower may be a bush, and nobody sees a bush of rock
AROUND = 22.0   # metres. Broader than that no filter takes a rock for a tree


def crags(high, tops, ground, step, survey=None):
    """How high plants stand, without the rock among them, and where that was. `survey`: by which one each point was seen, -1 where the two sheets are not of the same."""
    if survey is None: survey = np.zeros(high.shape, int)
    # Two surveys never lie in quite the same place, and on a slope that alone is metres of height.
    stands = tops - ndimage.minimum_filter(ground, 3)
    wide = 2 * round(AROUND / step / 2) + 1
    # Beyond the edge a slope goes on as a slope. Taken as level it would jut out.
    more = np.pad(ground, wide, "reflect", reflect_type="odd")
    juts = ground - ndimage.grey_opening(more, (wide, wide))[wide:-wide, wide:-wide]
    # Some surveys give the surface at the height of the tops, some at half of that, so each is its own measure.
    tree = (high > TREE) & (survey >= 0) & (tops < ground + 200)
    least = np.zeros(high.shape)
    for k in np.unique(survey[tree]):
        one = tree & (survey == k)
        least[one] = 0.5 * np.clip(np.median((tops - ground)[one] / high[one]), 0.2, 1)
    sure = tree & (stands < high * least) & (juts > high / 2)
    # Around the tip that filter goes down to its ground step by step. What is as bare there belongs to the rock.
    bare = tree & (tops - ground < high * least) & (juts > high / 8)
    rock = ndimage.binary_dilation(sure, iterations=max(int(AROUND / 2 / step), 1), mask=sure | bare)
    return np.where(rock, np.clip(tops - ground, 0, high), high), rock


def main(high, tops, folder):
    with np.load(high) as got: read = {k: got[k] for k in got.files}
    if "crags" in read: return np.zeros(read["height"].shape, bool)
    with np.load(tops) as got: over = {k: got[k] for k in got.files}
    if read["height"].shape != over["height"].shape or not np.allclose(read["at"], over["at"]) or not np.isclose(read["step"], over["step"]): raise SystemExit(f"{high} and {tops} do not cover the same ground")
    (x0, z0), step, (rows, columns) = read["at"], float(read["step"]), read["height"].shape
    made = surveyed(Path(folder))
    if made is None: raise SystemExit(f"{folder} has no heights")
    ground = Slope(made)(*np.meshgrid(x0 + np.arange(columns) * step, z0 + np.arange(rows) * step))
    # Where a sheet has a hole the next one fills it, and that is another year.
    if not {"source"} <= set(read) & set(over): raise SystemExit(f"{high} or {tops} does not say which survey saw what. Make them again with \"fit\": false")
    made, rock = crags(read["height"], over["height"], ground, step, np.where(read["source"] == over["source"], read["source"], -1))
    np.savez_compressed(high, **{**read, "height": made.astype("f4"), "crags": np.array(int(rock.sum()))})
    return rock


if __name__ == "__main__":
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    rock = main(*sys.argv[1:])
    print(f"{sys.argv[1]}: {int(rock.sum())} points of rock were no trees")
