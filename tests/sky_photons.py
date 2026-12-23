"""The sky over flat land by counting photons, to hold lighting/atmosphere.gd against: python3 tests/sky_photons.py   (needs numpy, a minute)

Prints radiance times pi for light of 1 from outside, red, green and blue (680, 550, 440 nm), for a few places in the sky, and the light on the
ground. tests/anka_lighting.gd holds the first case in numbers. Aerosol: Henyey-Greenstein, one asymmetry and one albedo for all colours.
"""
import numpy as np

AIR = np.array([0.005802, 0.013558, 0.0331]) * 8.0
OZONE = np.array([0.00065, 0.001881, 0.000085]) * 15.0
LAND = (0.21, 0.19, 0.16)
RISE, ROUND = 30, 12


def sky(depth, angstrom, albedo, g, sun, high=0.8, count=2_000_000, seed=1):
    dice = np.random.default_rng(seed)
    dust = depth * (np.array([680, 550, 440.0]) / 550) ** -angstrom
    low = np.sin(np.radians(sun))
    z = np.r_[np.linspace(0, 4, 81), np.linspace(4.2, 60, 280)]
    seen, spread, straight = [], [], []
    for c in range(3):
        above = AIR[c] * np.exp(-z / 8) + dust[c] * np.exp(-z / high)
        total, t = above[0], np.zeros(count)
        d = np.stack([np.full(count, np.sqrt(1 - low**2)), np.zeros(count), np.full(count, low)], 1)  # third is down
        w, first = np.full(count, np.exp(-OZONE[c] / low)), np.ones(count, bool)
        hits, wide, beam, alive = np.zeros((RISE, ROUND)), 0.0, 0.0, np.arange(count)
        while len(alive):
            to = t[alive] - np.log(dice.random(len(alive))) * d[alive, 2]
            lands, flies = to >= total, to <= 0
            i = alive[lands]
            beam += w[i][first[i]].sum()
            q = i[~first[i]]
            wide += w[q].sum()
            turn = np.pi - np.abs(np.arctan2(-d[q, 1], -d[q, 0]))
            np.add.at(hits, (np.minimum((d[q, 2] * RISE).astype(int), RISE - 1), np.minimum((turn / np.pi * ROUND).astype(int), ROUND - 1)), w[q] / np.maximum(d[q, 2], 1e-3))
            w[i] *= LAND[c]
            first[i] = False
            up, round_ = np.sqrt(dice.random(len(i))), 2 * np.pi * dice.random(len(i))
            d[i] = np.stack([np.sqrt(1 - up**2) * np.cos(round_), np.sqrt(1 - up**2) * np.sin(round_), -up], 1)
            t[i] = total
            j = alive[~lands & ~flies]
            t[j] = to[~lands & ~flies]
            h = np.interp(t[j], above[::-1], z[::-1])
            a, r = dust[c] * np.exp(-h / high) / high, AIR[c] * np.exp(-h / 8) / 8
            gas = dice.random(len(j)) < r / (a + r)
            w[j] *= np.where(gas, 1, albedo)
            first[j] = False
            u = dice.random(len(j))
            y = np.cbrt(4 * u - 2 + np.sqrt((4 * u - 2) ** 2 + 1))
            cosine = np.where(gas, y - 1 / y, (1 + g * g - ((1 - g * g) / (1 - g + 2 * g * u)) ** 2) / (2 * g)).clip(-1, 1)
            v = d[j]
            e = np.cross(v, np.where(np.abs(v[:, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]]))
            e /= np.linalg.norm(e, axis=1, keepdims=True)
            f = 2 * np.pi * dice.random(len(j))
            d[j] = v * cosine[:, None] + (e * np.cos(f)[:, None] + np.cross(v, e) * np.sin(f)[:, None]) * np.sqrt(1 - cosine**2)[:, None]
            alive = np.concatenate([i, j])
            alive = alive[w[alive] > 1e-3]
        seen.append(hits / count * low / (2 * np.pi / RISE / ROUND) * np.pi)
        spread.append(wide / count * low)
        straight.append(beam / count * low)
    return np.array(seen), np.array(spread), np.array(straight)


if __name__ == "__main__":
    for case in [(0.45, 1.34, 0.85, 0.65, 32), (0.8, 1.34, 0.85, 0.65, 32), (0.45, 1.34, 0.85, 0.65, 10), (0.1, 1.3, 0.93, 0.7, 32)]:
        rows, spread, straight = sky(*case)
        print("depth %.2f, exponent %.2f, albedo %.2f, asymmetry %.2f, sun at %d degrees" % case, " sky on the ground", spread.round(3), " sun", straight.round(3))
        for e in (3, 9, 15, 24, 29):
            print("  sine %.3f" % ((e + 0.5) / RISE), *(f"  {name}" + str(rows[:, e, k : k + 2].mean(1).round(3)) for name, k in (("30 from the sun", 1), ("90", 5), ("165", 10))))
