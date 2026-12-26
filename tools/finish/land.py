"""What lies in every square of a town that tools/streets has built, as pictures from above.

x is east, z is south, metres from the middle of the map. Needs numpy and opencv.
"""
import json
import math
import struct
import zlib
from pathlib import Path

import cv2
import numpy as np

FINISH = ["", "road", "pavement", "path", "kerb", "ground", "grass", "wood", "sand", "water", "house"]
CODE = {name: i for i, name in enumerate(FINISH)}
SAME = {"line_centre": "road", "line_edge": "road", "line_lane": "road", "line_stop": "road", "zebra": "road", "roof": "house"}


def section(path):
    """{finish: [(corners, triangles)]} of one section of the town."""
    data = path.read_bytes()
    # tools/streets/build.py packs them. Towns from before that are plain.
    if data[:4] != b"glTF": data = zlib.decompress(data)
    size = struct.unpack("<I", data[12:16])[0]
    head, body = json.loads(data[20:20 + size]), data[28 + size:]
    kinds = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}

    def read(i):
        a = head["accessors"][i]
        v = head["bufferViews"][a["bufferView"]]
        wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        return np.frombuffer(body, kinds[a["componentType"]], a["count"] * wide, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, wide)

    out = {}
    for mesh in head["meshes"]:
        for p in mesh["primitives"]:
            out.setdefault(head["materials"][p["material"]]["name"], []).append((read(p["attributes"]["POSITION"]), read(p["indices"]).reshape(-1, 3)))
    return out


def away(mask, cell):
    """Metres from every square to the nearest one where `mask` holds."""
    return cv2.distanceTransform((~mask).astype(np.uint8), cv2.DIST_L2, 5) * cell if mask.any() else np.full(mask.shape, 1e3, np.float32)


class Land:
    """`what` holds a number out of FINISH for every square of `cell` metres, `raised` whether it lies as high as the pavement."""

    def __init__(self, folder, cell=0.25):
        folder = self.folder = Path(folder)
        self.plan = json.loads((folder / "town.json").read_text())
        self.lanes = json.loads((folder / "network.json").read_text())["lanes"]
        self.houses = json.loads((folder / "buildings.json").read_text())
        self.box, self.cell = self.plan["box"], cell
        self._parts, self._levels = None, {}
        x0, z0, x1, z1 = self.box
        self.wide, self.deep = math.ceil((x1 - x0) / cell), math.ceil((z1 - z0) / cell)
        self.what = np.zeros((self.deep, self.wide), np.uint8)
        self.raised = np.zeros_like(self.what)
        for row in self.plan["sections"]:
            for finish, parts in section(folder / (row["id"] + ".glb.bin")).items():
                name = SAME.get(finish, finish)
                if name not in CODE: continue
                for at, corners in parts:
                    flat = at[corners]
                    e, f = flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0]
                    n = np.cross(e, f)
                    flat = flat[np.abs(n[:, 1]) > 0.5 * np.linalg.norm(n, axis=1)]
                    lift = name != "road" and name != "house" and flat[:, :, 1].mean(1) - self.base(*flat.mean(1)[:, [0, 2]].T) > self.plan["kerb"] / 2
                    for t, up in zip(np.round((flat[:, :, [0, 2]] - (x0, z0)) / cell * 256 - 128).astype(np.int32), np.broadcast_to(lift, len(flat))):
                        cv2.fillConvexPoly(self.what, t, CODE[name], shift=8)
                        cv2.fillConvexPoly(self.raised, t, int(up), shift=8)
        self.road, self.house = self.what == CODE["road"], self.what == CODE["house"]
        self.off_road, self.off_house = away(self.road, cell), away(self.house, cell)

    def base(self, x, z):
        """The ground without its kerbs."""
        s = self.plan["slope"]
        if not s: return np.zeros(np.shape(x))
        y = np.asarray(s["y"]).reshape(s["rows"], s["columns"])
        u, v = (np.asarray(x) - s["x"]) / s["cell"], (np.asarray(z) - s["z"]) / s["cell"]
        i, j = np.clip(np.floor(u).astype(int), 0, s["columns"] - 2), np.clip(np.floor(v).astype(int), 0, s["rows"] - 2)
        u, v = np.clip(u - i, 0, 1), np.clip(v - j, 0, 1)
        a, b, c, d = y[j, i], y[j, i + 1], y[j + 1, i], y[j + 1, i + 1]
        return np.where(u + v <= 1, a + (b - a) * u + (c - a) * v, d + (c - d) * (1 - u) + (b - d) * (1 - v))

    def height(self, x, z):
        """Of many spots by the squares here, which are a metre wide in a large town. Of one spot as feet know it, to a decimetre: a gate beside a kerb had stood a kerb too low."""
        i, j, _ = self.index(x, z)
        up = self.raised[j, i]
        if np.ndim(x) == 0 and (known := self.feet(float(x), float(z))) is not None: up = known
        return self.base(x, z) + up * self.plan["kerb"]

    def feet(self, x, z):
        """Whether the ground there is raised by a kerb, for streets/footing.gd: True or False, or None in a house, in water and off the map."""
        size, cell = self.plan["section"], self.plan["cell"]
        if self._parts is None: self._parts = {(round(r["at"][0] / size), round(r["at"][1] / size)): r["levels"] for r in self.plan["sections"]}
        key = (math.floor(x / size), math.floor(z / size))
        if key not in self._parts: return None
        n = round(size / cell)
        if key not in self._levels:
            at, long = self._parts[key]
            with (self.folder / "levels.bin").open("rb") as f:
                f.seek(at)
                self._levels[key] = np.frombuffer(zlib.decompress(f.read(long)), np.uint8).reshape(n, n)
        what = self._levels[key][min(int((z - key[1] * size) / cell), n - 1), min(int((x - key[0] * size) / cell), n - 1)]
        return {1: False, 2: True}.get(int(what))

    def tops(self):
        """Metres over the sea of the roof above every square, 0 where there is none."""
        out = np.zeros(self.what.shape, np.float32)
        walls = np.fromfile(self.folder / "walls.bin", "<f4").reshape(-1, 5)
        label = cv2.connectedComponents(self.house.astype(np.uint8), connectivity=4)[1]
        # Walls are kept in rings from b to a, one after the other.
        start = 0
        for k in range(len(walls)):
            if np.abs(walls[k, :2] - walls[start, 2:4]).max() < 1e-3:
                ring = np.round((walls[start:k + 1, 2:4] - self.box[:2]) / self.cell * 256 - 128).astype(np.int32)
                cv2.fillPoly(out, [ring], float(walls[start, 4]), shift=8)
                start = k + 1
        return np.where(label > 0, out, 0)

    def index(self, x, z):
        i = np.floor((np.asarray(x) - self.box[0]) / self.cell).astype(int)
        j = np.floor((np.asarray(z) - self.box[1]) / self.cell).astype(int)
        inside = (i >= 0) & (j >= 0) & (i < self.wide) & (j < self.deep)
        return np.clip(i, 0, self.wide - 1), np.clip(j, 0, self.deep - 1), inside

    def at(self, x, z):
        i, j, inside = self.index(x, z)
        return np.where(inside, self.what[j, i], 0)

    def off(self, field, x, z):
        i, j, inside = self.index(x, z)
        return np.where(inside, field[j, i], 0.0)

    def streets(self):
        """Every street once: {road: its lanes}, without the ways across junctions."""
        out = {}
        for lane in self.lanes:
            if "junction" not in lane: out.setdefault(lane["road"], []).append(lane)
        return out


def points(lane): return np.array(lane["points"]).reshape(-1, 3)[:, [0, 2]]


def walk(line, step, start=0.0):
    """Points every `step` metres along a line, and which way it goes there."""
    d = np.hypot(*np.diff(line, axis=0).T)
    s = np.concatenate([[0], np.cumsum(d)])
    at = np.arange(start, s[-1], step)
    k = np.clip(np.searchsorted(s, at, "right") - 1, 0, len(d) - 1)
    way = np.diff(line, axis=0)[k] / np.maximum(d[k], 1e-6)[:, None]
    return line[k] + way * (at - s[k])[:, None], way
