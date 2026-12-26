"""Somebody beside their pictures, and every measure of how far apart they are: python report.py NAME

Takes what make.py has drawn. Writes NAME/report.png (pictures on the left, person on the right) and NAME/report.json, and prints one line for
each measure: fine, or LOOK. It says what can be measured. Whether somebody is like themselves is for eyes to say.
"""
import json
import os
import sys
import numpy as np
from outfit import *
import build
import figure
import targets as tg
from make import judged


def sagging(NAME, part):
    """How many millimetres the head as fitted to face.png reaches below the jaw that is seen there from the front."""
    from picture import hanging_under, JAW
    Z = np.load(ROOT+NAME+'/face_fit.npz'); b = np.load('mhr/assets/lod1.npz')['base_shape']/100.; h = part == 'head'; on = h & (b[:, 2] > b[h][:, 2].max()-.09) & (b[:, 1] < b[h][:, 1].min()+.075) & (np.abs(b[:, 0]) < .045)
    q = (Z['X'][on]-Z['top'])@Z['r0'].T; k = float(Z['far'])/(float(Z['far'])-q[:, 2])*float(Z['s0']); return max(0., float(hanging_under(np.c_[Z['t0'][0]+q[:, 0]*k, Z['t0'][1]-q[:, 1]*k], Z['marks'][0][JAW]).max())/float(Z['s0'])*1000)


def far(NAME):
    how = settings(NAME)['picture']; want = tg.wanted(how); R = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True); X = R['X_true'] if 'X_true' in R else R['X']; J = R['J']; got = tg.read(X.astype(float), R['F'].astype(np.int64), R['part'], J.astype(float), dict(zip(R['tip_names'], R['tips'])))
    s = Scene(NAME, 'suit'); q = {k: b-a for k, (a, b) in build.compare(s).items()}; off = {'eyes apart': got['ipd_mm']-want['ipd_mm'], 'height': got['height_cm']-want['height_cm'], 'neck': q['neck, narrowest'], 'shoulders': q['across, +0 cm from the joints'], 'arms': np.mean([q['upper arm'], q['forearm']]), **{k: q[k] for k in ('waist', 'seat', 'deep at the chest', 'deep at the waist')}}
    F = np.load(ROOT+NAME+'/person.npz', allow_pickle=True)['F'].astype(int); own = np.zeros(s.masks[0].shape, np.uint8); [cv2.fillConvexPoly(own, t, 1) for t in s.at(s.P, 0)[F].round().astype(np.int32)]; hs = np.arange(s.J['Hips'][1]-.12, s.J['Spine'][1]+.14, .01); w = [np.ptp(figure.edges(m > 0, s, 0, hs, s.J, F, s.P, across), axis=1) for m in (s.masks[0], own)]; low = hs < s.J['Hips'][1]+.06; off['hips to waist'] = (lambda a, b: b-a)(*(q_[low].max()/q_[~low].min() for q_ in w)); off['chin, hangs below the jaw'] = sagging(NAME, R['part']); off['ridges down the front, too many'] = figure.ridges(X.astype(float), R['part'])-1; return off


if __name__ == '__main__':
    import hairmask; from PIL import ImageDraw; from beside import read as colours; from picture import panels
    NAME = sys.argv[1]; D = ROOT+NAME+'/drawn/'; off = far(NAME); head = Image.open(D+'head.png').convert('RGB'); a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png'); w = head.width//3; Y = [colours(np.asarray(c).astype(np.float32))[0] for c in (head.crop((0, 0, w, head.height)), Image.fromarray(np.clip(a[:, cut[0]:cut[1], ::-1], 0, 255).astype(np.uint8)))]; from make import hue; off['hair, light'], off['hair, brown'] = (float(f(Y[0])-f(Y[1])) for f in (lambda c: np.dot(c, [.3, .59, .11]), hue)); q_ = [np.asarray(colours(np.asarray(c).astype(np.float32))[2]) for c in (head.crop((0, 0, w, head.height)), Image.fromarray(np.clip(a[:, cut[0]:cut[1], ::-1], 0, 255).astype(np.uint8)))]; off['skin'] = float(max(q_[0]-q_[1], key=abs))
    lines = judged(off)+(['       neck: under hair, nobody can say'] if not np.isfinite(off['neck']) else []); print('\n'.join(lines)); json.dump({'off': {k: round(float(v), 3) for k, v in off.items()}, 'look': [l[6:] for l in lines if l.startswith('LOOK')]}, open(ROOT+NAME+'/report.json', 'w'), indent=1)
    fit = lambda p, h: (lambda i: i.resize((round(i.width*h/i.height), h)))(Image.open(p).convert('RGB')); P = ROOT+f'pictures/{NAME}/'; l = [fit(P+'body.png', 640), fit(P+'face.png', 560)]; r = [fit(D+'whole.png', 640), head.resize((round(head.width*560/head.height), 560))]; x = max(i.width for i in l)+8; o = Image.new('RGB', (x+max(i.width for i in r), 640+8+560+22*len(lines)+12), (18, 18, 20)); d = ImageDraw.Draw(o)
    for i, y in ((0, 0), (1, 648)): o.paste(l[i], (0, y)); o.paste(r[i], (x, y))
    [d.text((10, 1216+22*i), q, fill=(240, 170, 90) if q.startswith('LOOK') else (170, 200, 170)) for i, q in enumerate(lines)]; o.save(ROOT+NAME+'/report.png')
