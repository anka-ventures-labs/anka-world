"""Edit Crash Lab takes into six reviews and a chaptered reel.

python3 tools/impact/trial_edit.py TAKES OUTPUT [parking pillar ...]
Requires Pillow, SciPy, NumPy, FFmpeg, Liberation Sans and DejaVu Sans Mono.
The interior angle is used only if its physics trace matches the street take.
All readouts and sounds use the original timeline.
"""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile

import block_audio

NAMES = {
    "parking": "Parking contact",
    "pillar": "Concrete pillar",
    "crossing": "Intersection T-bone",
    "shop": "Through the storefront",
    "fuel": "Fuel and fire",
    "queue": "Motorway pileup",
}
W, H, BAR = 1152, 648, 54
BG, WHITE, GREY, ORANGE = "#10161b", "#f1f3ee", "#a6b7bf", "#ff9b56"
HEADING = ImageFont.truetype("LiberationSans-Bold.ttf", 26)
BODY = ImageFont.truetype("LiberationSans-Regular.ttf", 22)
MONO = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 18)
SMALL = ImageFont.truetype("DejaVuSansMono.ttf", 15)
RATE = block_audio.SR


def description(mode, frame, events):
    seen = {e["id"] for e in events if e["t"] <= frame["t"] + 1e-5}
    if mode == "parking":
        return "Offset bumper contact" if frame["cars"] else "Approach to a parked car"
    if mode == "pillar":
        if "scrape" in seen:
            return "Right tyre burst   /   Bumper dragging"
        return "Right front impact" if frame["cars"] else "Offset approach to a fixed pillar"
    if mode == "crossing":
        if "glass" in seen:
            return "Secondary impact through shop glass"
        return "Side impact" if frame["cars"] else "Cross traffic"
    if mode == "shop":
        if "concrete" in seen:
            return "Interior impact at the back wall"
        return "Window shattered" if frame["glass"] else "Approach to the display window"
    if mode == "fuel":
        if "secondary" in seen:
            return "Heat ignited the second drum"
        if "collapse" in seen:
            return "Front support failed"
        return "Fuel drum outside the shop"
    if frame["cars"]:
        return f'{frame["cars"]} of 5 vehicles struck'
    return "Emergency braking" if "brake" in seen else "Closing on slow traffic"


def shot(folder, mode, data, n, phase):
    f = data["frames"][n]
    img = Image.new("RGB", (W, H + 2*BAR), BG)
    with Image.open(folder / f"{n:04d}.jpg") as src:
        img.paste(src.resize((W, H), Image.Resampling.LANCZOS), (0, BAR))
    pen = ImageDraw.Draw(img)
    y = BAR//2
    pen.rectangle((0, 0, 6, BAR-1), ORANGE)
    pen.text((27, y), "ATUM", font=HEADING, fill=WHITE, anchor="lm")
    pen.text((117, y), "CRASH LAB  4.0", font=MONO, fill=GREY, anchor="lm")
    pen.line((302, 14, 302, BAR-14), "#526168", 2)
    pen.text((329, y), f"{list(NAMES).index(mode)+1:02}", font=MONO, fill=ORANGE, anchor="lm")
    pen.text((371, y), NAMES[mode], font=HEADING, fill=WHITE, anchor="lm")
    pen.text((W-172, y), phase, font=MONO, fill=ORANGE, anchor="rm")
    pen.text((W-28, y), f'{f["t"]:05.2f} s', font=MONO, fill=GREY, anchor="rm")
    y += H + BAR
    pen.text((27, y), description(mode, f, data["events"]), font=BODY, fill=WHITE, anchor="lm")
    pen.text((W-330, y), f'{f["speed"]*3.6:03.0f} km/h', font=MONO, fill=WHITE, anchor="rm")
    pen.line((W-303, y-10, W-303, y+10), "#526168", 2)
    metric = (f'PANES LOST   {f["glass"]:02d}' if mode in ("shop", "fuel")
              else f'MAX CRUSH   {f["crush"]*100:03.0f} cm')
    pen.text((W-28, y), metric, font=MONO, fill=GREY, anchor="rm")
    return img.tobytes()


def credits():
    img = Image.new("RGB", (W, H+2*BAR), BG)
    pen = ImageDraw.Draw(img)
    pen.rectangle((45, 100, 115, 105), ORANGE)
    pen.text((45, 132), "ATUM    /    CRASH LAB  4.0", font=HEADING, fill=WHITE)
    pen.text((45, 187), "Vehicle models", font=BODY, fill=ORANGE)
    for i, key in enumerate(("volvo_s90", "defender_110")):
        source = Path(__file__).resolve().parents[2] / "assets/cars" / key / "CREDITS.md"
        by, licence = source.read_text().splitlines()[2:4]
        title, url = by.split(", https://")
        y = 254 + 138*i
        pen.text((45, y), title, font=BODY, fill=WHITE)
        pen.text((45, y+36), "https://"+url, font=SMALL, fill=GREY)
        pen.text((45, y+63), licence, font=SMALL, fill=GREY)
    pen.text((45, 562), "Scaled, simplified, repainted and rigged for Atum World.", font=BODY, fill=WHITE)
    pen.text((45, 614), "Godot 4.7   /   Jolt Physics   /   60 Hz simulation", font=MONO, fill=GREY)
    return img.tobytes()


def edit(root, out, mode):
    folder = root / mode
    data = json.loads((folder/"data.json").read_text())
    fps = data["fps"]
    frames = data["frames"]
    start = next(i for i, f in enumerate(frames) if f["inspect"])
    contact = next(e["t"] for e in data["events"] if e["id"] in ("impact", "blast", "glass"))
    lead = max(0, int((contact-.55)*fps))
    end = min(start, round((contact + {"fuel": 3.95, "queue": 2.0, "crossing": 1.8}.get(mode, 1.37))*fps))
    replay = "REPLAY   0.5×"
    inside = root / "inside"
    if mode == "shop" and (inside/"data.json").exists():
        second = json.loads((inside/"data.json").read_text())
        if (second["fps"] == fps and second["frames"][:end] == frames[:end]
                and second["events"] == data["events"][:len(second["events"])]):
            replay = "INSIDE   0.5×"
        else:
            print("Interior take diverged, keeping the street angle")
    segments = [(0, start, 1, "RUN   1×"), (lead, end, 2, replay),
                (start, len(frames), 2, "DETAIL   0.5×")]
    tail = 5*fps if mode == "queue" else 0
    count = sum((b-a)*repeat for a,b,repeat,_ in segments) + tail
    print(mode, count/fps, flush=True)
    audio = []
    # Slice the same mix at both rates. Preserve event timing at hard cuts.
    for speed in (1, .5):
        block_audio.write(folder, speed)
        _, pcm = wavfile.read(folder/"mix.wav")
        for a, b, repeat, _ in segments:
            if speed * repeat != 1:
                continue
            take = pcm[round(a*RATE*repeat/fps):round(b*RATE*repeat/fps)].astype(float)
            fade = np.minimum(1., np.arange(len(take))/(RATE*.044))
            audio.append(take * (fade*fade[::-1])[:, None])
    audio.append(np.zeros((round(tail*RATE/fps), 2)))
    wavfile.write(folder/"edit.wav", RATE, np.vstack(audio).astype("<i2"))
    command = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H+2*BAR}", "-framerate", str(fps), "-i", "-",
               "-i", folder/"edit.wav", "-c:v", "libx264", "-threads", "2", "-crf", "16",
               "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-af", "volume=0.87", "-b:a", "192k",
               "-metadata", "title=Atum 4.0 | "+NAMES[mode], "-movflags", "+faststart", out/(mode+".mp4")]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for a, b, repeat, phase in segments:
            for n in range(a, b):
                pixels = shot(inside if phase.startswith("INSIDE") else folder, mode, data, n, phase)
                for _ in range(repeat):
                    enc.stdin.write(pixels)
        if tail:
            card = credits()
            for _ in range(tail):
                enc.stdin.write(card)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoding failed")


def screening(root, out):
    """Full-speed, unlabelled takes from the same source frames, no replay."""
    frames, tracks = [], []
    for name in NAMES:
        folder = root / name
        data = json.loads((folder/"data.json").read_text())
        count = next(i for i, f in enumerate(data["frames"]) if f["inspect"])
        rate, track = wavfile.read(folder/"edit.wav")
        if rate != RATE or data["fps"] != 30:
            raise ValueError("The screening cut uses 30 fps and 48 kHz audio")
        frames.extend(folder/f"{i:04d}.jpg" for i in range(count))
        tracks.append(track[:count*RATE//30])

    with Image.open(frames[0]) as frame:
        width, height = frame.size
    card = Image.frombytes("RGB", (W, H+2*BAR), credits()).crop((0, BAR, W, H+BAR))
    card.resize((width, height), Image.Resampling.LANCZOS).save(root/"credits.jpg", quality=98, subsampling=0)
    frames.extend([root/"credits.jpg"]*150)
    tracks.append(np.zeros((5*RATE, 2), dtype=np.int16))
    wavfile.write(root/"screening.wav", RATE, np.vstack(tracks))
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-threads", "1", "-f", "image2pipe",
           "-vcodec", "mjpeg", "-framerate", "30", "-i", "-", "-i", root/"screening.wav",
           "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "15",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-af", "volume=0.87", "-b:a", "192k",
           "-metadata", "title=Atum 4.0 | Six real-time runs", "-movflags", "+faststart",
           out/"Atum-4-Real-Time.mp4"]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for path in frames:
            enc.stdin.write(path.read_bytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Screening encode failed")


def join(out, root):
    # Use the video stream's frame count, ignoring padding on AAC packets.
    chapters = [";FFMETADATA1", "title=Atum 4.0 | Crash Lab"]
    files = []
    tracks = []
    total = 0.
    for name, title in NAMES.items():
        length = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=duration", "-of", "csv=p=0", out/(name+".mp4")]))
        files.extend([f"file '{name}.mp4'", f"duration {length}"])
        # Encode once from PCM so chapter cuts have no AAC priming gaps.
        rate, pcm = wavfile.read(root/name/"edit.wav")
        if rate != RATE or abs(len(pcm) / RATE - length) > .001:
            raise ValueError(f"Audio length mismatch for {name}")
        tracks.append(pcm)
        print(f"{total:.2f}", title)
        chapters.extend(["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(total*1000)}",
                         f"END={round((total+length)*1000)}", "title="+title])
        total += length
    (out/"clips.txt").write_text("\n".join(files)+"\n")
    (out/"chapters.txt").write_text("\n".join(chapters)+"\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", "clips.txt",
                    "-i", "chapters.txt", "-f", "s16le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                    "-map", "0:v:0", "-map", "2:a:0", "-map_metadata", "1", "-map_chapters", "1",
                    "-c:v", "copy", "-bsf:v", "setts=pts=PTS-STARTPTS:dts=DTS-STARTPTS",
                    "-c:a", "aac", "-af", "volume=0.87", "-b:a", "192k",
                    "-movflags", "+faststart", "Atum-Crash-Lab-4.mp4"], cwd=out,
                   input=np.vstack(tracks).astype("<i2").tobytes(), check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("takes", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("modes", nargs="*")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for mode in args.modes or NAMES:
        edit(args.takes, args.out, mode)
    if all((args.out/(m+".mp4")).exists() for m in NAMES):
        join(args.out, args.takes)
        screening(args.takes, args.out)
