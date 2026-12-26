"""Assemble the two continuous views and a comparison. All imagery is from Godot.

python3 tools/impact/block_edit.py <capture root> <output dir>
Inputs: final and approach, each with data.json and main/ and street/ JPGs.
No frame synthesis. The comparison uses the fast run's half-speed mix.
"""
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import block_audio

INK = "#101619"
WHITE = "#f2f3ee"
GRAY = "#a5b3ba"
ORANGE = "#ff8048"
TEAL = "#80dfcc"


@lru_cache(None)
def font(size, mono=False):
    family = "DejaVu Sans Mono" if mono else "Liberation Sans"
    path = subprocess.check_output(["fc-match", "-f", "%{file}", family + ":bold"], text=True)
    return ImageFont.truetype(path, size)


def label(draw, at, text, size, colour=WHITE, right=False, mono=False):
    draw.text(at, text, font=font(size, mono), fill=colour, anchor="rm" if right else "lm")


class Take:
    def __init__(self, path):
        self.path = path
        data = json.loads((path / "data.json").read_text())
        self.fps = data["fps"]
        self.rows = data["frames"]
        self.events = data["events"]
        self.count = len(self.rows)
        if abs(self.rows[-1]["t"] - self.count/self.fps) > 1.1/self.fps:
            raise ValueError("Set --fixed-fps to the same value as the recorder")
        for view in ("main", "street"):
            for n in range(self.count):
                if not (self.path / view / f"{n:04d}.jpg").exists():
                    raise FileNotFoundError(f"Missing {view} frame {n}")

    def get(self, n, angle, width):
        with Image.open(self.path / angle / f"{n:04d}.jpg") as frame:
            return frame.resize((width, width*9//16), Image.Resampling.LANCZOS)

    def status(self, n):
        row = self.rows[n]
        flags = [e["id"] for e in self.events if e["t"] <= row["t"]+.0001]
        if flags.count("recovered") == 2:
            return "Both pedestrians back on their feet"
        if "recovered" in flags:
            return "First pedestrian back on their feet"
        if row["fallen"]:
            return "Centre bay collapsed" if row["t"] > 3.7 else "Centre bay losing support"
        if "blast" in flags:
            return "Drum ruptured"
        if row["broken"]:
            return "Front glass broken"
        if "lamp" in flags:
            return "Lamp base sheared"
        if "mirror-fr" in flags:
            return "Mirrors detached"
        return "Approach"


def encode(output, length, fps, audio, frames):
    first = next(frames)
    width, height = first.size
    args = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s:v", f"{width}x{height}", "-r", str(fps), "-i", "-", "-i", str(audio),
            "-t", str(length/fps), "-af", f"afade=t=out:st={length/fps-.21}:d=0.21",
            "-c:v", "libx264", "-threads", "3", "-preset", "veryfast", "-crf", "16",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        encoder.stdin.write(first.tobytes())
        for frame in frames:
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError(f"Encoding failed for {output}")
    print(output)


def view(take, angle):
    w = 1280
    slow = angle == "street"
    for n, row in enumerate(take.rows):
        tile = Image.new("RGB", (w, 832), INK)
        tile.paste(take.get(n, angle, w), (0, 56))
        draw = ImageDraw.Draw(tile)
        draw.rectangle((24, 16, 30, 39), fill=ORANGE)
        label(draw, (43, 28), "ATUM   /   MERCADO", 24)
        label(draw, (w//2-122, 28), "STREET   /   0.5×" if slow else "CHASE   /   1×", 20, GRAY, mono=True)
        label(draw, (w-25, 28), f"{row['t']:05.2f} s      {3.6*row['speed']:3.0f} km/h", 22, WHITE, True, True)
        label(draw, (24, 803), take.status(n), 24)
        label(draw, (w-144, 803), f"{row['broken']} / 6 panes broken", 21, GRAY, True)
        for i in range(6):
            x = w-128+18*i
            draw.rectangle((x, 795, x+12, 812), fill=ORANGE if i<row["broken"] else "#425054")
        yield tile


def compare(slow, fast):
    # Keep each run's original clock. Approaches start at different distances.
    for n in range(slow.count):
        canvas = Image.new("RGB", (1800, 646), INK)
        draw = ImageDraw.Draw(canvas)
        for x, take, colour in [(0, slow, TEAL), (904, fast, ORANGE)]:
            row = take.rows[n]
            canvas.paste(take.get(n, "main", 896), (x, 72))
            opening = round(take.rows[0]["speed"]*3.6)
            label(draw, (x+24, 36), f"{opening} km/h start", 30, colour)
            label(draw, (x+873, 36), f"{row['speed']*3.6:.0f} km/h", 26, WHITE, True, True)
            label(draw, (x+24, 611), take.status(n), 26)
            label(draw, (x+873, 611), f"{row['broken']}/6 panes broken", 23, GRAY, True)
        yield canvas


def main(folder, out):
    out.mkdir(parents=True, exist_ok=True)
    fast = Take(folder/"final")
    slow = Take(folder/"approach")
    if fast.fps != slow.fps or slow.count > fast.count:
        raise ValueError("Comparison needs matching frame rates and a shorter control run")
    for speed, angle, name in [(1, "main", "Chase"), (.5, "street", "Street")]:
        block_audio.write(fast.path, speed)
        encode(out/f"Atum-Mercado-{name}.mp4", fast.count, fast.fps*speed,
               fast.path/"mix.wav", view(fast, angle))
    encode(out/"Atum-Mercado-Comparison.mp4", slow.count, fast.fps*.5,
           fast.path/"mix.wav", compare(slow, fast))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
