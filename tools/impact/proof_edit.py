"""Cut the synchronized Crash Lab comparison. See README for required captures."""
import argparse
import json
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy.signal import resample_poly
import block_audio

FPS = 30
SAMPLES = block_audio.SR // FPS
INK, PAPER, QUIET = "#10161d", "#f4f4ee", "#b0bfca"
OLD, NEW = "#8bc6ff", "#ffae63"
# First frame inclusive, last exclusive, repeats per source frame.
CARS = [('return', 0, 225, 1), ('return', 142, 193, 3), ('belt', 16, 68, 2),
        ('pillar', 0, 138, 1), ('pillar', 27, 58, 4)]
BLOCK = [('shop', 0, 156, 1), ('inside', 18, 90, 2),
         ('fuel', 0, 240, 1), ('fuel', 31, 78, 3)]
CLEAN = [('return', 0, 225, 1), ('belt', 0, 78, 1), ('pillar', 0, 138, 1),
         ('shop', 0, 156, 1), ('inside', 0, 96, 1), ('fuel', 0, 240, 1)]
TITLES = {'return': 'Two impacts   /   45 km/h start', 'belt': 'Driver response   /   First impact',
          'pillar': 'Offset impact   /   100 km/h start', 'shop': 'Storefront   /   90 km/h start',
          'inside': 'Inside the market   /   Glass and fixtures', 'fuel': 'Fuel drums   /   Partial collapse'}
FONTS = '/usr/share/fonts/truetype/'


@lru_cache(None)
def font(size, style='bold'):
    family = {'mono': 'dejavu/DejaVuSansMono-Bold', 'regular': 'liberation/LiberationSans-Regular',
              'bold': 'liberation/LiberationSans-Bold'}[style]
    return ImageFont.truetype(FONTS+family+'.ttf', size)


@lru_cache(None)
def read(folder):
    data = json.loads((folder / 'data.json').read_text())
    assert data['fps'] == FPS
    return data


def timing(data, key):
    return next(e['t'] for e in data['events'] if e['id'] == key)


def image(folder, i):
    with Image.open(folder / f'{i:04d}.jpg') as source:
        return source.convert('RGB').resize((768, 432), Image.Resampling.LANCZOS)


def bands(mode, data, row, right):
    t = row['t']
    if mode == 'return':
        return (row['pedal'].upper(), f"Collision surface inset   {max(0, row['gauge'])*100:.1f} cm",
                f"Max reverse   {row['travel']:.2f} m")
    if mode == 'belt':
        return ('PASSENGER VIEW' if right else 'SIDE VIEW',
                'Watch the head and shoulders rebound.' if right else 'The nose folds against the post.', '')
    if mode == 'pillar':
        attached = not row.get('missing')
        return ('OFFSET POST', 'Front-right wheel   ' + ('attached' if attached else 'detached'),
                f"Front crush   {row['crush']*100:.0f} cm")
    if mode in ('shop', 'inside'):
        reaction = ('Pedestrian moves before impact' if right else 'Pedestrian reacts on impact')
        other = 'Shelf and display case' if mode == 'inside' else reaction
        return ('INDOORS' if mode == 'inside' else 'STREET', other, f"Broken panes   {row['glass']}")
    start, fall = (timing(data, k) for k in ('blast', 'collapse'))
    stage = 'SECOND BLAST' if t >= timing(data, 'secondary') else 'FIRST BLAST' if t >= start else 'APPROACH'
    label = 'Upper floor supported' if t < fall else f"Support lost   {round((fall-start)*1000)} ms after blast"
    return stage, label, f"Broken panes   {row['glass']}"


def comparison(root, shot, i):
    mode, start, end, repeat = shot
    inside = mode == 'belt'
    left = root / 'five' / 'return' if inside else root / 'four' / mode
    right = root / 'five' / mode
    result = Image.new('RGB', (1536, 608), INK)
    d = ImageDraw.Draw(result)

    def label(x, y, txt, size, color=PAPER, style='bold', anchor='lm'):
        d.text((x, y), txt, fill=color, font=font(size, style), anchor=anchor)

    stamp = read(right)['frames'][i]['t']
    label(24, 30, 'ATUM', 30, NEW)
    label(128, 31, 'CRASH LAB', 20, QUIET, 'mono')
    label(768, 30, TITLES[mode], 29, anchor='mm')
    rate = 'REAL TIME' if repeat == 1 else f'REPLAY   1/{repeat} SPEED'
    label(1512, 30, f'{rate}   {stamp:04.2f} s', 20, QUIET if repeat == 1 else NEW, 'mono', 'rm')
    d.rectangle((0, 58, 1535, 103), '#1e2934')
    for side, folder in enumerate([left, right]):
        data = read(folder)
        row = data['frames'][i]
        assert abs(row['t'] - stamp) < .0005, 'Capture clocks differ'
        x = 768*side
        accent = NEW if side or inside else OLD
        version = '5.0' if side or inside else '4.0'
        state, note, second = bands(mode, data, row, side)
        d.rectangle((x, 58, x+6, 103), accent)
        label(x+24, 80, version, 28, accent)
        label(x+105, 81, state, 19, QUIET, 'mono')
        label(x+744, 80, f"{round(row['speed']*3.6)} km/h", 24, PAPER, 'mono', 'rm')
        result.paste(image(folder, i), (x, 104))
        label(x+24, 568, note, 24, PAPER)
        label(x+744, 568, second, 22, accent, 'bold', 'rm')
    d.rectangle((766, 58, 769, 589), INK)
    d.rectangle((24, 595, 1512, 598), '#354654')
    d.rectangle((24, 595, 24+round(1488*(i-start+1)/(end-start)), 598), NEW)
    return result


def check_take(root):
    # Each interior angle must follow the corresponding street simulation.
    for version in ['four', 'five']:
        a, b = [read(root/version/view)['frames'] for view in ('shop', 'inside')]
        for key in ('speed', 'glass', 'crush', 't'):
            assert np.allclose([r[key] for r in a[:96]], [r[key] for r in b[:96]], atol=.001), key
    for key in ('speed', 'crush', 't'):
        a, b = [read(root/'five'/view)['frames'] for view in ('return', 'belt')]
        assert np.allclose([r[key] for r in a[:78]], [r[key] for r in b[:78]], atol=.001), key


@lru_cache(None)
def sound_for(folder):
    # Always regenerate when editing a new capture, even in an old directory.
    block_audio.write(folder, 1.)
    return wavfile.read(folder/'mix.wav')


def mix(root, cuts, dest):
    # Use the right-hand event log throughout. Render only one set of impacts.
    audio = []
    for mode, start, end, repeat in cuts:
        folder = root / 'five' / mode
        rate, pcm = sound_for(folder)
        assert rate == block_audio.SR
        chunk = pcm[SAMPLES*start:SAMPLES*end].astype(float)
        assert len(chunk) == SAMPLES*(end-start)
        if repeat != 1:
            chunk = resample_poly(chunk, repeat, 1, axis=0)
        chunk[:960] *= np.linspace(0, 1, 960)[:, None]
        chunk[-2400:] *= np.linspace(1, 0, 2400)[:, None]
        audio.append(chunk)
    wavfile.write(dest, block_audio.SR, np.clip(np.vstack(audio), -29000, 29000).astype('<i2'))


def chapters(cuts, dest):
    lines = [';FFMETADATA1']
    frame = 0
    for mode, first, last, repeat in cuts:
        end = frame + (last - first) * repeat
        label = TITLES[mode].split('   /   ')[0]
        if repeat > 1:
            label += ' (replay)'
        lines.extend(['[CHAPTER]', f'TIMEBASE=1/{FPS}', f'START={frame}', f'END={end}', f'title={label}'])
        frame = end
    dest.write_text('\n'.join(lines) + '\n')


def edit(root, cuts, output, clean=False):
    sound = root/(output.stem+'.wav')
    mix(root, cuts, sound)
    metadata = sound.with_suffix('.ffmeta')
    chapters(cuts, metadata)
    size = '768x432' if clean else '1536x608'
    args = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', size,
            '-framerate', str(FPS), '-i', '-', '-i', str(sound), '-i', str(metadata),
            '-map', '0:v', '-map', '1:a', '-map_chapters', '2', '-c:v', 'libx264', '-threads', '3',
            '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac',
            '-b:a', '192k', '-movflags', '+faststart', str(output)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for shot in cuts:
            mode, first, last, repeat = shot
            for i in range(first, last):
                frame = image(root/'five'/mode, i) if clean else comparison(root, shot, i)
                raw = frame.tobytes()
                for _ in range(repeat):
                    encoder.stdin.write(raw)
    if encoder.returncode:
        raise RuntimeError('Encoding failed')
    print(output)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    check_take(args.root)
    edit(args.root, CARS+BLOCK, args.output/'Atum-5-Comparison.mp4')
    edit(args.root, CLEAN, args.output/'Atum-5-Gameplay.mp4', True)
