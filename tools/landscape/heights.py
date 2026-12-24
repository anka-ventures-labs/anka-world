"""Heights on a grid as addons/anka_world/landscape/land.gd reads them, a fifth as large as plain numbers.

Every height is a whole number of `unit`, 1/256 of a metre, which numbers of 32 bits hold exactly. Where a coarse grid steps down a precipice, twice that or four times. What is written is how far each lies off the plane through its three neighbours to the west, north
and north-west: small numbers of 16 bits, deflated. After them comes a byte for every cell, one where somebody else draws the ground.
"""
import zlib

import numpy as np

UNIT = 1 / 256


def even(y): return np.rint(np.asarray(y, float) / UNIT) * UNIT


def pack(y, own):
    unit = UNIT
    while True:
        whole = np.rint(np.asarray(y, float) / unit).astype("i8")
        off = np.diff(np.diff(whole, axis=1, prepend=0), axis=0, prepend=0)
        # The first height stands for all of them, and may be thousands of metres.
        first = int(whole[0, 0])
        off[0, 0] = 0
        if np.abs(off).max() <= 32767: break
        unit *= 2
        if unit > 1 / 16: raise ValueError(f"A step of {np.abs(off).max() * unit / 2:.0f} m between two points: no ground is like that")
    return zlib.compress(off.astype("<i2").tobytes() + np.asarray(own, "u1").tobytes(), 9), {"unit": unit, "first": first * unit}


def unpack(what, data):
    """(heights, which cells somebody else draws)"""
    rows, columns = int(what["rows"]), int(what["columns"])
    raw = zlib.decompress(data)
    off = np.frombuffer(raw, "<i2", rows * columns).reshape(rows, columns).astype("i8").copy()
    off[0, 0] = round(what["first"] / what["unit"])
    return off.cumsum(0).cumsum(1) * what["unit"], np.frombuffer(raw, "u1", offset=2 * rows * columns).reshape(rows - 1, columns - 1)
