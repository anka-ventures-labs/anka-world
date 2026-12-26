"""Rock that a survey of plants took for plants: python3 -m tools.landscape.crags HIGH.npz TOPS.npz MAP_FOLDER

A sheet of how high plants stand ("3dep-lidar-hag") counts from a ground of its own, and that one is smoothed. It cuts off the tip of a crag, and a sea stack or a sharp ridge then bears trees of fifteen metres
that are its own bare rock. The surface that the same laser saw ("3dep-lidar-dsm") knows better: where it lies on the ground of the map there stands nothing.

HIGH.npz and TOPS.npz come from tools/measuring/ground.py over one grid, TOPS with an `else` above every mountain, as no survey says nothing. MAP_FOLDER has heights.npz.
HIGH.npz is written anew. Only what stands less than half as high as it says is put right.
Run twice it changes nothing more. Needs numpy and scipy.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

from ..streets.build import surveyed
from ..streets.ground import Slope


def crags(high, tops, ground):
    """How high plants stand, without the rock among them, and where that was."""
    # Two surveys never lie in quite the same place, and on a slope that alone is a metre of height. So the highest that was seen around a point has to be too low for it.
    rock = (high > 1.0) & (ndimage.maximum_filter(tops, 3) - ground < high / 2)
    return np.where(rock, np.clip(tops - ground, 0, high), high), rock


def main(high, tops, folder):
    with np.load(high) as got: read = {k: got[k] for k in got.files}
    with np.load(tops) as got: over = {k: got[k] for k in got.files}
    if read["height"].shape != over["height"].shape or not np.allclose(read["at"], over["at"]) or not np.isclose(read["step"], over["step"]): raise SystemExit(f"{high} and {tops} do not cover the same ground")
    (x0, z0), step, (rows, columns) = read["at"], float(read["step"]), read["height"].shape
    made = surveyed(Path(folder))
    if made is None: raise SystemExit(f"{folder} has no heights")
    ground = Slope(made)(*np.meshgrid(x0 + np.arange(columns) * step, z0 + np.arange(rows) * step))
    read["height"], rock = crags(read["height"], over["height"], ground)
    read["height"] = read["height"].astype("f4")
    np.savez_compressed(high, **read)
    return rock


if __name__ == "__main__":
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    rock = main(*sys.argv[1:])
    print(f"{sys.argv[1]}: {int(rock.sum())} points of rock were no plants")
