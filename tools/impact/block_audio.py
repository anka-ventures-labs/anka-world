"""Build a stereo physics review track. Run with Python 3, NumPy and SciPy.

    python3 tools/impact/block_audio.py CAPTURE_DIR SPEED

Time zero and duration follow data.json. SPEED=0.5 plays back the entire
sound field at half speed. Event times, levels and road speed come from the
run. Listener position, propagation, reflections and secondary sounds are
estimates for this recording. The live game uses impact_kit/impacts.gd.
Skid and scrape events use speed at contact. Tyre, electrical short and
leak layers are synthesized here from noise and damped resonances.
"""
import argparse
import json
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

SR = 48000
KIT = Path(__file__).resolve().parents[2] / "addons/anka_world/audio/impact_kit"


def sample(path):
    rate, pcm = wavfile.read(path)
    if rate != SR or pcm.ndim != 1 or pcm.dtype != np.int16:
        raise ValueError(f"Unexpected format in {path}")
    return pcm.astype(float) / 32768


def render(data):
    frames = data["frames"]
    n = round(SR * len(frames) / data["fps"])
    t = np.arange(n) / SR
    rng = np.random.default_rng(23914)
    clips = {path.name.removesuffix(".wav.bin"): sample(path) for path in KIT.glob("*.wav.bin")}
    bus = np.zeros((n, 2))

    def noise(lo, hi, length=n):
        filt = signal.butter(2, (lo, hi), "bandpass", fs=SR, output="sos")
        y = signal.sosfilt(filt, rng.normal(size=length))
        return y / max(.00001, y.std())

    def variation(rate):
        knots = np.arange(0, t[-1] + 1 / rate, 1 / rate)
        return np.interp(t, knots, rng.normal(size=len(knots)))

    def place(clip, start, volume, pan=0., pitch=1.):
        src = clips[clip] if isinstance(clip, str) else clip
        step = pitch * rng.uniform(.975, 1.025)
        samples = np.interp(np.arange(0, len(src), step), np.arange(len(src)), src)
        for c, side in enumerate((-1, 1)):
            index = round((start + .00048 * max(0, -side * pan)) * SR)
            a, b = max(0, -index), min(len(samples), n - index)
            if b > a:
                bus[index+a:index+b, c] += samples[a:b] * volume * np.sqrt(.5 + .5*pan*side)

    # Tyre tread, air and two electric drive resonances track actual road speed.
    start_time = frames[0]["t"]
    speed = np.interp(t + start_time, [f["t"] for f in frames], [abs(f["speed"]) for f in frames])
    roll = np.clip(speed / 25, 0, 1.5)
    decel = uniform_filter1d(-np.diff(speed, prepend=speed[0])*SR, round(SR*.15))
    scrub = np.clip((decel-3.5)/8., 0., 1.) * roll
    phase = np.cumsum(speed * 2*np.pi / (SR * 2.22))
    hum = .012*np.sin(phase*9.1) + .006*np.sin(phase*44.7 + .14*variation(7))
    low = .032*noise(40, 167) * (1 + .13*variation(10) + .06*np.sin(phase))
    for side in range(2):
        tread = .017*noise(172, 870) + .011*noise(810, 4300)
        wind = .007*noise(80, 395) * (1 + .15*variation(4))
        bus[:, side] += roll*(low + hum + tread) + wind*(.35 + roll**2)
        bus[:, side] += (.0019 + .031*scrub)*noise(420, 1900)

    # A short timber split, a handful of smaller fibres and a hollow knock.
    u = np.arange(round(.47*SR)) / SR
    wood = .38*noise(455, 8000, len(u))*np.exp(-u*47)
    for at in rng.exponential(.045, 18):
        d = np.maximum(0, u - at)
        wood += .089*np.sin(2*np.pi*rng.uniform(230, 1290)*d)*np.exp(-d*84)
    clips["wood"] = wood
    clips["hollow"] = (.36*np.sin(2*np.pi*u*171) + .26*noise(210, 530, len(u)))*np.exp(-u*27)

    # Generate these layers only when requested. Stand-ins for a tyre
    # pressure release, intermittent arcing and a spray losing pressure.
    events = data["events"]
    used = {e["id"] for e in events}
    if "tyre" in used:
        u = np.arange(round(SR*.94))/SR
        burst = (.38*noise(65, 820, u.size) + .22*noise(1160, 6600, u.size))*np.exp(-56*u)
        burst += .37*np.sin(2*np.pi*u*(103 - 35*u))*np.exp(-24*u)
        hiss = noise(2450, 9600, u.size)*(1 - np.exp(-78*u))*np.exp(-6*u)
        clips["tyre"] = burst + .076*hiss
    if "short" in used:
        spark = np.zeros(round(SR*.23))
        for delay in np.r_[0., np.sort(rng.exponential(.06, 15))]:
            i = round(delay*SR)
            segment = spark[i:i+round(SR*.027)]
            if segment.size < 16:
                continue
            u = np.arange(segment.size)/SR
            snap = noise(1900, 14600, u.size) + .31*noise(520, 1200, u.size)
            segment += snap*np.exp(-u*rng.uniform(225., 940.))*rng.uniform(.055,.19)
        clips["short"] = np.tanh(spark)
    if {"leak", "smoke"} & used:
        u = np.arange(round(SR*2.27))/SR
        bubble = noise(350, 1530, u.size)
        spray = .024*noise(2500, 9100, u.size) + .014*bubble
        spray *= (1 - np.exp(-40*u))*np.exp(-2.1*u)
        for delay in rng.uniform(.24, 2.2, 19):
            i = round(delay*SR)
            du = u[i:i+round(.055*SR)]-delay
            drops = np.sin(2*np.pi*du*(rng.uniform(415., 930.) + 8500*du))
            spray[i:i+du.size] += drops*np.exp(-du*129.)*rng.uniform(.019,.055)
        clips["leak"] = spray
        clips["smoke"] = .023*noise(1020, 6600, u.size) * (1-np.exp(-u*7))*np.exp(-u*1.38)

    # A sustained action can send one event per tick. Space repeated
    # sound onsets per type and side while accepting simultaneous cars.
    previous = {}
    interval = {"skid":.48, "scrape":.32, "short":.093, "leak":1.6, "tyre":.05, "smoke":1.5}
    for event in events:
        at, name = event["t"] - start_time, event["id"]
        level = np.clip(event["level"], 0., 1.)
        pan = .85*np.tanh(event["x"]/5)
        if name in interval:
            key = (name, round(event["x"]/2.))
            if level <= 0 or at - previous.get(key, -10.) < interval[name]:
                continue
            previous[key] = at
            travel = roll[np.clip(round(at*SR), 0, n-1)]
            if name == "skid":
                place("slide", at, .79*level, pan, .84 + .28*travel)
            elif name == "scrape":
                place("scrape", at, .95*level, pan, .73 + .41*travel)
                place("panel", at+.06, .22*level, pan, 1.17)
            elif name == "tyre":
                place(name, at, .98*level, pan)
                place("contact", at+.13, .23*level, pan, .73)
            elif name == "short":
                place(name, at, .83*level, pan, rng.uniform(.76,1.29))
            else:
                place(name, at, .87*level, pan)
        elif name == "impact":
            place("contact", at, .96*np.sqrt(level), pan, 1.16-.29*level)
            place("buckle", at+.008, .90*level, pan)
            place("scrape", at+.028, .41*level, pan, 1.46)
        elif name.startswith("mirror"):
            place("panel", at, 1.15*level, pan, 1.49)
            place("glass", at+.009, .52*level, pan, 1.37)
            place("contact", at, .21*level, pan, 1.71)
        elif name == "glass":
            place("glass", at, 1.15*level, pan, rng.uniform(.83, 1.14))
        elif name == "swerve":
            place("slide", at, .49*level, pan, 1.23)
        elif name == "brake":
            place("slide", at, .53*level, pan, 1.45)
        elif name in ("lamp", "sign"):
            place("buckle", at, .69*level, pan, 1.21)
            place("panel", at, 1.48*level, pan, .75)
            place("scrape", at+.23, .63*level, pan, .88)
        elif name in ("brick", "concrete", "stone", "plaster"):
            place("rubble", at, .80*level, pan, rng.uniform(.77, 1.16))
        elif name == "bin":
            place("hollow", at, .80*level, pan)
            place("hollow", at+.64, .48*level, pan, .89)
        elif name in ("fence", "wood"):
            place("wood", at, .81*level, pan)
            place("wood", at+.39, .29*level, pan, .68)
        elif name == "dive":
            place("contact", at+.35, .13*level, pan, .85)
            place("scrape", at+.39, .075*level, pan, .62)
        elif name == "fall":
            place("contact", at+.44, .14*level, pan, .77)
        elif name == "collapse":
            # The dust cloud lasts longer than the first falling clump.
            age = np.maximum(0, t-at)
            cloud = np.exp(-age/1.26) * (1-np.exp(-age/.24))
            bass = noise(31, 122) * .095
            for c in range(2):
                bus[:, c] += level*cloud*(bass + noise(140, 910)*.043)
            for i, delay in enumerate([.16, .51, .86, 1.47, 2.27, 3.12]):
                p = rng.uniform(-.75, .75)
                place("rubble", at+delay, level*.76**i, p, rng.uniform(.56, .96))
                place("contact", at+delay, .41*level*.62**i, p, rng.uniform(.55, .80))
        elif name == "blast":
            place("blast", at, 1.45*level, pan)
        elif name == "fire":
            # Match each secondary ignition to the envelope in burn.gd.
            heat = np.interp(t-at, [0., .12, 1.7, 8.5, 12.], [0., .2, 1., 1., 0.])
            flare = .014*noise(118, 506) + .008*noise(760, 5190)
            flame = heat*flare*(1 + .31*variation(14))*level
            for c in range(2):
                bus[:, c] += flame*np.sqrt(.5 + .5*pan*(2*c-1))
            for delay in rng.uniform(.18, 11.7, 94):
                place("wood", at+delay, rng.uniform(.013, .060)*level,
                      pan+rng.uniform(-.08,.08), rng.uniform(1.2,2.1))
        elif name == "contact":
            place("contact", at, .47*level, pan)
        elif name.startswith(("door", "bumper", "panel", "bonnet", "fascia")):
            place("panel", at, .84*level, pan, rng.uniform(.83, 1.24))

    # Short opposite-side reflections and diffuse decay down the block.
    dry = bus.copy()
    for c in range(2):
        tail = np.arange(round(SR*.91)) / SR
        response = noise(103, 5100, len(tail)) * np.exp(-tail/.19)
        response[tail<.06] = 0
        response *= .115 / np.linalg.norm(response)
        bus[:, c] += signal.fftconvolve(dry[:, c], response)[:n]
        for delay, gain in [(.037, .22), (.094, .126), (.162, .068)]:
            k = round(SR*(delay + .006*c))
            if k < n:
                bus[k:, c] += gain*dry[:-k, 1-c]
    return bus


def write(folder, speed):
    data = json.loads((folder / "data.json").read_text())
    if not data["frames"] or not np.isfinite(speed) or speed <= 0:
        raise ValueError("Recording needs frames and positive speed")
    track = render(data)
    target = round(SR * len(data["frames"]) / data["fps"] / speed)
    if speed != 1:
        ratio = Fraction(1/speed).limit_denominator(1000)
        track = signal.resample_poly(track, ratio.numerator, ratio.denominator, axis=0)
        track = np.pad(track[:target], ((0, max(0, target-len(track))), (0,0)))
    # Linked stereo peak control, then short edge fades for hard video cuts.
    peak = maximum_filter1d(abs(track).max(axis=1), round(SR*.072))
    track /= uniform_filter1d(np.maximum(.56, peak*1.08), round(SR*.041))[:,None]
    t = np.arange(target)/SR
    fade = np.minimum(np.minimum(t/.046, (t[-1]-t)/.21), 1.)
    pcm = np.clip(track * fade[:,None] * .86, -.84, .84)  # leave headroom for AAC
    wavfile.write(folder / "mix.wav", SR, np.rint(pcm*32767).astype("<i2"))
    print(f"Stereo, {target} samples, {target/SR:.3f}s, peak {np.abs(pcm).max():.3f}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("speed", type=float)
    args = cli.parse_args()
    write(args.folder, args.speed)
