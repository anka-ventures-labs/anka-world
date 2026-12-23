#!/usr/bin/env python3
"""Turn a photographed sky into a cloud deck that can be lit at any hour.

    cloud_deck.py SKY.hdr OUT.webp [--width 4096] [--low 0.05 --high 0.5]

SKY.hdr is an equirectangular radiance photograph, horizon in the middle,
such as the CC0 pure skies at Poly Haven. OUT holds the upper half, zenith
first, with nothing of the photograph's own light or colour left in it:

    red    cover, how much of the sky behind is hidden
    green  shade, the cloud's own light and dark, 0.5 where it is even
    blue   core, how deep inside a cloud, so that clouds can be made to grow
           and dissolve from their edges

Cloud is told from air by being whiter than the clearest air at the same
place, so the gradient of a low sun does not count as cloud. Needs numpy
and Pillow.
"""
import argparse
import sys

import numpy as np
from PIL import Image


def read_hdr(path, rows):
    """The first `rows` share of a Radiance RGBE picture, as linear floats."""
    data = open(path, "rb").read()
    head = data.index(b"\n\n") + 2
    end = data.index(b"\n", head)
    _, height, _, width = data[head:end].split()
    height, width = int(height), int(width)
    at = end + 1
    keep = int(height * rows)
    out = np.empty((keep, width, 4), np.uint8)
    raw = np.frombuffer(data, np.uint8)
    for y in range(keep):
        if raw[at] != 2 or raw[at + 1] != 2 or (int(raw[at + 2]) << 8 | int(raw[at + 3])) != width:
            sys.exit("only new-style run-length RGBE is read")
        at += 4
        for channel in range(4):
            x = 0
            row = out[y, :, channel]
            while x < width:
                n = data[at]
                if n > 128:
                    row[x:x + n - 128] = data[at + 1]
                    x += n - 128
                    at += 2
                else:
                    row[x:x + n] = raw[at + 1:at + 1 + n]
                    x += n
                    at += n + 1
    scale = np.ldexp(1.0, out[..., 3].astype(int) - 136).astype(np.float32)
    return out[..., :3] * scale[..., None]


def blur(field, across, down):
    """Box blur three times, near enough to a Gaussian. The sky wraps round."""
    for _ in range(3):
        for axis, r in ((1, across), (0, down)):
            r = max(1, int(r))
            pad = [(0, 0), (0, 0)]
            pad[axis] = (r + 1, r)
            sums = np.cumsum(np.pad(field, pad, "wrap" if axis else "edge"), axis=axis, dtype=np.float64)
            n = field.shape[axis]
            hi = np.take(sums, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
            lo = np.take(sums, np.arange(0, n), axis=axis)
            field = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return field


def shrink(field, size):
    return np.asarray(Image.fromarray(field.astype(np.float32)).resize(size, Image.BOX))


def grow(field, size):
    return np.asarray(Image.fromarray(field.astype(np.float32)).resize(size, Image.BICUBIC))


def deck(light, width, low, high):
    height = width // 4
    light = np.stack([shrink(light[..., c], (width, height)) for c in range(3)], -1)
    bright = light @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    # Air is blue because it scatters blue. Cloud scatters all alike.
    white = np.log(np.maximum(light[..., 0], 1e-6) / np.maximum(light[..., 2], 1e-6))
    # The clearest air near each place: a low percentile over wide tiles.
    cells = (64, 16)
    tiles = shrink(white, (cells[0] * 16, cells[1] * 16)).reshape(cells[1], 16, cells[0], 16)
    air = np.percentile(tiles, 8, axis=(1, 3)).astype(np.float32)
    padded = np.pad(np.pad(air, ((0, 0), (4, 4)), "wrap"), ((2, 2), (0, 0)), "edge")
    air = np.min([np.roll(np.roll(padded, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-2, -1, 0, 1, 2)], 0)[2:-2, 4:-4]
    air = blur(grow(np.pad(air, ((0, 0), (4, 4)), "wrap"), (width * 72 // 64, height))[:, width // 16:width // 16 + width], width // 64, height // 24)
    over = white - air
    top = np.percentile(over, 97)
    cover = np.clip((over / top - low) / (high - low), 0, 1)
    cover = cover * cover * (3 - 2 * cover)
    # The sky near the horizon is all haze and says nothing about cloud.
    up = (np.arange(height)[::-1, None] + 0.5) / height * 90
    # Brightness against the cloud around it, not against the sky.
    weight = cover + 1e-3
    near = blur(np.log(np.maximum(bright, 1e-6)) * weight, width // 90, height // 24) / blur(weight, width // 90, height // 24)
    shade = np.clip(0.5 + 0.5 * (np.log(np.maximum(bright, 1e-6)) - near), 0, 1)
    # Along an edge the picture shows cloud and air mixed. Take the shade
    # there from the solid cloud beside it, or every cloud has a dark rim.
    solid = np.clip(cover * 2 - 1, 0, 1) ** 2
    held, had = shade * solid, solid
    beside = np.full_like(shade, 0.5)
    for r in (width // 90, width // 250, width // 700):
        beside = (blur(held, r, r) + 0.02 * beside) / (blur(had, r, r) + 0.02)
    shade = beside + (shade - beside) * solid
    core = blur(cover, width // 150, height // 40) * 0.6 + blur(cover, width // 500, height // 130) * 0.4
    return np.stack([cover, shade, core], -1), up


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("sky")
    ask.add_argument("out")
    ask.add_argument("--width", type=int, default=4096)
    ask.add_argument("--low", type=float, default=0.05)
    ask.add_argument("--high", type=float, default=0.5)
    args = ask.parse_args()
    found, up = deck(read_hdr(args.sky, 0.5), args.width, args.low, args.high)
    # Lossless: lossy WebP halves the sharpness of two of three channels.
    # A hundred steps or so are plenty for cloud and pack far smaller.
    steps = np.array([85, 63, 127], np.float32)
    even = np.uint8(np.round(np.round(found * steps) / steps * 255))
    Image.fromarray(even).save(args.out, lossless=True, quality=100, method=4)
    share = float((found[..., 0] * np.cos(np.radians(up))).mean() / np.cos(np.radians(up)).mean())
    print("%s: %d by %d, cloud over %.0f%% of the sky" % (args.out, args.width, args.width // 4, share * 100))


if __name__ == "__main__":
    main()
