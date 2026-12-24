"""An invented person made of blocks on a skeleton, for the tests of tools/people."""

import numpy as np

BOX = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
SIDES = np.array([[0, 1, 3], [0, 3, 2], [4, 7, 5], [4, 6, 7], [0, 5, 1], [0, 4, 5], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def person(tall, bent=0.01):
    """Stands with the arms out, faces +Z, left is +X. Each bone carries one block, at its middle. Elbows and knees are off a straight line by `bent`."""
    bones = {"Pelvis": (None, [0, 1.0, 0]), "Spine": ("Pelvis", [0, 1.1, 0]), "Spine1": ("Spine", [0, 1.2, 0]), "Spine2": ("Spine1", [0, 1.33, 0]),
        "Neck": ("Spine2", [0, 1.5, 0]), "Head": ("Neck", [0, 1.58, 0.01]), "LEye": ("Head", [0.03, 1.66, 0.09]), "REye": ("Head", [-0.03, 1.66, 0.09])}  # fmt: skip
    for s, x in (("L", 1), ("R", -1)):
        bones |= {f"{s} UpperArm": ("Neck", [x * 0.18, 1.45, 0]), f"{s} Forearm": (f"{s} UpperArm", [x * 0.46, 1.45, -bent]), f"{s} Hand": (f"{s} Forearm", [x * 0.72, 1.45, 0]),
            f"{s} Thigh": ("Pelvis", [x * 0.1, 0.95, 0]), f"{s} Calf": (f"{s} Thigh", [x * 0.1, 0.52, bent]), f"{s} Foot": (f"{s} Calf", [x * 0.1, 0.09, 0])}  # fmt: skip
        for k in range(5):
            # The palms look down, the thumb is in front.
            for j, joint in enumerate(("", "1", "2")):
                at = [x * (0.74 + 0.025 * j), 1.44, 0.03 + 0.02 * j] if k == 0 else [x * (0.81 + 0.03 * j), 1.45, 0.03 - 0.02 * (k - 1)]
                bones[f"{s} Finger{k}{joint}"] = (f"{s} Finger{k}{('', '', '1')[j]}" if j else f"{s} Hand", at)
    names = list(bones)
    at = np.tile(np.eye(4), (len(names), 1, 1))
    at[:, :3, 3] = np.array([bones[n][1] for n in names]) * tall
    v = np.vstack([p + BOX * 0.01 for p in at[:, :3, 3]])
    return dict(names=np.array(["Bip01 " + n for n in names]), parent=np.array([names.index(bones[n][0]) if bones[n][0] else -1 for n in names]), at=at,
        v=v, n=np.tile(BOX / 3**0.5, (len(names), 1)), weight=np.repeat(np.eye(len(names)), 8, 0))  # fmt: skip


def where(z, v, name):
    i = list(z["names"]).index("Bip01 " + name)
    return v[i * 8 : i * 8 + 8].mean(0)

