#!/usr/bin/env python3
"""Pack a scanned material's colour and normal map into one relief picture.

    python3 tools/scan_pack.py COLOUR NORMAL OUT.scan.bin [--size 1024] [--calm .5] [--quality 92]

Red and green are the normal map's (OpenGL, green up). Blue is how light each
spot is against its neighbourhood, one half being the same, so the pigment can
be anyone's. `--calm` keeps that share of the slow blotches. Saved as a JPEG
without colour subsampling, which would smear the relief.
Needs opencv-python and numpy. Use CC0 scans and record where they came from.
"""
import argparse
import cv2
import numpy as np


def pack(colour, normal, size=1024, calm=0.5):
    fit = lambda image: cv2.resize(image, (size, size), interpolation=cv2.INTER_AREA)
    light = cv2.cvtColor(fit(colour), cv2.COLOR_BGR2GRAY).astype(np.float32) + 1
    # Wrap before blurring so the edges still meet.
    pad = size // 4
    wide = cv2.copyMakeBorder(light, pad, pad, pad, pad, cv2.BORDER_WRAP)
    slow = cv2.GaussianBlur(wide, (0, 0), size / 24)[pad:-pad, pad:-pad]
    base = slow ** (1 - calm) * light.mean() ** calm
    detail = np.clip(light / base * 0.5, 0, 1) * 255
    n = fit(normal)
    return np.dstack([detail, n[..., 1], n[..., 2]]).round().astype(np.uint8)


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("colour")
    ask.add_argument("normal")
    ask.add_argument("out")
    ask.add_argument("--size", type=int, default=1024)
    ask.add_argument("--calm", type=float, default=0.5)
    ask.add_argument("--quality", type=int, default=92)
    a = ask.parse_args()
    picture = pack(cv2.imread(a.colour), cv2.imread(a.normal), a.size, a.calm)
    ok, data = cv2.imencode(".jpg", picture, [cv2.IMWRITE_JPEG_QUALITY, a.quality, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    open(a.out, "wb").write(data.tobytes())
    print(a.out, len(data) // 1024, "KB")
