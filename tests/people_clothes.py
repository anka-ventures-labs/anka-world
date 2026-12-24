"""The makers of the clean clothes on invented bodies, no scan and no GarmentCode needed:
a skirt sewn and hung round a post, a sleeve that misses its arm, panels carried onto
another size, and shoes that fit a foot. Run: python tests/people_clothes.py"""
import json
import os
import sys
import tempfile
folder = tempfile.TemporaryDirectory(); os.environ['ATUM_HUMANS'] = folder.name+'/'
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'people'))
import numpy as np
import patterns
# the skeleton's names come with the body model, which is not here: a file with the same names and no body
source = open(os.path.join(sys.path[0], 'rig.py')).read(); said = {}; exec(source[source.index('BONES = ['):source.index('\nNAMES = [')], said); joints = [b[2] for b in said['BONES']]; joints += ['c_more%d' % i for i in range(127-len(joints))]
os.makedirs(folder.name+'/work/mhr/assets'); np.savez(folder.name+'/work/mhr/assets/rig.npz', joint_names=joints, joint_parents=np.r_[-1, np.zeros(126, int)], parameter_names=['none']*204)
from rig import NAMES

# --- patterns: an outline filled with even triangles, and the same triangles in a larger size
ring = np.vstack([patterns.along(np.array(c, float), n)[:-1] for c, n in (([[0, 0], [20, 0]], 16), ([[20, 0], [20, 30]], 24), ([[20, 30], [10, 24], [0, 30]], 18), ([[0, 30], [0, 0]], 24))])
P, T = patterns.filled(ring, 1.3)
size = lambda p, t: (lambda u, v: u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0])(p[t[:, 1]]-p[t[:, 0]], p[t[:, 2]]-p[t[:, 0]])/2
assert abs(np.abs(size(P, T)).sum()-(600-60)) < 1e-6, np.abs(size(P, T)).sum()             # the notch at the top stays out of it
assert not patterns.Outline(ring).contains_points([[10, 27], [-1, 5]]).any() and patterns.Outline(ring).contains_points([[10, 20]]).all()
large = patterns.carried(P, T, len(ring), ring*[1.4, 1.1]); a = size(large, T)/size(P, T)
assert np.abs(large-P*[1.4, 1.1]).max() < 1e-6 and np.abs(a-1.54).max() < 1e-6, (np.abs(large-P*[1.4, 1.1]).max(), a.min(), a.max())          # a plain stretch comes out as one
bent = ring+np.c_[1.5*np.sin(ring[:, 1]/6), 0*ring[:, 1]]; a = size(patterns.carried(P, T, len(ring), bent), T)/size(P, T); assert a.min() > .5, a.min()          # nothing turns over


# --- cloth: laid at its own scale, and no shadow of the photograph left in it
try: import cv2, fabric
except ImportError: print('SKIP the cloth in the picture: OpenCV is not installed')
else:
    x_ = np.arange(512)/512; lines = 100*(1+.3*np.sin(2*np.pi*x_*64))[None]*np.ones((512, 1)); photo = lines*(1+.4*np.sin(2*np.pi*x_))[:, None]; os.makedirs(folder.name+'/cloth')
    from PIL import Image
    Image.fromarray(np.repeat(photo[..., None], 3, 2).round().astype(np.uint8)).save(folder.name+'/cloth/test_basecolor.png'); Image.fromarray(lines.round().astype(np.uint8)).save(folder.name+'/cloth/test_height.png'); fabric.REAL['test'] = ('test', 64, 4., .01, 1.)
    class Flat: px, L, H, weave = 20., np.ones((640, 640), np.float32), np.zeros((640, 640), np.float32), np.ones((640, 640, 3), np.float32)
    fabric.real(Flat, 'test'); row = Flat.weave[:, :, 0]; f = np.abs(np.fft.rfft(row.mean(0)-row.mean()))
    assert f.argmax() == 128, f.argmax()          # 32 cm of it, four threads to a centimetre
    assert np.ptp(row.mean(1)) < .08 and abs(row.mean()-1) < .02 and abs(np.ptp(Flat.H)-.01) < .003, (np.ptp(row.mean(1)), row.mean(), np.ptp(Flat.H))


# --- shoes: right length, breadth and height for the foot
import shoes
g = np.stack(np.meshgrid(np.linspace(-.045, .045, 13), np.linspace(0, .08, 9), np.linspace(-.13, .13, 27), indexing='ij'), 3).reshape(-1, 3); foot = g+[-.1, 0, .05]
body = dict(X=np.vstack([foot, foot*[-1, 1, 1]]), part=np.array(['foot']*(2*len(g))), J=None); q = np.linspace(-1, 1, 21); last = np.stack(np.meshgrid(q*.149, np.linspace(-.077, .06, 6), q*.052, indexing='ij'), 3).reshape(-1, 3)
R, k, wide = shoes.shod(body, last, np.arange(len(last)))
assert abs(k-(.26+.012)/.280) < 1e-6 and abs(R[:, 0].mean()+.1) < .002 and abs((R[:, 2].max()+R[:, 2].min())/2-.05) < .002, (k, R.mean(0))
assert abs(R[:, 1].min()-(-.077-shoes.INSOLE)*k) < 1e-6 and R[:, 1].min() < -.02, R[:, 1].min()          # the bare sole lies on the insole, not on the ground
assert R[last[:, 0] > .1, 2].mean() > R[last[:, 0] < -.1, 2].mean() and np.ptp(R[:, 2]) > np.ptp(foot[:, 2]), 'the toe of the shoe is where the heel is'


# --- the drape: two panels sewn to a skirt and hung on a post that is thicker at the hips
try: import drape
except ImportError: print('SKIP the cloth itself: Warp is not installed'); print('PEOPLE CLOTHES OK'); sys.exit()
import warp as wp
from drape import astray, hang, over_seams
around, rows = 40, 41; y = np.linspace(.4, 1.3, rows); r = np.where(y > 1.1, .11, .11+.04*np.sin(np.clip((1.1-y)/.35, 0, 1)*np.pi/2)); w = np.arange(around)*2*np.pi/around
X = np.stack([np.outer(r, np.cos(w)), np.repeat(y[:, None], around, 1), np.outer(r, np.sin(w))], 2).reshape(-1, 3); i = np.arange((rows-1)*around); j = i//around*around+(i+1) % around; F = np.vstack([np.c_[i, i+around, j], np.c_[j, i+around, j+around]])
top, low = len(X), len(X)+1; X = np.vstack([X, [[0, 1.3, 0], [0, .4, 0]]]); a = np.arange(around); b = (a+1) % around; F = np.vstack([F, np.c_[a+(rows-1)*around, np.full(around, top), b+(rows-1)*around], np.c_[b, np.full(around, low), a]])
J = np.zeros((len(NAMES), 3)); J[:, 1] = 1.; B = np.zeros((len(X), len(NAMES))); B[:, NAMES.index('Hips')] = 1; J[NAMES.index('Spine'), 1] = 1.2; os.makedirs(folder.name+'/post'); part = np.array(['trunk']*len(X))
np.savez(folder.name+'/post/rest.npz', X=X, F=F, J=J, B=B, part=part)
nu, nv, half, long_ = 28, 24, 24., 40.; u, v = np.meshgrid(np.linspace(-half, half, nu+1), np.linspace(0, -long_, nv+1)); sheet = np.c_[u.ravel(), v.ravel()]; g = np.arange(len(sheet)).reshape(nv+1, nu+1); n = len(sheet)
t = np.vstack([np.c_[g[:-1, :-1].ravel(), g[1:, :-1].ravel(), g[:-1, 1:].ravel()], np.c_[g[1:, :-1].ravel(), g[1:, 1:].ravel(), g[:-1, 1:].ravel()]])
room = lambda z: np.c_[sheet[:, 0], sheet[:, 1]+112, np.full(n, z)]; twin = g[:, ::-1].ravel(); left = sheet[:, 0] < 0
data = dict(T=np.vstack([t, t+n]), names=np.array(['wb_front', 'wb_back']), panel_of=np.repeat([0, 1], n), seams=np.vstack([np.c_[g[:, k], g[:, k]+n] for k in (0, -1)]), twins=np.vstack([np.c_[twin[left], np.arange(n)[left]], np.c_[twin[left]+n, np.arange(n)[left]+n]]))
os.makedirs(folder.name+'/patterns/measures'); json.dump({'at': {'hips': 1.0}}, open(folder.name+'/patterns/measures/post.json', 'w')); np.savez(folder.name+'/patterns/skirt.npz', **data, **{'flat/post': np.vstack([sheet, sheet]), 'room/post': np.vstack([room(25.), room(-25.)])})
out = hang('skirt', 'post', {'waist': ['hips', 12.], 'closing': 80, 'filling': 80, 'hanging': 90, 'settling': 30}, say=False); V = out[0]
sewn = np.linalg.norm(V[data['seams'][:, 0]]-V[data['seams'][:, 1]], axis=1).max(); assert sewn < 1e-9, 'a seam is open by %.1f cm' % (100*sewn)
off = np.hypot(V[:, 0], V[:, 2])-np.interp(V[:, 1], y, r); assert off.min() > -.001, 'the skirt is %.1f mm inside the body' % (-1000*off.min())
one = V[data['twins'][:, 0]]*[-1, 1, 1]-V[data['twins'][:, 1]]; assert np.abs(one).max() < .01, 'the two sides differ by %.1f mm' % (1000*np.abs(one).max())
hem = V[np.r_[g[-1], g[-1]+n], 1]; assert np.ptp(hem) < .03 and .66 < hem.mean() < .76, (np.ptp(hem), hem.mean())
e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); d = np.linalg.norm(V[e[:, 0]]-V[e[:, 1]], axis=1)*100/np.linalg.norm(sheet[e[:, 0]]-sheet[e[:, 1]], axis=1); assert np.median(d) < 1.05 and np.quantile(d, .99) < 1.4, (np.median(d), np.quantile(d, .99))

# a point of the body that stands up between three points of the cloth
g = np.arange(81).reshape(9, 9); flat_ = np.stack(np.meshgrid(np.linspace(-.06, .06, 9), np.linspace(-.06, .06, 9), indexing='ij'), 2).reshape(-1, 2); cloth = np.c_[flat_[:, 0], np.full(81, .003), flat_[:, 1]]; CT = np.vstack([np.c_[g[:-1, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, :-1].ravel()], np.c_[g[1:, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, 1:].ravel()]])
fine = np.stack(np.meshgrid(np.linspace(-.06, .06, 61), np.linspace(-.06, .06, 61), indexing='ij'), 2).reshape(-1, 2); k = np.arange(61*61).reshape(61, 61); bump = np.c_[fine[:, 0], .009*np.exp(-(((fine-[.0075, .0075])**2).sum(1)/.004**2)), fine[:, 1]]; BT = np.vstack([np.c_[k[:-1, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, :-1].ravel()], np.c_[k[1:, :-1].ravel(), k[:-1, 1:].ravel(), k[1:, 1:].ravel()]])
from fit import nearest
under = lambda c: float(((bump-nearest(bump, c, CT)[3])[:, 1]).max())
assert under(cloth) > .004 and under(drape.cleared(cloth, CT, bump, BT)[0]) < 0, (under(cloth), under(drape.cleared(cloth, CT, bump, BT)[0]))

# a sleeve round the arm, and one that lies on it
s = np.linspace(0, 1, 13); w = np.arange(24)*2*np.pi/24; J = np.zeros((len(NAMES), 3)); J[NAMES.index('LeftUpperArm')], J[NAMES.index('LeftLowerArm')], J[NAMES.index('LeftHand')] = [20, 0, 0], [50, 0, 0], [75, 0, 0]
J[[NAMES.index('Right'+q) for q in ('UpperArm', 'LowerArm', 'Hand')]] = [[-20, 0, 0], [-50, 0, 0], [-75, 0, 0]]
tube = np.stack([np.repeat(20+55*s[:, None], 24, 1), np.tile(7*np.cos(w), (13, 1)), np.tile(7*np.sin(w), (13, 1))], 2).reshape(-1, 3); i = np.arange(12*24); j = i//24*24+(i+1) % 24; S = np.vstack([np.c_[i, i+24, j], np.c_[j, i+24, j+24]]); both = np.vstack([S, S+len(tube)]); names = ['left_sleeve_f', 'left_cuff']
low = J.copy(); low[NAMES.index('LeftHand')] = [20+55*np.cos(.7), -55*np.sin(.7), 0]; low[NAMES.index('RightHand')] = low[NAMES.index('LeftHand')]*[-1, 1, 1]          # arms that hang 40 degrees: the flat sleeves are laid along them
flat_ = np.vstack([tube, tube*[-1, 1, 1]])*[1, 1, 0]; laid = drape.along_arms(flat_, np.zeros(len(flat_), int), ['left_sleeve_f'], low)[:, :2]; end = laid[:len(tube)][-24:]
assert np.linalg.norm((end.max(0)+end.min(0))/2-low[NAMES.index('LeftHand'), :2]) < 1.2 and abs(laid[:24, 1].mean()-3.5) < .1 and np.abs(laid[:len(tube)]*[-1, 1]-laid[len(tube):]).max() < 1e-6, end.mean(0)
mirror = tube*[-1, 1, 1]; assert astray(np.vstack([tube, mirror]), both, J, names, {}) == [], astray(np.vstack([tube, mirror]), both, J, names, {})
assert astray(np.vstack([tube+[0, 0, 9], mirror]), both, J, names, {}) == ['Left forearm', 'Left upper arm', 'Left wrist'], astray(np.vstack([tube+[0, 0, 9], mirror]), both, J, names, {})
print('PEOPLE CLOTHES OK: seams shut, %.1f mm off the body at the closest, sides alike to %.1f mm, hem level to %.0f mm' % (1000*off.min(), 1000*np.abs(one).max(), 1000*np.ptp(hem)))
