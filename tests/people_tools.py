"""tools/people/fit.py on made-up bodies: a sleeve moves from a thin arm to a
thick one, keeps its folds, ends up outside the skin and takes the right bones.
Needs numpy, scipy and libigl. No scan and no body model."""
import os
import sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'people'))
import itertools
import json
from fit import belted, clear, closed, crotch, depth, evened, facing, follow, loops, nearest, raised, sewn_up, standoff, transfer, tuck, unfrayed
from ear import slid
from trimath import normals
import tape


def limb(radius, length, rows=48, around=40, start=0.):
    """A tube along y with its outside outwards."""
    y = np.linspace(start, start+length, rows); a = np.linspace(0, 2*np.pi, around, endpoint=False)
    r = radius(y) if callable(radius) else np.full(rows, radius)
    V = np.stack([np.outer(r, np.sin(a)), np.repeat(y[:, None], around, 1), np.outer(r, np.cos(a))], 2).reshape(-1, 3)
    i = np.arange(rows*around).reshape(rows, around); j = np.roll(i, -1, 1)
    F = np.vstack([np.c_[i[:-1].ravel(), j[:-1].ravel(), i[1:].ravel()], np.c_[j[:-1].ravel(), j[1:].ravel(), i[1:].ravel()]])
    out = normals(V, F)[:, [0, 2]]*V[:, [0, 2]]
    return V, F if out.sum() > 0 else F[:, ::-1]


for thick, bend in ((.065, 0.), (.04, .012)):          # a stouter wearer and one with a bulge
    slim, F = limb(.045, .6)
    wearer, _ = limb(lambda y: thick+bend*np.sin(np.pi*y/.6)**2, .6)
    joint = np.clip((slim[:, 1]-.25)/.1, 0, 1); W = np.c_[1-joint, joint]       # two bones, the joint in the middle
    sleeve, SF = limb(lambda y: .052+.004*np.sin(y*90), .4, 60, 44, .1)
    SW, sure = transfer(sleeve, SF, slim, F, W)
    assert sure.mean() > .95, sure.mean()
    want = np.clip((sleeve[:, 1]-.25)/.1, 0, 1)
    assert np.abs(SW[:, 1]-want).max() < .12, np.abs(SW[:, 1]-want).max()
    moved = follow(sleeve, W, SW, slim, wearer)
    fitted, left = clear(moved, SF, wearer, F, .003)
    d, _, _, c = nearest(fitted, wearer, F)
    radius = np.linalg.norm(fitted[:, [0, 2]], axis=1); skin = np.linalg.norm(c[:, [0, 2]], axis=1)
    assert left < 1e-4 and (radius-skin).min() > .002, (left, (radius-skin).min())
    assert (radius-skin).max() < .016, (radius-skin).max()
    fold = radius.reshape(60, 44).mean(1)-skin.reshape(60, 44).mean(1)
    assert np.ptp(fold) > .005, np.ptp(fold)                                    # the folds are still there
    # cloth pushed into the body comes out again
    sunk, left = clear(fitted-normals(fitted, SF)*.012, SF, wearer, F, .003)
    d, _, _, c = nearest(sunk, wearer, F)
    assert (np.linalg.norm(sunk[:, [0, 2]], axis=1)-np.linalg.norm(c[:, [0, 2]], axis=1)).min() > .002
# how far cloth lies off the skin, and a coat that runs outside a shirt
skin, F = limb(.05, .6); shirt, _ = limb(lambda y: .058+.006*np.sin(np.pi*(y-.1)/.4), .4, 60, 44, .1); every = np.ones(len(skin), bool)
off = standoff(shirt, skin, F, every); at = (skin[:, 1] > .13) & (skin[:, 1] < .47)
assert .0075 < off[at].min() and .012 < off[at].max() < .0155, (off[at].min(), off[at].max())
coat, CF = limb(.054, .4, 60, 44, .1)
at = np.linalg.norm(coat[:, None]-skin[None], axis=2).argmin(1); over, left = clear(coat, CF, skin, F, off[at]+.003)
gap = np.linalg.norm(over[:, [0, 2]], axis=1)-np.linalg.norm(shirt[:, [0, 2]], axis=1)
assert gap[(coat[:, 1] > .13) & (coat[:, 1] < .47)].min() > .0005, gap.min()
aside = (skin[:, 1] > .55) & (skin[:, 1] < .575); assert off[aside].max() < .001 < standoff(shirt, skin, F, every, 4)[aside].min()
# a sheet with a flap that hangs on by a 6 mm bridge loses the flap and nothing else
i = np.arange(101*61).reshape(101, 61); SV = np.stack([(i//61)*.002, (i%61)*.002, i*0.], 2).reshape(-1, 3); q = np.c_[i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()]; ST = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
at = SV[ST].mean(1); gone_ = (at[:, 0] > .12) & (at[:, 0] < .14) & (np.abs(at[:, 1]-.06) > .003); UV, UT = unfrayed(SV, ST[~gone_], .006)
assert UV[:, 0].max() < .13 and UV[:, 0].min() == 0 and np.ptp(UV[:, 1]) > .118, (UV.min(0), UV.max(0))
area = lambda v, t: np.linalg.norm(np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]), axis=1).sum()/2; assert .97 < area(UV, UT)/(.12*.12) < 1.01, area(UV, UT)
# the inside of a turned collar is known by the way it looks, the outside and cloth far from an edge are not
out_, OF = limb(.06, .3, 60, 44, .15); in_, IF = limb(.056, .02, 5, 44, .43); y_ = np.arange(44); ring = np.c_[out_.shape[0]-44+y_, out_.shape[0]-44+np.roll(y_, -1), len(out_)+176+y_]; ring2 = np.c_[out_.shape[0]-44+np.roll(y_, -1), len(out_)+176+np.roll(y_, -1), len(out_)+176+y_]
CV = np.vstack([out_, in_]); CT = np.vstack([OF, IF[:, ::-1]+len(out_), ring, ring2]); f_ = facing(CV, CT, skin, F, .03)
assert f_[len(out_):len(out_)+88].all() and not f_[:len(out_)-132].any(), (f_[len(out_):].mean(), f_[:len(out_)].mean())
# skin missed under a garment counts as covered, a neckline stays open
under = (skin[:, 1] > .1) & (skin[:, 1] < .4); holes = under.copy(); holes[[900, 901, 940]] = False
assert under[[900, 901, 940]].all() and closed(holes, F)[under].all() and not closed(holes, F)[~under].any()
# how deep inside falls to nothing where cover ends, even far from the garment's own edge
deep = depth(under, np.full(len(skin), .1), skin); assert deep[~under].max() == 0 and deep[under].min() < .015 and .09 < deep.max() <= .1

# a shirt that fits already keeps its size when its owner is measured again and turns out stouter
from fit import settle, clearance, finer, harmonic, blend_weights
old, F = limb(.045, .6); new, _ = limb(.055, .6); joint = np.clip((old[:, 1]-.25)/.1, 0, 1); W = np.c_[1-joint, joint]; part = np.full(len(old), 'arm')
a = dict(X=old, true=old, J=np.array([[0, 0, 0], [0, .3, 0.]]), B=W, part=part); b = {**a, 'X': new, 'true': new, 'J': a['J']+[[0, 0, 0], [0, .02, 0]]}
shirt, SF = limb(.06, .4, 60, 44, .1); SW, _ = transfer(shirt, SF, old, F, W); on = settle(shirt, SF, SW, a, b)
assert np.abs(np.linalg.norm(on[:, [0, 2]], axis=1)-.06).max() < .001 and abs((on[:, 1]-shirt[:, 1]).max()-.02) < .002, 'the shirt grew with the body or did not go with the bones'
b['X'] = new*[.9, 1, .9]; on = settle(shirt, SF, SW, a, b); assert np.linalg.norm(on[:, [0, 2]], axis=1).mean() < .0565, 'the shirt did not follow the skin where it was moved'
# how far cloth stands off, also between the corners of a coarse body, and only where there is cloth
n = old*[1, 0, 1]; n /= np.linalg.norm(n, axis=1, keepdims=True); h, there = clearance(old, n, shirt, SF); y = old[:, 1]
assert np.abs(h[(y > .12) & (y < .48)]-.015).max() < .0008 and there[(y > .12) & (y < .48)].all() and not there[(y < .07) | (y > .53)].any(), 'clearance'
V2, F2, halves = finer(old, F); assert len(F2) == 4*len(F) and np.allclose(V2[len(old):], old[halves].mean(1)) and np.linalg.norm(np.cross(V2[F2[:, 1]]-V2[F2[:, 0]], V2[F2[:, 2]]-V2[F2[:, 0]]), axis=1).min() > 0
from trimath import adjacency
known = (y < .01) | (y > .59); run = harmonic(adjacency(F, len(old)), np.where(y > .3, 1., 0.), known); assert np.abs(run-y/.6).max() < .06, 'the unknown is not spread evenly'
# weights found from poses alone: a skin made with known weights gives them back
rng = np.random.default_rng(0); from scipy.spatial.transform import Rotation as Ro
M = np.zeros((30, 3, 3, 4)); M[:, :, :3, :3] = np.eye(3)
for k in range(30):
    for j, at in ((1, .3), (2, .45)): R = Ro.from_rotvec(rng.normal(0, .6, 3)).as_matrix(); M[k, j, :, :3] = R; M[k, j, :, 3] = np.array([0, at, 0])-R@[0, at, 0]
true = np.c_[1-joint, joint*.7, joint*.3]; Q = np.einsum('kvab,vb->kva', np.einsum('vj,kjab->kvab', true, M), np.c_[old, np.ones(len(old))])
C = np.tile([0, 1, 2], (len(old), 1)); got = blend_weights(old, M, Q, C, np.full((len(old), 3), 1/3), rounds=600)
made = np.einsum('kvab,vb->kva', np.einsum('vj,kjab->kvab', got, M), np.c_[old, np.ones(len(old))]); assert np.linalg.norm(made-Q, axis=2).max() < .002 and np.allclose(got.sum(1), 1) and got.min() >= 0, np.linalg.norm(made-Q, axis=2).max()
# a loop is found where the motion comes back, and closes without slowing down
from loops import close, window
t = np.arange(400)/30; beat = 2*np.pi/1.7
x = np.stack([np.stack([np.sin(beat*t+j), np.cos(beat*t*1.0+2*j), 0*t], 1)*.2 for j in range(4)], 1); x[:60] += .5*np.sin(np.arange(60)[:, None, None])        # restless at first
way = np.stack([0*t, 0*t, t*1.1], 1); apart, a, b = window(x, way, 30, 1., 2.5, 8, least=.5)
assert a >= 58 and abs((b-a)/30-1.7) < .04 and apart < .06, (apart, a, b)
assert window(x, way*0, 30, 1., 2.5, 8, least=.5)[0] > 8, 'a walk on the spot is no walk'
assert window(x, way, 30, 1., 2.5, 8, climb=-.2)[0] > 8, 'level ground is no flight of stairs'
from scipy.spatial.transform import Rotation as Ro
turn = np.linspace(0, 1.9*np.pi, 60); q = Ro.from_euler('y', turn[:, None]).as_quat(); c = close(q, 12); left = np.array([(Ro.from_quat(c[i+1])*Ro.from_quat(c[i]).inv()).magnitude() for i in range(59)])
assert (Ro.from_quat(c[-1])*Ro.from_quat(c[0]).inv()).magnitude() < 1e-6
assert left.min() > .8*left[0] and left.max() < 1.6*left[0], (left.min(), left.max(), left[0])

# a loose shirt goes into trousers: free above the waist, close to the skin below it, sleeves untouched
body, BF = limb(lambda y: .13+.02*np.sin(6*y), .9, 90, 60); shirt, SF = limb(.18, .6, 60, 60, .2); names = ['Spine', 'LeftUpperArm']; W = np.tile([1., 0], (len(shirt), 1))
V, line = tuck(shirt, SF, W, body, BF, names, .45, .3); off = np.linalg.norm(V[:, [0, 2]], axis=1)-(.13+.02*np.sin(6*V[:, 1])); y = shirt[:, 1]
assert off[y > .56].min() > .02 and .002 < off[y < .45].min() and off[y < .45].max() < .006 and (line < 0)[y > .31].all() and (line > 0)[y < .29].all(), (off[y > .56].min(), off[y < .45].min(), off[y < .45].max())
V, _ = tuck(shirt, SF, W[:, ::-1], body, BF, names, .45, .3); assert np.abs(V-shirt).max() < 1e-3, 'a sleeve was drawn in'
# trousers that stood off are drawn in to the same distance all round, and their edge is level
legs, LF = limb(lambda y: .2+.03*np.cos(9*y), .5, 50, 60); legs[:, 0] *= 1.15; way = np.arctan2(legs[:, 0], legs[:, 2]); above = legs[:, 1]-.42; legs[:, 1] += .015*np.cos(way)
V = belted(legs, LF, None, body, BF, above, .44); off = np.linalg.norm(V[:, [0, 2]], axis=1)-(.13+.02*np.sin(6*V[:, 1])); edge = np.abs(above) < .006; band = (above > -.034) & (above < .002)
assert np.ptp(V[edge, 1]) < .012 and abs(V[edge, 1].mean()-.44) < .006, V[edge, 1]
assert .007 < off[band].min() and off[band].max() < .011 and off[above < -.25].min() > .02, (off[band].min(), off[band].max(), off[above < -.25].min())
# a slit is sewn up, a cuff stays open
tube, F = limb(.05, .4); hole = np.isin(np.arange(len(F)), [900, 901, 902, 2780, 2781, 2782]); V, T = sewn_up(tube, F[~hole], .12); assert len(loops(F)) == 2 and len(loops(F[~hole])) > 2 and len(loops(T)) == 2, (len(loops(F[~hole])), len(loops(T)))

# which piece of cloth goes where: the cut is the cheapest there is
from lend import LUMA, Stripes, evenly, quilt, spread, swap
rng = np.random.default_rng(0)
for _ in range(20):
    n = 9; e = np.array([(i, j) for i in range(n) for j in range(i+1, n) if rng.random() < .35]); now, new = rng.random(n)*2, rng.random(n)*2; both = rng.random(len(e)); first, second = both*.5+rng.random(len(e)), both*.5+rng.random(len(e))
    cost = lambda x: np.where(x, new, now).sum()+np.where(x[e[:, 0]] & x[e[:, 1]], 0, np.where(x[e[:, 0]], second, np.where(x[e[:, 1]], first, both))).sum()
    assert cost(swap(now.copy(), new.copy(), both, first, second, e)) < min(cost(np.array(x)) for x in itertools.product((False, True), repeat=n))+.01
# a seam runs where two pieces look alike, not where each happens to be worth a little more
row = np.arange(60); tone = np.stack([np.where((row > 25) & (row < 40), 0., .5), np.where((row > 25) & (row < 40), 1., .5)], 1); alone = np.stack([row*.02, 1.2-row*.02], 1); alone[:5, 1] = alone[55:, 0] = 5
use = quilt(alone, tone, np.stack([row[:-1], row[1:]], 1)); at = np.flatnonzero(np.diff(use)); assert len(at) == 1 and not 24 < at[0] < 40, at
# stripes across a hole: a tube striped along its length and twisted, a third of it unseen, compared with the truth
tube, F = limb(.0516, .5, 160, 100); N = normals(tube, F); turn_ = np.arctan2(tube[:, 0], tube[:, 2]); u = (turn_/(2*np.pi)*6+tube[:, 1]*14) % 1; truth = np.where((u < .3)[:, None], [40., 50, 90], np.where(((u > .5) & (u < .62))[:, None], [250., 215, 210], [240., 238, 235]))
hole = (np.abs(turn_) < 1.1) & (tube[:, 1] > .12) & (tube[:, 1] < .4); few = evenly(tube, N, .005); P, n = tube[few], N[few]; seen = ~hole[few]; ax = np.tile([0., 1, 0], (len(few), 1)); seen_c = np.where(seen[:, None], truth[few], 128)
S = Stripes(P, n, ax, seen_c.astype(np.float32), seen, 1/np.hypot(6/(2*np.pi*.0516), 14)); got = S.color(tube[hole], N[hole]); right = ((got@LUMA < 140) == (truth[hole]@LUMA < 140)).mean(); assert right > .9, right
assert np.abs(spread((P, n), P[:, 1], tube, N)-tube[:, 1]).max() < .006

# --- hair and lids: tools/people/strands.py ---
from strands import buried, close as shut, closed_top, eased, height, over, rims, thinned, tidy, tucked
from trimath import adjacency


def dome(radius, down, rows, around, first=0.):
    """A cap of a ball, open below, and at the top too where first > 0."""
    t = np.linspace(first, down, rows); a = np.linspace(0, 2*np.pi, around, endpoint=False)
    V = np.stack([np.outer(np.sin(t), np.sin(a)), np.repeat(np.cos(t)[:, None], around, 1), np.outer(np.sin(t), np.cos(a))], 2).reshape(-1, 3)*radius
    i = np.arange(rows*around).reshape(rows, around); j = np.roll(i, -1, 1); F = np.vstack([np.c_[i[:-1].ravel(), i[1:].ravel(), j[:-1].ravel()], np.c_[j[:-1].ravel(), i[1:].ravel(), j[1:].ravel()]])
    c = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); F = F[np.linalg.norm(c, axis=1) > 1e-12]; c = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]])
    return V, F if (c*V[F].mean(1)).sum() > 0 else F[:, ::-1]


skull, SF_ = dome(.09, 2.6, 80, 120, 1e-4)
# a hole in the crown is closed at the height the hair has there, facing out, and the hem stays open
for high, wide_ in ((.010, .30), (.004, .15)):
    H, T = dome(.09+high, 1.4, 40, 60, wide_); D = np.tile([0., -1, 0], (len(H), 1)); H2, T2, D2 = closed_top(H, T, D, skull, SF_)
    assert len(rims(T)) == 120 and len(rims(T2)) == 60 and len(D2) == len(H2), (len(rims(T)), len(rims(T2)))
    off_ = height(H2[len(H):], skull, SF_)[0]; assert np.abs(off_-high).max() < .0025, (off_.min(), off_.max())
    c = np.cross(H2[T2[:, 1]]-H2[T2[:, 0]], H2[T2[:, 2]]-H2[T2[:, 0]]); assert ((c*H2[T2].mean(1)).sum(1) > 0).all()
# wide faces cut across a round skull: afterwards no point of any face is under it, and the shell stays near
shell, ST = dome(.0915, 1.2, 5, 9, 1e-4); mid = lambda V: height(V[ST].mean(1), skull, SF_)[0]; assert mid(shell).min() < -.002
up_ = over(shell, ST, skull, SF_, .0); assert mid(up_).min() > .0010 and height(up_, skull, SF_)[0].max() < .012, (mid(up_).min(), height(up_, skull, SF_)[0].max())
# hair that ran deep under the shoulder goes, with its crumbs. A lock that was always small stays
tube, TF = limb(.05, .6); lock, LF = limb(.004, .03, 4, 8, .1); lock[:, 0] += .1; V = np.vstack([tube, lock]); F_ = np.vstack([TF, LF+len(tube)])
h_ = np.where((V[:, 1] > .2) & (V[:, 1] < .3), -.02, .01); h_[(np.abs(V[:, 1]-.25) < .008) & (V[:, 0] > .045) & (V[:, 0] < .06)] = .01
keep = buried(V, F_, h_, V[:, 1] < .5); y_ = V[F_].mean(1)[:, 1]; assert keep[len(TF):].all() and not keep[:len(TF)][(y_[:len(TF)] > .21) & (y_[:len(TF)] < .29)].any() and keep[:len(TF)][(y_[:len(TF)] < .18) | (y_[:len(TF)] > .32)].all()
assert buried(V, F_, h_, V[:, 1] < 0).all()
# a strand pushed off a shoulder bends before it, and still clears it
row = 40; y_ = np.linspace(.4, 0, row); card = np.stack([np.repeat(np.c_[y_*0, y_*0+.01], 1, 1), np.repeat(y_[:, None], 2, 1), np.zeros((row, 2))], 2).reshape(-1, 3); push = np.zeros_like(card); push[card[:, 1] < .2, 2] = .03
bent = eased(np.vstack([card, card]), np.vstack([push, push*0]), [row, row]); z_ = bent[:2*row:2, 2]; assert (z_ >= push[::2, 2]-1e-6).all() and np.abs(np.diff(z_)).max() < .006 and z_[0] < 1e-3 and (bent[2*row:] == card).all(), np.abs(np.diff(z_)).max()
# cut-out hair by its size: a narrow parting closes, a forehead does not, shreds and scraps go
g_ = np.arange(0, .12, .0005); px_ = np.stack(np.meshgrid(g_, g_), 2).reshape(-1, 2); p_ = np.c_[px_, px_[:, :1]*0]; x_, y_ = px_.T
al_ = np.ones(len(p_)); al_[(y_ > .06) & (np.abs(x_-.03) < .003)] = 0; al_[(y_ > .06) & (x_ > .06)] = 0          # above: a parting and a forehead
al_[(y_ < .05) & (x_ > .05)] = 0; shred = (y_ < .05) & (x_ > .05) & (x_ < .08) & (np.abs(y_-.02) < .002); scrap = (np.hypot(x_-.10, y_-.02) < .008); al_[shred | scrap] = 1; al_[(y_ < .05) & (x_ > .05) & ~shred & ~scrap] = .2
out_ = tidy(p_, al_, np.array([[-1., 0, 0]]), y_ > .06, y_ < .05, y_ < .05); assert (out_[(y_ > .065) & (x_ < .055)] == 1).all() and (out_[(y_ > .06) & (x_ > .072)] == 0).all()
assert (out_[(x_ > .058) & (y_ < .045)] == 0).all() and (out_[(x_ < .045) & (y_ < .045)] == 1).all(), (out_[shred].mean(), out_[scrap].mean())


# lids over a ball, one with a heavy fold hanging over it: they meet, nothing enters the ball and the fold stays in front
for fold in (0., .006):
    n_, m_ = 60, 34; a_ = np.linspace(0, 2*np.pi, n_, endpoint=False); k_ = np.linspace(0, 1, m_); rx, ry = .013+.024*k_, .0045+.030*k_; ex, ey_ = np.outer(rx, np.cos(a_)), np.outer(ry, np.sin(a_)); r_ = .0128
    deep_ = np.sqrt(np.maximum((r_+.004*k_[:, None])**2-(ex*.6)**2-np.minimum(np.abs(ey_), .0105)**2, 1e-6)); lift_ = np.maximum(np.sin(a_), 0)[None]*np.exp(-((k_-.25)/.1)**2)[:, None]*fold
    X_ = np.stack([ex*.6, ey_-lift_*.8, deep_+lift_], 2).reshape(-1, 3); i = np.arange(n_*m_).reshape(m_, n_); j = np.roll(i, -1, 1); FF = np.vstack([np.c_[i[:-1].ravel(), i[1:].ravel(), j[:-1].ravel()], np.c_[j[:-1].ravel(), i[1:].ravel(), j[1:].ravel()]])
    ring = i[0]; c0 = np.zeros(3); mv = np.zeros_like(X_); high_ = np.sin(a_) > .5; mv[i[0]] = np.c_[a_*0, -np.maximum(np.sin(a_), 0)*.007, a_*0]
    got = shut(X_, mv, c0, FF, ring); P_ = X_+got; R_, R0 = np.linalg.norm(P_, axis=1), np.linalg.norm(X_, axis=1); near_ = (np.linalg.norm(X_, axis=1) < .028)
    lo_ = np.sin(a_) < -1e-6; o_ = np.argsort(P_[ring][lo_][:, 0]); gap_ = P_[ring][high_][:, 1]-np.interp(P_[ring][high_][:, 0], P_[ring][lo_][o_][:, 0], P_[ring][lo_][o_][:, 1])
    assert gap_.max() < 0 and gap_.min() > -.0025, (gap_.min(), gap_.max()); assert np.linalg.norm(got, axis=1).max() < .016, np.linalg.norm(got, axis=1).max()
    faces_ = FF[np.linalg.norm(X_[FF].mean(1), axis=1) < .02]; start_ = np.linalg.norm(X_[faces_].mean(1), axis=1).min()          # the ball stays behind the lid all the way down, between the corners of a face too
    for part_ in (.25, .5, .75, 1.): mid_ = np.linalg.norm((X_+got*part_)[faces_].mean(1), axis=1).min(); assert mid_ > min(start_, .0122), (fold, part_, mid_)
    if fold: gone_ = tucked(X_, FF, ring); assert gone_.max() == 1 and gone_[np.abs(X_[:, 1]) > .03].max() == 0, gone_.max()
# single hairs at the edge of the hair are see-through, the body of the hair stays solid
al_ = np.ones(len(p_)); al_[x_ > .05] = 0; al_[(x_ > .05) & (np.abs(y_-.05) < .0006)] = 1; out_ = thinned(p_, al_, np.array([[-1., 0, 0]]), x_ > .02); assert (out_[(x_ > .053) & (al_ == 1)] < .39).all() and (out_[x_ < .048] == 1).all()
# --- the mouth: tools/people/mouth.py, in a ball with lips and a jaw ---
from mouth import build, picture, within


def talker(radius, turn):
    """A ball that has a pocket of skin behind a slit for a mouth, and a jaw below it that turns about its ears."""
    V, F = dome(radius, np.pi-1e-4, 91, 180, 1e-4); row = np.arange(len(V))//180; k = int(np.abs(np.cos(np.linspace(1e-4, np.pi-1e-4, 91))*radius+.040).argmin()); V = V.copy(); lips = (V[:, 2] > 0) & (np.abs(V[:, 0]) < .019) & ((row == k) | (row == k+1)); V[lips, 2] -= .006
    w = (row > k)*np.clip((.060-np.abs(V[:, 0]))/.040, 0, 1)*np.clip(V[:, 2]/.03, 0, 1); a = np.radians(turn); R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); at = np.array([0, .01, 0.]); return V, F, ((V-at)@R.T+at-V)*w[:, None], lambda P: (P-at)@R.T+at


for radius, turn_ in ((.092, 11.), (.102, 14.)):          # two heads, two jaws
    X_, F_, jaw_, really = talker(radius, turn_); rise_ = np.zeros_like(X_); rise_[:, 1] = .002*np.exp(-(np.linalg.norm(X_-[0, -.04, .08], axis=1)/.03)**2); gone_, in_ = build(X_, F_, {'jaw': jaw_, 'smile': rise_}, show=2.2)
    assert jaw_[:, 1].min() < -.008 and len(gone_) > 6 and sum(len(q['F']) for q in in_.values()) < 1300
    for name in ('lower', 'gum_lower', 'tongue'): q = in_[name]; assert np.abs(q['V']+q['shape']['jaw']-really(q['V'])).max() < 6e-4, (name, np.abs(q['V']+q['shape']['jaw']-really(q['V'])).max())          # with the chin, stiff
    for name in ('upper', 'gum_upper'): assert np.abs(in_[name]['shape']['jaw']).max() == 0 and np.abs(in_[name]['shape']['smile']).max() == 0
    for name in ('upper', 'lower', 'gum_upper', 'gum_lower', 'tongue'): assert within(in_[name]['V'], X_, F_).min() > .001, name          # lips shut, nothing shows
    up_, low_ = in_['upper']['V'], in_['lower']['V']; assert low_[:, 1].max() > up_[:, 1].min()+.001 and low_[:, 2].max() < up_[:, 2].max()-.002 and .050 < np.ptp(up_[:, 0]) < .064          # they overlap like a bite
    edge_ = X_[F_[gone_]].reshape(-1, 3); near_ = cKDTree(in_['hollow']['V']+in_['hollow']['shape']['jaw']).query((X_+jaw_)[np.unique(F_[gone_])])[0]; assert near_.max() < 1e-9, near_.max()          # the hollow stays sewn to the lips
try:
    import cv2
    colours, _ = picture((76, 1, 14)); tooth = colours[60:180, 60:200].reshape(-1, 3).mean(0); assert 165 < tooth[0] < 215 and 8 < tooth[0]-tooth[2] < 60, tooth
except ImportError: print('SKIP colour of the teeth: OpenCV is not installed')
print('PASS teeth, gums and tongue in two made-up heads')
print('PASS crown, parting, shoulder and lids of made-up heads')
# trousers that hang like a web between the legs are pulled up to where the legs part; the outer seams stay
leg_, LF_ = limb(.06, .8); hip_, HF_ = limb(.115, .3, 24, 40, .79); left_, right_ = leg_+[.072, 0, 0], leg_-[.072, 0, 0]
seat_ = np.vstack([hip_, [[0, .79, 0]]]); cap_ = np.c_[np.arange(40), np.roll(np.arange(40), -1), np.full(40, len(hip_))]; cap_ = cap_ if normals(seat_, np.vstack([HF_, cap_]))[-1, 1] < 0 else cap_[:, ::-1]
BV_ = np.vstack([left_, right_, seat_]); n_ = len(leg_); BF_ = np.vstack([LF_, LF_+n_, np.vstack([HF_, cap_])+2*n_]); part_ = np.array(['leg']*(2*n_)+['trunk']*len(seat_))
u_, v_ = np.meshgrid(np.linspace(-.14, .14, 57), np.linspace(0, 1, 60), indexing='ij'); low_ = np.maximum(.66-2.5*np.abs(u_), .35); sheet_ = np.stack([u_, 1.05-v_*(1.05-low_), np.full_like(u_, .16)], 2).reshape(-1, 3); g_ = np.arange(57*60).reshape(57, 60)
ST_ = np.vstack([np.c_[g_[:-1, :-1].ravel(), g_[:-1, 1:].ravel(), g_[1:, :-1].ravel()], np.c_[g_[1:, :-1].ravel(), g_[:-1, 1:].ravel(), g_[1:, 1:].ravel()]])
got_, up_ = raised(sheet_, ST_, BV_, BF_, part_, .95, .4)
assert abs(crotch(got_, .95, .4)-(.79-.03)) < .008 and abs(up_-.125) < .01, (crotch(got_, .95, .4), up_)
side_ = np.abs(sheet_[:, 0]) > .115; assert np.abs(got_[side_]-sheet_[side_]).max() < 1e-6
assert (np.diff(got_.reshape(57, 60, 3)[..., 1], axis=1) < 0).all()                  # nothing folds over itself
assert raised(got_, ST_, BV_, BF_, part_, .95, .4)[1] == 0                         # and once is enough

# a shirt off somebody crooked: one side 5 cm lower and 2 cm wider. Made even, both sides are alike and the folds are still there
shirt_, HT_ = limb(lambda y: .15+.004*np.sin(y*120), .5, 80, 60); w_ = shirt_[:, 0]/.15; bent_ = shirt_+np.stack([.02*np.clip(w_, 0, 1), -.025*w_, 0*w_], 1); made_ = evened(bent_, HT_)
hem_ = lambda v: v[(v[:, 0] > .1) & (v[:, 1] < v[:, 1].min()+.09), 1].min()-v[(v[:, 0] < -.1) & (v[:, 1] < v[:, 1].min()+.09), 1].min()
assert abs(hem_(bent_)) > .03 and abs(hem_(made_)) < .004, (hem_(bent_), hem_(made_))
assert abs(bent_[:, 0].max()+bent_[:, 0].min()) > .018 and abs(made_[:, 0].max()+made_[:, 0].min()) < .003, (made_[:, 0].max(), made_[:, 0].min())
row_ = np.linalg.norm(made_.reshape(80, 60, 3)[20:60, 15, [0, 2]], axis=1); assert np.ptp(row_-np.convolve(np.pad(row_, 7, mode='edge'), np.ones(15)/15, 'valid')) > .005, np.ptp(row_)

# the tape: round a limb, taut over a hollow, and what it says of the people in a survey
tube_, TF_ = limb(.05, .4); line_ = tape.outline(tube_, TF_, np.array([0, .2, 0]), np.array([0, 1., 0])); assert abs(tape.girth(tube_, line_)-2*np.pi*.05) < .0005, tape.girth(tube_, line_)
dent_ = tube_.copy(); dent_[:, 2] = np.where(dent_[:, 2] > .03, .06-dent_[:, 2], dent_[:, 2]); taut_ = tape.girth(dent_, tape.outline(dent_, TF_, np.array([0, .2, 0]), np.array([0, 1., 0]))); flat_ = 2*np.pi*.05-2*.05*(np.arccos(.6)-np.sin(np.arccos(.6))); assert abs(taut_-flat_) < .002, (taut_, flat_)
import csv, tempfile
with tempfile.TemporaryDirectory() as at_:
    keys_ = sorted(set(tape.AT+tape.LEVELS+tape.HEAD)); rows_ = [{**{k: 1000+i for k in keys_}, 'interpupillarybreadth': 630, 'stature': 1800+i, 'weightkg': 700+i, 'Age': 20+i} for i in range(20)]
    with open(os.path.join(at_, 'ANSUR II MALE Public.csv'), 'w', newline='') as f_: w_ = csv.DictWriter(f_, rows_[0]); w_.writeheader(); w_.writerows(rows_)
    asked_ = tape.Survey(at_, {'sex': 'm', 'age': [20, 29], 'stature': [1.8, 1.9]}); assert asked_.count == 10 and abs(asked_.mean['stature']-1.8045) < 1e-9 and abs(asked_.mean['interpupillarybreadth']-.063) < 1e-9 and abs(asked_.mean['weight']-70.45) < 1e-9, asked_.mean
    try: tape.Survey(at_, {'sex': 'm', 'age': [20, 22]}); raise AssertionError('three people are not a crowd')
    except SystemExit: pass

# A lock is made of hairs that run through: dense at half its length, thinner at its tip, and each as light all along
try: import groom as locks
except ImportError as e: locks = None; print('SKIP hairs, hairline and design targets:', e)
if locks:
    for seed in range(4):
        dense, light = locks.threads(np.random.default_rng(seed), 64, 384, 30, (.62, 1.), 2.3, heads=2, root=.2, uneven=.3)
        middle, tip = (dense[150:230] > .5).mean(), (dense[360:] > .5).mean(); assert middle > .5 and tip < .4*middle, ('a lock thins out to its tip', middle, tip)
        rows = (dense[100:230] > .5).any(1); assert rows.all(), 'a lock is torn across'
        on = (dense[100:229] > .9) & (dense[101:230] > .9); step = np.abs(np.diff(light[100:230], axis=0))[on]; across = light[100:230][dense[100:230] > .9].std()
        assert across > .15 and np.median(step) < .05*across, ('hairs differ from one another and not along their way', across, np.median(step))
    print('PASS hairs of a lock run through from root to tip')
    # a camera that shows the same as a known one: turned by 5 degrees, 1.4 times as large, moved
    rng_ = np.random.default_rng(3); known = dict(r=np.eye(3), t=np.array([300., 200.]), s=2000.); P_ = rng_.uniform(-.08, .08, (9, 3)); old_ = locks.seen(P_, known, np.zeros(3), 2.2); c_, s_ = np.cos(np.radians(5)), np.sin(np.radians(5)); new_ = 1.4*old_@np.array([[c_, -s_], [s_, c_]]).T+[40, -25]
    cam_, left_over = locks.moved(known, old_, new_); assert left_over.max() < 1e-6 and np.abs(locks.seen(P_, cam_, np.zeros(3), 2.2)-new_).max() < 1e-6, ('the camera of a second picture', np.abs(locks.seen(P_, cam_, np.zeros(3), 2.2)-new_).max())
    # fair hair above skin and beside a pale wall, a strand across the skin, and a model that is five pixels wrong everywhere: colour says where hair really ends
    import hairmask
    im_ = np.full((400, 400, 3), (195., 136., 112.), np.float32); im_[:, :110] = (179, 180, 181); im_[:180, 60:] = (168, 134, 88); im_[180:360, 250:253] = (168, 134, 88); im_ += rng_.normal(0, 5, im_.shape); truth_ = np.zeros((400, 400), bool); truth_[:180, 60:] = True
    def wrong(img, by=5): c = np.zeros((*img.shape[:2], 6), np.float32); c[..., hairmask.FACE] = 1; c[:, :110+by, :] = 0; c[:, :110+by, hairmask.GROUND] = 1; c[:180+by, 60+by:, :] = 0; c[:180+by, 60+by:, hairmask.HAIR] = 1; return locks.cv2.GaussianBlur(c, (0, 0), 3)
    real_, hairmask.classes = hairmask.classes, wrong; found_ = hairmask.hair(im_) > .5; rough_ = wrong(im_)[..., hairmask.HAIR] > .5; count_ = np.ones_like(truth_); count_[175:, 243:260] = False; off_, was_ = ((x != truth_)[count_].mean() for x in (found_, rough_)); assert off_ < .3*was_ and off_ < .01, ('hair of any colour', off_, was_)
    thick_ = locks.thickness(im_); assert thick_[230:, 245:258].max() < .3, ('a loose strand is no hairline', thick_[230:, 245:258].max()); hairmask.classes = real_
    # waves: neighbours swing together, strangers do not, and a lock leaves its root where it grows
    k_ = type('K', (), {})(); k_.shape = (120, 240); k_.even = lambda f, m: locks.cv2.GaussianBlur(np.concatenate([f, f, f], 1), (0, 0), 14)[:, 240:480]; k_.at = lambda f, u: f[u[..., 0].astype(int), u[..., 1].astype(int)]
    wave_ = locks.swing(k_, np.random.default_rng(1), {'wave': [.004, .05, 0.]}); s_ = np.linspace(0, .12, 60); side__, up__ = np.tile([1., 0, 0], (60, 1)), np.tile([0, 1., 0], (60, 1)); at__ = lambda y, x: wave_(np.tile([y, x, 0], (60, 1)), s_, side__, up__, 1., 0.)[:, 0]
    a__, b__ = zip(*[(np.corrcoef(at__(y, x)[25:], at__(y+2, x+2)[25:])[0, 1], np.corrcoef(at__(y, x)[25:], at__((y+57) % 110, (x+115) % 230)[25:])[0, 1]) for y in range(10, 100, 15) for x in range(10, 220, 30)])
    assert np.mean(a__) > .9 and abs(np.mean(b__)) < .5 and abs(at__(40, 40)[0]) < 1e-9 and np.abs(at__(40, 40)).max() > .003, ('waves', np.mean(a__), np.mean(b__))
    # a lock over the face is moved to the nearer side where hair is, one beyond the outline back into it, one in its place not at all
    ok_ = np.zeros((3, 100), bool); ok_[0, 20:35] = ok_[0, 70:90] = True; ok_[1, 40] = True; way_ = locks.aside(ok_)
    assert list(way_[0, [5, 25, 40, 60, 95]]) == [15, 0, -6, 10, -6] and way_[1, 99] == -59 and not way_[2].any(), ('beside the face', way_[0, [5, 25, 40, 60, 95]])
    print('PASS a second picture finds its camera, hair of any colour is found, long hair stays beside a face, and neighbouring locks swing together')
    # glasses painted onto a face: found, and filled with what a smaller, darker picture without them shows
    import unworn
    yy_, xx_ = np.mgrid[0:300, 0:300].astype(np.float32); face_ = lambda x, y: np.stack([190+25*np.sin(x/9)*np.cos(y/7), 140+20*np.sin(x/9)*np.cos(y/7), 110+10*np.cos(y/7)], -1).astype(np.float32)
    bare_ = face_(xx_, yy_); ring_ = np.minimum(np.abs(np.hypot(xx_-110, yy_-140)-28), np.abs(np.hypot(xx_-190, yy_-140)-28)) < 3; with_ = np.where(ring_[..., None], np.float32(20), bare_); other_ = .8*face_(xx_*1.25-20, yy_*1.25-10); q_ = rng_.uniform([60, 70], [240, 240], (200, 2)); there_ = (q_+[20, 10])/1.25
    mask_ = unworn.worn(ring_.astype(np.float32), q_); shade_ = locks.cv2.dilate(ring_.astype(np.uint8), np.ones((7, 7))) > 0; assert mask_[shade_].all() and mask_.mean() < 6*ring_.mean(), ('glasses and the shade beside them found', mask_[shade_].mean(), mask_.mean()/ring_.mean())
    pic_, may_, far_ = unworn.lay(other_, there_, q_, (300, 300), (60, 220, 50, 250)); new_, share_ = unworn.filled(with_, mask_, [(pic_, may_)]); wrong_ = np.abs(new_-bare_)[mask_].mean(); none_ = np.abs(unworn.filled(with_, mask_, [])[0]-bare_)[mask_].mean()
    assert far_ < 1e-3 and share_[0] > .99 and wrong_ < 2.5 and wrong_ < .5*none_, ('the skin under the glasses', far_, share_, wrong_, none_)
    print('PASS glasses are taken off a picture')
    # an ear in the skin of a profile: a face whose skin begins at a slanting hairline, and an ear further back below the temple. Hair over it: no box
    for metre_, at_ in ((2000., 230), (2400., 200)):
        y_, x_ = np.mgrid[0:700, 0:600]; eye_ = 300; cheek_ = x_ > 330-.3*(y_-eye_); ear__ = (np.hypot((x_-at_-.019*metre_)/(.019*metre_), (y_-eye_-.022*metre_)/(.028*metre_)) < 1) | (y_ > eye_+.022*metre_) & (x_ > at_+.012*metre_) & (y_ < eye_+.05*metre_)
        box_ = hairmask.ear(cheek_ | ear__, eye_, metre_); assert box_ and abs(box_[0]-at_) < .004*metre_ and abs(box_[1]-(eye_-.006*metre_)) < .004*metre_, ('an ear found', box_, at_); assert hairmask.ear(cheek_, eye_, metre_) is None, 'an ear under hair'
    import combed
    for fair_ in ((190, 150, 100), (120, 80, 55)):          # a slanting black band in fair and in brown hair with dark depths, before a grey wall
        q_ = np.full((300, 400, 3), (180., 180., 182.), np.float32); y_, x_ = np.mgrid[0:300, 0:400]; q_[40:, 60:] = np.array(fair_)*(1+.25*np.sin(x_[40:, 60:]/3.))[..., None]; band_ = (np.abs((x_-200)+(y_-120)) < 60) & (np.abs((x_-200)-(y_-120)*-1-0*x_) < 60) & (np.abs((x_-200)*.7+(y_-120)*.7) < 14) & (np.abs((x_-200)*.7-(y_-120)*.7) < 32); q_[band_] = (24, 23, 25); hairy_ = np.zeros((300, 400), bool); hairy_[40:, 60:] = True
        yb_, xb_ = np.where(band_); got_ = combed.find_tie(q_, hairy_, 2000.); assert got_ and np.abs(np.array(got_)-[xb_.min(), yb_.max(), xb_.max(), yb_.min()]).max() < 7, ('the band of a tail', got_, [xb_.min(), yb_.max(), xb_.max(), yb_.min()]); q_[band_] = fair_; assert combed.find_tie(q_, hairy_, 2000.) is None
    print('PASS an ear and the band of a tail are found in a profile')
    # combed hair on two round heads with necks and shoulders: from the parting to one cut, each half on its side, outside the body, and behind the ears where a picture says so
    import combed
    for size_, long_ in ((.09, .17), (.10, .23)):
        h_ = locks.Head.__new__(locks.Head); h_.E = np.linspace(-1.45, np.pi/2, 160); h_.A = np.linspace(-np.pi, np.pi, 360, endpoint=False); e__, a__ = np.meshgrid(h_.E, h_.A, indexing='ij'); h_.D = np.stack([np.sin(a__)*np.cos(e__), np.sin(e__), np.cos(a__)*np.cos(e__)], -1); h_.mid = np.array([0, 1.6, 0.]); h_.shape = e__.shape
        h_.skull = np.full(h_.shape, size_); down_ = np.clip(-h_.D[..., 1], .05, 1); h_.hair = np.where(h_.D[..., 1] < 0, np.minimum((size_+.02)/np.maximum(np.cos(h_.E)[:, None], .3), (long_+.03)/down_), size_+.02); h_.M = ((h_.D[..., 1] > .3) | (h_.D[..., 2] < 0) & (h_.D[..., 1] > -.4)).astype(np.float32); h_.P = h_.mid+h_.D*h_.skull[..., None]
        neck_, NF_ = limb(size_+.005, .18, start=1.32); how_ = dict(hanging=80, rows=24, turned=.02, cut=.002, layered=0.); eyes_ = 1.6; line_ = np.array([[0, 1.6+size_*.8, size_*.6], [0, 1.6+size_, -.02]]); made_ = combed.parted(h_, np.random.default_rng(1), how_, line_, eyes_-long_, neck_, NF_, eyes_)
        ends_ = np.array([c['p'][-1, 1] for c in made_]); x_ = np.array([c['p'][:, 0] for c in made_]); first_ = np.quantile([abs(c['p'][0, 0]) for c in made_], .35); assert np.abs(ends_-(eyes_-long_)).max() < .012, ('one cut', ends_.min(), ends_.max())
        assert (np.abs(np.sign(x_[:, 6:-1]).sum(1)) == x_[:, 6:-1].shape[1]).all() and first_ < .02, ('from the parting down its own side', first_)
        r_ = np.concatenate([np.hypot(c['p'][:, 0], c['p'][:, 2])[c['p'][:, 1] < 1.5] for c in made_]); assert r_.min() > size_+.005+.002, ('not through a stiff collar', r_.min())
        # longer than the neck: over a barrel twice as broad as deep it falls before the shoulders on the left and behind them on the right, never across the top, and lies on the body
        barrel_, BF__ = limb(1., .5, 40, 60, .95); barrel_ = barrel_*[.17, 1, .10]; how_ = dict(how_, shoulders=1, fore=(0, .6)); made_ = combed.parted(h_, np.random.default_rng(1), how_, line_, 1.2, barrel_, BF__, eyes_, np.ones(len(barrel_), bool)); P__ = np.concatenate([c['p'][c['p'][:, 1] < 1.40] for c in made_]); turn__ = np.abs(np.arctan2(P__[:, 0], P__[:, 2])); out__ = np.hypot(P__[:, 0]/.17, P__[:, 2]/.10)
        assert out__.min() > 1.02 and ((turn__ < 1.0) | (turn__ > 1.9)).mean() > .97 and (turn__[P__[:, 0] < 0] > 1.5).mean() > .97 and (turn__[P__[:, 0] > 0] < 1.2).mean() > .2, ('before or behind the shoulders', out__.min(), ((turn__ < 1.0) | (turn__ > 1.9)).mean())
        low__ = combed.above(lambda p: p+[.05, 0, 0], 1.45, h_.mid)(np.array([[-.09, 1.6, 0], [-.09, 1.4, 0], [-.03, 1.6, 0]])); assert np.allclose(low__[:, 0], [-.04, -.09, -.03]), ('the picture counts above the shoulders and on its own side', low__[:, 0])
        # an ear in the picture from the left: 60 rows of skin before the hair. A lock over it goes behind it, one over the hair stays
        ok_ = np.ones((400, 400), bool); ok_[170:230, 200:] = False; see_ = lambda p: np.stack([200+p[:, 2]*1000, 200-(p[:, 1]-1.58)*1000], 1); behind_ = combed.tucked({1: (see_, combed.behind(ok_, 1), .001)}, h_.mid, eyes_); lock_ = np.stack([np.full(24, .09), np.linspace(1.66, 1.45, 24), np.full(24, .03)], 1); got_ = behind_(lock_); on_ = np.abs(lock_[:, 1]-1.58) < .025
        assert got_[on_, 2].max() < .001 and np.abs(got_[-3:, 2]-.03).max() < .012 and np.abs(np.diff(got_[:, 2])).max() < .02 and np.abs(behind_(lock_-[0, 0, .06])-lock_+[0, 0, .06]).max() < 1e-9, ('behind the ear', got_[on_, 2].max())
        # a tail: every lock of it leaves the band and hangs inside its outline, all others end at the band
        t_ = type('T', (), {})(); t_.at = h_.mid+np.array([0, .8, -.6])*(size_+.015); t_.half, t_.up, t_.out, t_.wide, t_.low, t_.high = .015, np.array([0, .6, .8]), np.array([0, .8, -.6]), 1., t_.at[1]-.35, t_.at[1]+.03; t_.middle = lambda y: (np.full(np.shape(y), t_.at[2]-.05), np.full(np.shape(y), .035)); t_.colour = None
        made_ = combed.tailed(h_, np.random.default_rng(2), dict(hanging=60, combed=60, wisps=6), t_, neck_, NF_, eyes_); hang_ = [c for c in made_ if 'paint' in c]; over_ = [c for c in made_ if c['kind'] == 5 and 'paint' not in c and 'solid' not in c and c.get('slim', 1) == 1]
        assert len(hang_) == 60 and max(np.linalg.norm(c['p'][0]-t_.at) for c in hang_) < .02 and min(c['p'][-1, 1] for c in hang_) > t_.low-.01 and max(np.hypot(c['p'][-8:, 0], c['p'][-8:, 2]-t_.at[2]+.05).max() for c in hang_) < .06, 'the tail hangs from its band'
        assert len(over_) > 40 and max(np.linalg.norm(c['p'][-1]-t_.at) for c in over_) < .035 and min(np.linalg.norm(c['p']-h_.mid, axis=1).min() for c in over_) > size_ and sum('solid' in c for c in made_) == 3 and all(c['trail'][0] == 0 and c['trail'][-1] > .2 for c in hang_), 'over the head to the band'
    print('PASS hair combed from a parting, behind the ears, and into a tail')
# --- a pack of pictures becomes settings: an ear found on a drawn head, sheets filed once, nothing overwritten
import json, tempfile, zipfile
import draft
y_, x_ = np.mgrid[0:600, 0:400]; head = ((x_-230)/150)**2+((y_-260)/200)**2 < 1; cheek = head & (x_ > np.where(y_ < 262, 262, 205+np.maximum(y_-325, 0)*.7)) & (y_ > 160); ear_ = ((x_-190)/32)**2+((y_-290)/45)**2 < 1; c_ = np.zeros((600, 400, 6), np.float32); c_[..., 0] = .1; c_[head, draft.HAIR] = 1; c_[cheek | ear_] = 0; c_[cheek | ear_, draft.FACE] = 1; box = draft.ear_box(c_)
assert np.abs(np.array(box)-[158, 245, 222, 335]).max() < 16, box
c_[(np.abs(x_-260-(y_-300)*.2) < 5) & cheek] = np.eye(6, dtype=np.float32)[draft.HAIR]; assert np.abs(np.array(draft.ear_box(c_))-box).max() < 6, draft.ear_box(c_)          # a loose strand across the cheek changes nothing
with tempfile.TemporaryDirectory() as to:
    png = lambda k: bytes([137, 80, 78, 71, 13, 10, 26, 10])+k.encode(); one = {'id': '01-Ada', 'name': 'Ada', 'targets': {'height_cm': 170, 'ipd_mm': 62}, 'sheets': {k: f'01-Ada-{k}.png' for k in draft.SHEETS}}
    with zipfile.ZipFile(to+'/p.zip', 'w') as z: z.writestr('x/cast.json', json.dumps({'cast': [one]})); [z.writestr('x/'+v, png(k)) for k, v in one['sheets'].items()]
    pack = draft.Pack(to+'/p.zip'); assert [draft.key(p) for p in pack.people] == ['ada'] and len(draft.filed(pack, one, to)) == 8 and draft.filed(pack, one, to) == draft.filed(pack, one, to) and open(to+'/ada/hairline.png', 'rb').read() == png('hair')
    open(to+'/ada/suit.png', 'wb').write(png('mine')); failed = False
    try: draft.filed(pack, one, to)
    except SystemExit: failed = True
    assert failed and open(to+'/ada/suit.png', 'rb').read() == png('mine'), 'a sheet on file was overwritten'
    made = draft.start(one, {'ear': (1.2, 2, 3, 4)}); assert made['picture']['stature'] == 1.7 and made['picture']['ear'] == [1, 2, 3, 4] and 'ear' not in draft.start(one, {'ear': None})['picture'] and draft.kept({'picture': {'hair': .02}}, made)['picture'] == {**made['picture'], 'hair': .02}
marks = np.zeros((478, 2)); marks[473] = [0, 30]; assert abs(draft.head_size(marks, 900, 180)-60) < 1e-9
small, same = draft.start({**one, 'targets': {**one['targets'], 'head_cm': 57}}, {'eyes': 55.8}), draft.start({**one, 'targets': {**one['targets'], 'head_cm': 57}}, {'eyes': 61}); assert small['picture']['instead'] == {'ipd_mm': 55.8, 'head_cm': 51.3} and small['picture']['pupils'] == .0558 and 'instead' not in same['picture'], small          # a head drawn a tenth smaller than the sheet says goes by the pictures
print('PASS a pack becomes settings: ear, measures, sheets filed once and nothing overwritten')
# long hair, lock by lock: a wave with a corner pushed into it, a neck with a shoulder under it, and the picture of a lock. For waved hair 40 cm long and for a short straight one
import tress
bend_ = lambda p: np.arccos(np.clip((lambda d: (d[1:]*d[:-1]).sum(1))((lambda d: d/np.linalg.norm(d, axis=1, keepdims=True))(np.diff(p, axis=0))), -1, 1)); s_ = np.linspace(0, .40, 81); lock_ = np.c_[.011*np.sin(2*np.pi*s_/.108)*np.clip(s_/.1-1, 0, 1), -s_, 0*s_]; straight_ = np.c_[0*s_, -s_*.1, 0*s_]
push_ = np.zeros((81, 3)); push_[40:46, 0] = .012; soft_ = tress.steady(lock_, push_, .02); assert np.abs(bend_(lock_+soft_)-bend_(lock_)).max() < .1 < 1. < np.abs(bend_(lock_+push_)-bend_(lock_)).max() and np.allclose(tress.steady(lock_, push_*0+.01, .02), .01), 'a push along a lock leaves no corner'
kept_ = tress.thinned([lock_, lock_, straight_], 120, [1, .5, 1]); n_ = [len(i)-1 for i in kept_]; assert 100 <= 2*sum(n_) <= 120 and n_[0] > 1.7*n_[1] and n_[2] == 5 and all(i[0] == 0 and i[-1] == 80 and (np.diff(i) > 0).all() for i in kept_), ('rows of a ribbon', n_)
even_ = np.linspace(0, 80, n_[0]+1).round().astype(int); assert bend_(lock_[kept_[0]]).max() < .85*bend_(lock_[even_]).max(), ('rows go where a lock bends', bend_(lock_[kept_[0]]).max(), bend_(lock_[even_]).max())
column_, CF = limb(lambda y: .05+.10*np.clip((.2-y)/.1, 0, 1), .5); neck_ = tress.Skin(column_, CF); deep_ = np.array([[0, .4, .045], [0, .4, .052], [0, .4, .09]]); laid_ = np.linalg.norm(neck_.laid(deep_, .004, .02)[:, [0, 2]], axis=1); assert np.allclose(laid_, [.054, .054, .07], atol=.0008), ('hair on skin', laid_)
fall_ = np.c_[0*s_, .45-s_, 0*s_+.10]; down_, was_ = tress.landed(neck_.laid(fall_, .004), neck_, .3, .01); assert .10 < down_[-1, 1] < .175 and len(down_) == 81 and (np.diff(was_) >= 0).all(), ('a lock ends where it lands', down_[-1])
free_ = fall_+[0, 0, .10]; assert np.allclose(tress.landed(free_, neck_, .3, .01)[0], free_), 'beside the shoulder it hangs on'
ear_ = np.random.default_rng(2).uniform([.075, 1.57, 0], [.095, 1.65, .06], (200, 3)); over_ = np.c_[0*s_+.078, 1.8-s_, 0*s_+.03]; hill_ = tress.spanned(over_, ear_, .004)[:, 0]; assert hill_.max() > .097 and np.ptp(np.sign(np.diff(hill_)[np.abs(np.diff(hill_)) > 1e-6])) == 2 and (np.diff(np.sign(np.diff(hill_)[np.abs(np.diff(hill_)) > 1e-6])) != 0).sum() == 1 and np.allclose(tress.spanned(over_*[-1, 1, 1], ear_, .004), over_*[-1, 1, 1]) and np.allclose(tress.spanned(over_*[.1, 1, 0]-[0, 0, .1], ear_, .004), over_*[.1, 1, 0]-[0, 0, .1]), ('one hill over an ear, and only on its side', hill_.max())
tip_ = tress.ends(s_, np.tile([1., 0, 0], (81, 1)), np.tile([0, 0, 1.], (81, 1)), .01, .06, .5, .004); assert not tip_[s_ < .339].any() and -.02 < tip_[-1, 2] < -.004 and tip_[-1, 0] > .004, ('ends turn in', tip_[-1])
for wide_, count_, thick_ in ((64, 44, 1.8), (48, 26, 2.)):
    dense_, light_ = tress.strands(np.random.default_rng(5), wide_, 256, count_, thick_); mid_ = dense_[60:170, wide_//5:-wide_//5] > .4; assert mid_.mean() > .85 and (dense_[205:215] > .4).mean() > .4 and (dense_[253:] > .4).mean() < .1 and light_[60:170, wide_//5:-wide_//5].std() > .12, ('a full lock with an open end', mid_.mean(), (dense_[205:215] > .4).mean(), (dense_[253:] > .4).mean())
print('PASS long locks bend without corners, lie on skin, end on shoulders and in tufts, and spend their rows where they bend')
def eared(rows=90, around=140):
    """A made-up head with an ear on each side: an egg 20 cm deep, 16 wide, the ear a bump 34 by 52 mm that stands 2 cm off."""
    t, a = [g.ravel() for g in np.meshgrid(np.linspace(.12, np.pi-.12, rows), np.linspace(0, 2*np.pi, around, endpoint=False), indexing='ij')]
    P = np.c_[.08*np.sin(t)*np.sin(a), 1.6+.12*np.cos(t), .10*np.sin(t)*np.cos(a)]; far = np.hypot((P[:, 2]+.02)/.017, (P[:, 1]-1.59)/.026)
    i = np.arange((rows-1)*around); j = i-i % around+(i+1) % around; F = np.r_[np.c_[i, i+around, j], np.c_[j, i+around, j+around]]; near = far < 1.12; rise = np.clip(1.2-far, 0, 1); P[:, 0] += np.sign(P[:, 0])*.02*rise*(np.abs(P[:, 0]) > .03)
    return P, F, far, near & (np.abs(P[:, 0]) > .03)


def ears_travel():
    P, F, far, ear = eared(); near = ear & (P[:, 0] < 0); w = np.clip((1.75-far)/.55, 0, 1)*(np.abs(P[:, 0]) > .03); head = np.ones(len(P), bool); n = lambda X: np.cross(X[F[:, 1]]-X[F[:, 0]], X[F[:, 2]]-X[F[:, 0]]); before = n(P)
    for up, on in ((.004, -.012), (0., -.036), (-.003, .010)):
        Y = slid(P, head, P, far, w, near, up, on, np.ones(2)); after = n(Y); turned = (before*after).sum(1) < 0; assert not turned.any(), 'an ear moved %.0f mm folds %d triangles' % (1000*on, turned.sum())
        size = (np.linalg.norm(after, axis=1)/np.linalg.norm(before, axis=1))[far[F].min(1) > 1.3]; assert .1 < size.min() and size.max() < 3, 'the skin round a moved ear is squeezed to %.2f and stretched to %.2f' % (size.min(), size.max())
        for side in (-1, 1): e = ear & (side*P[:, 0] > 0); by = Y[e].mean(0)-P[e].mean(0); assert abs(by[2]-on) < .004 and abs(by[1]-up) < .003, 'the ear went %.1f mm on and %.1f up, not %.1f and %.1f' % (*(1000*by[2:0:-1]), 1000*on, 1000*up)
        front = P[:, 2] > .07; assert np.abs(Y[front]-P[front]).max() < 1e-9, 'moving an ear moves the face'


ears_travel()
print('PASS an ear moved round a made-up head folds no skin and leaves the face alone')


def strand_is_no_hairline():
    import types; import combed
    E, A = np.linspace(-1.2, 1.5, 300), np.linspace(-np.pi, np.pi, 700, endpoint=False); M = np.zeros((300, 700), np.float32); M[E > .4] = 1; low = E > -.3; strand, burn = np.abs(A-.8) < .06, np.abs(A-1.5) < .20; M[np.ix_(low, strand | burn)] = 1          # on a skull of 9 cm: a strand 11 mm wide, a sideburn 36 mm
    G = combed.without_strands(types.SimpleNamespace(E=E, A=A, M=M, shape=M.shape)); at = lambda e, a: G[np.abs(E-e).argmin(), np.abs(A-a).argmin()]
    assert at(0., .8) < .1, 'a loose strand before the cheek counts as a place where hair grows'
    assert at(0., 1.5) > .9 and at(.8, 0.) > .9 and at(.8, np.pi-.02) > .9, 'the sideburn or the hair on the head is lost with the strands'


try: strand_is_no_hairline(); print('PASS a loose strand is no hairline, a sideburn is')
except ImportError as e: print('SKIP loose strands:', e)


def flat_figure():
    """A made-up trunk, an oval 30 by 20 cm all the way up, is given a waist, a bust and a seat, and nothing else happens to it."""
    from figure import moved
    hs = np.arange(.8, 1.4, .005); y, a = np.meshgrid(np.linspace(.8, 1.395, 120), np.linspace(0, 2*np.pi, 96, endpoint=False), indexing='ij'); P = np.c_[.15*np.sin(a).ravel(), y.ravel(), .10*np.cos(a).ravel()]; hump = lambda at, wide, much: much*np.exp(-((hs-at)/wide)**2)
    wide, front, back = hump(.86, .05, .02)-hump(1.05, .05, .02), hump(1.25, .04, .025), hump(.88, .05, .02); Y = moved(P, np.ones(len(P)), hs, wide, front, back); row = lambda h: np.abs(P[:, 1]-h) < .003
    for h, w, f, b in ((.86, .17, .10, None), (1.05, .13, .10, .10), (1.25, .15, .125, .10), (.88, None, .10, .12)):
        q = Y[row(h)]; got = np.abs(q[:, 0]).max(), q[:, 2].max(), -q[:, 2].min()
        for g, t, n in zip(got, (w, f, b), ('broad', 'deep before', 'deep behind')): assert t is None or abs(g-t) < .0025, 'at %.2f m the trunk is %.1f cm %s from its middle, not %.1f' % (h, 100*g, n, 100*t)
    assert np.abs(Y[:, 1]-P[:, 1]).max() < 1e-12, 'heights change'
    half = moved(P, np.where(P[:, 1] > 1.1, 0., 1.), hs, wide, front, back); assert np.array_equal(half[P[:, 1] > 1.1], P[P[:, 1] > 1.1]), 'points that take no part are moved'
    side = Y[row(1.25)]; inner = np.abs(side[:, 0]) > .12; assert np.abs(Y-P)[row(1.25)][inner, 2].max() < .012, 'the flanks go forward with the bust'


flat_figure(); print('PASS a trunk is given a waist, a bust and a seat, and keeps its height and its flanks')


def one_command():
    """What make.py decides by itself: the kind of hair, the cut of trousers, which steps run, and what is good enough."""
    import dress, make, style
    m = lambda **k: {'falls': .09, 'neck_seen': .14, 'fringe_right': 0., 'fringe_left': 0., 'bends_short': 5., 'bends_long': 20., 'light': 50., 'dark_colour': [20, 15, 10], 'parting': 0., 'spots': 0., **k}          # made-up measures, each a clear case
    for want, q in (('short', m()), ('ringlets', m(bends_short=16.)), ('sleek', m(falls=.17, neck_seen=.10, bends_long=7.)), ('sleek', m(falls=.12, neck_seen=.125, bends_long=5.)), ('loose', m(falls=.18, neck_seen=.10)), ('long', m(falls=.27, neck_seen=.09)), ('curly', m(falls=.17, neck_seen=.10, bends_short=8.5, bends_long=25.)), ('tied', m(falls=.28)), ('tied', m(falls=.28, falls_right=.15, falls_left=.03, on_the_chest=.2)), ('braid', m(falls=.2, falls_left=.2, falls_right=.04, on_the_chest=.35))): assert style.kind(q) == want, (want, 'was taken for', style.kind(q))
    k, a = style.suggest(m(falls=.18, neck_seen=.10, bends_long=15., fringe_right=.7, parting=-.03), 1.70); _, b = style.suggest(m(falls=.18, neck_seen=.10, bends_long=25.), 1.70)
    assert a['picture']['fringe'] == 'left' and a['parting'][0][0] > 0, 'hair that falls over the one brow parts on the other side'; assert b['picture']['fringe'] == 'none', 'a fringe nobody has'
    assert b['groom']['wave'][1] < a['groom']['wave'][1], 'tighter waves are not shorter'; assert a['hair']['low'] < 1.70-.117-.18, 'hair is cut off above its end'
    _, c = style.suggest(m(falls=.2, falls_left=.04, falls_right=.2, on_the_chest=.35, ends_at=1.1, x_right=-.08, wide_right=.04, x_left=.07, wide_left=.03), 1.55); assert c['groom']['braid'] == {'side': -1, 'x': .08, 'wide': .04, 'end': 1.1}, 'a plait hangs over the other shoulder'
    kept = style.merged({'groom': {'warm': [1, 2, 3]}}, a); assert kept['groom']['warm'] == [1, 2, 3] and kept['groom']['wave'] == a['groom']['wave'], 'what somebody set by hand is lost'
    assert [dress.trousers(*q)[0] for q in ((1.25, 2.1), (1.05, 1.10), (1.25, 1.35))] == ['flared', 'skinny', 'straight']; assert dress.built_like({'hip_cm': 98, 'waist_cm': 70}) != dress.built_like({'hip_cm': 97, 'waist_cm': 82})
    assert make.span(['a.zip', 'from', 'fit', 'to', 'grow']) == ('a.zip', ('fit', 'shell', 'strands', 'hairline', 'grow')) and make.span([]) == (None, make.STEPS); assert set(make.lacking({})) == {'sew', 'pack', 'draw', 'tone', 'report'} and not make.lacking(dict.fromkeys(('GODOT', 'STAGE', 'PATTERNS', 'GARMENTCODE'), 'x'))
    t = '{"bodies": {"a": "a", "b": "b"},\n "x": 1}'; t = dress.last(t, t.index('"bodies": {'), 'c', 'c'); assert list(json.loads(t)['bodies']) == ['a', 'b', 'c'], 'somebody new is not the last: shared clothes are cut on the first'
    lines = make.judged({'height': .4, 'waist': -3., 'seat': float('nan'), 'unknown': 9.}); assert lines[0].startswith('LOOK  waist') and lines[1].startswith('fine  height') and len(lines) == 2, lines


def rules_of_hair():
    """What holds for any head: no lock across the throat, no root beside an eye, and a plait that lies on the chest and goes through nobody."""
    import types; import combed
    t = np.linspace(0, 1, 30); fall = lambda x0, x1, z=.08: np.c_[x0+(x1-x0)*t, 1.6-.3*t, np.full(30, z)]
    assert combed.over_the_throat(fall(.08, -.08), 1.6, 0.) and combed.over_the_throat(fall(.06, .0), 1.6, 0.) and not combed.over_the_throat(fall(.08, .07), 1.6, 0.) and not combed.over_the_throat(fall(.08, -.08, -.08), 1.6, 0.), 'a lock over the throat stays, or one beside it goes'
    m = combed.beside_eyes(np.array([[.060, 1.6, .06], [.075, 1.63, .0], [0, 1.72, .07]]), [np.array([.032, 1.6, .07]), np.array([-.032, 1.6, .07])]); assert m[0] == 0 and m[1] == 1 and m[2] == 1, 'hair grows beside an eye'
    m = combed.at_the_nape(np.array([[.05, 1.50, .02], [0, 1.50, -.08], [.07, 1.60, .02]]), 1.6, np.array([0, 1.6, 0.])); assert m[0] == 0 and m[1] == 1 and m[2] == 1, 'hair grows on the side of a neck'
    # a made-up body: trunk 40 by 24 cm, neck and head
    def tube(y0, y1, a, b, n=60, k=80): y, w = np.meshgrid(np.linspace(y0, y1, n), np.linspace(0, 2*np.pi, k, endpoint=False), indexing='ij'); i = np.arange((n-1)*k); j = i-i % k+(i+1) % k; return np.c_[a*np.sin(w).ravel(), y.ravel(), b*np.cos(w).ravel()], np.r_[np.c_[i, j, i+k], np.c_[j, j+k, i+k]]
    parts = [tube(.8, 1.38, .19, .12), tube(1.36, 1.50, .055, .06), tube(1.48, 1.72, .075, .095)]; V, F, at = [], [], 0
    for v, f in parts: V.append(v); F.append(f+at); at += len(v)
    cap = np.arange(80); V.append([[0, 1.38, 0]]); F.append(np.c_[cap+59*80, np.roll(cap, -1)+59*80, np.full(80, at)]); V, F = np.vstack(V), np.vstack(F); eyes = 1.60
    for side in (1, -1):
        b = combed.Braid({'side': side, 'x': .09, 'wide': .04, 'end': 1.15}, types.SimpleNamespace(mid=np.array([0, 1.58, 0.])), V, F, eyes); p = b.path; front = p[p[:, 1] < 1.30]
        assert abs(p[-1, 1]-1.15) < .02 and (np.sign(p[60:, 0]) == side).all() and (front[:, 2] > 0).all(), 'the plait does not come down in front on its side'
        locks = b.locks(np.random.default_rng(1), types.SimpleNamespace(mid=np.array([0, 1.58, 0.])), 26); q = np.vstack([l['p'] for l in locks if l['p'][:, 1].max() < 1.34 and 'solid' not in l] or [locks[0]['p']]); inside = (q[:, 0]/.19)**2+(q[:, 2]/.12)**2 < .80; assert inside.mean() < .02, 'the plait goes through the chest'
        one, two = (np.stack([l['p'][:104] for l in locks[a:a+30]]).mean(0)[:, 0] for a in (0, 30)); off = (one-two)[70:100]; assert off.max() > .006 and off.min() < -.006, 'the bundles do not go round one another'


def patches():
    """Skin laid over a strand: no hole where the other picture was drawn below black, and no lash is taken for a strand."""
    import unworn
    img = np.full((120, 120, 3), 150., np.float32); mask = np.zeros((120, 120), bool); mask[40:80, 40:80] = 1; other = np.full((120, 120, 3), 120., np.float32); other[55:60, 55:60] = -9.; out, _ = unworn.filled(img, mask, [(other, np.ones((120, 120), bool))])
    assert np.isfinite(out).all() and abs(out[45:52, 45:52].mean()-150) < 8 and out[mask].min() >= 0, 'a patch has holes or another light'
    pts = np.zeros((468, 2)); a = np.linspace(0, 2*np.pi, len(unworn.OVAL), endpoint=False); pts[unworn.OVAL] = np.c_[200+100*np.sin(a), 200-140*np.cos(a)]; pts[4] = [200, 230]
    for e, x in zip(unworn.EYES, (160, 240)): b = np.linspace(0, 2*np.pi, len(e), endpoint=False); pts[e] = np.c_[x+22*np.cos(b), 180+9*np.sin(b)]
    hair = np.zeros((400, 400), np.float32); hair[90:170, 150:160] = 1; hair[172:176, 140:182] = 1; m = unworn.strands(hair, pts); assert m[120, 155] and not m[180, 160] and not m[174, 178], 'a strand is missed or an eye is painted over'


def own_bearing():
    """What bearing.py says of a made-up body: directions of length one, the same on both sides, the trunk upright from the front."""
    import bearing
    at = {'Spine': [0, 1., 0], 'Chest': [.01, 1.1, -.02], 'UpperChest': [0, 1.25, -.01], 'Neck': [0, 1.4, .02], 'Head': [0, 1.5, .04], 'LeftShoulder': [.02, 1.35, .01], 'RightShoulder': [-.02, 1.35, .01], 'LeftUpperArm': [.16, 1.36, -.01], 'RightUpperArm': [-.15, 1.33, -.01]}
    q = bearing.ways(at); assert all(abs(np.linalg.norm(v)-1) < 1e-3 for v in q.values()) and q['Chest'][0] == 0 and np.allclose(np.array(q['LeftShoulder'])*[-1, 1, 1], q['RightShoulder'], atol=1e-4), q
    b = bearing.likely({'Neck': [0, np.cos(-.4), np.sin(-.4)], 'Chest': [0, 1, 0]}); assert abs(np.degrees(np.arctan2(b['Neck'][2], b['Neck'][1]))-(3-np.degrees(.2))) < .1 and b['Chest'] == [0, 1, 0], 'a neck counts whole'
    X = np.random.default_rng(2).normal(size=(600, 3))*.05; a = .3; R = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); assert np.linalg.norm(bearing.carried(X, X@R.T+[.1, .2, .3], np.array([.01, .02, 0]))-(R@[.01, .02, 0]+[.1, .2, .3])) < 1e-6, 'a joint does not go with the skin round it'


one_command(); rules_of_hair(); patches(); own_bearing(); print('PASS the kind of hair, the cut of trousers, the steps and the verdicts of a person made in one go')
print('PEOPLE TOOLS OK')
