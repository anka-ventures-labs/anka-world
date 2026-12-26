"""A tape measure for bodies, and what a survey says it should read.

`Survey` holds people of a certain sex, age, height and weight out of the US
Army's survey of 2012 (ANSUR II), see fetch_measures.py. `Tape` takes the same
measures off a body of the shared model so that torch can follow them: a tape
round a limb is the convex outline of a cut through the mesh, kept as points on
edges until `lay` is called again.

What an arm's flexed girth or a breadth over soft tissue would need is left out:
only what the body can be measured for in the way the survey did it.
"""
import csv, os
import numpy as np
from scipy.spatial import ConvexHull

# in metres unless it says otherwise
AT = ('stature', 'waistcircumference', 'chestcircumference', 'buttockcircumference', 'thighcircumference', 'calfcircumference', 'anklecircumference', 'neckcircumference', 'wristcircumference',
      'bideltoidbreadth', 'crotchheight', 'lateralfemoralepicondyleheight', 'span', 'footlength', 'handlength')
LEVELS = ('chestheight', 'waistheightomphalion', 'buttockheight', 'crotchheight')
HEAD = ('headbreadth', 'headlength', 'bizygomaticbreadth', 'mentonsellionlength', 'interpupillarybreadth')


class Survey:
    """The mean and the spread of everybody in the survey who answers to `ask`: {"sex": "m", "age": [18, 29], "stature": [1.82, 1.89], "weight": [68, 77]}."""
    def __init__(s, folder, ask):
        name = {'m': 'ANSUR II MALE Public.csv', 'f': 'ANSUR II FEMALE Public.csv'}[ask['sex']]
        rows = list(csv.DictReader(open(os.path.join(folder, name), encoding='latin-1'))); rows = [{k.lower(): v for k, v in r.items()} for r in rows]
        num = lambda r, k: float(r[k])/(10000 if k == 'interpupillarybreadth' else 1000); kg = lambda r: float(r['weightkg'])/10; inside = lambda x, q: q is None or q[0] <= x <= q[1]
        s.rows = [r for r in rows if inside(float(r['age']), ask.get('age')) and inside(num(r, 'stature'), ask.get('stature')) and inside(kg(r), ask.get('weight'))]
        if len(s.rows) < 8: raise SystemExit('only %d people in the survey are like this: %s' % (len(s.rows), ask))
        q = {k: np.array([num(r, k) for r in s.rows]) for k in AT+LEVELS+HEAD}; q['weight'] = np.array([kg(r) for r in s.rows])
        s.mean, s.spread, s.count = {k: float(v.mean()) for k, v in q.items()}, {k: float(v.std()) for k, v in q.items()}, len(s.rows)


def cut(X, F, at, way):
    """Where a plane crosses the edges of these faces: edges and how far along each."""
    e = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); d = (X-at)@way; a, b = d[e[:, 0]], d[e[:, 1]]; k = (a > 0) != (b > 0)
    return e[k], (a/(a-b+1e-30))[k]


def outline(X, F, at, way):
    """The same, only what a taut tape touches, in order."""
    e, t = cut(X, F, at, way)
    if len(e) < 8: return None
    p = X[e[:, 0]]*(1-t[:, None])+X[e[:, 1]]*t[:, None]; u = np.cross(way, [.3, .1, .9]); u /= np.linalg.norm(u); h = ConvexHull(np.c_[p@u, p@np.cross(way, u)]).vertices
    return e[h], t[h]


def girth(X, line):
    """How long the tape is on these points, given in numpy or in torch"""
    e, t = line; t = t[:, None]; t = X.new_tensor(t) if hasattr(X, 'new_tensor') else t; p = X[e[:, 0]]*(1-t)+X[e[:, 1]]*t; return (((p-p[np.r_[1:len(p), 0]])**2).sum(1)**.5).sum()


class Tape:
    def __init__(s, F, part, levels, names):
        s.at = names.index          # of the bones, in the order the joints come in
        s.F, s.part, s.levels = F, part, levels; s.has = lambda *p: np.isin(part, p)[F].all(1)
    def lay(s, X, J):
        """X, J: numpy, metres, standing on y = 0. Finds where each tape goes."""
        F, L = s.F, s.levels; up = np.array([0, 1., 0]); at = lambda n: J[s.at(n)]; trunk = F[s.has('trunk')]; low = F[s.has('trunk', 'leg')]; left = F[s.has('leg', 'trunk') & (X[F][..., 0] > .002).all(1)]; shin = F[s.has('leg', 'foot') & (X[F][..., 0] > 0).all(1)]
        flat = lambda f, y: outline(X, f, np.array([0, y, 0]), up); size = lambda l: float(girth(X, l)); best = lambda f, ys, pick: pick([l for l in (flat(f, y) for y in ys) if l], key=size)
        knee, foot = at('LeftLowerLeg')[1], at('LeftFoot')[1]; m = np.where(np.isin(s.part, ['trunk', 'leg']) & (np.abs(X[:, 0]) < .006) & (X[:, 1] < at('Hips')[1]) & (X[:, 1] > knee))[0]; s.fork = int(m[X[m, 1].argmin()]); fork = X[s.fork, 1]
        s.lines = {'waistcircumference': flat(trunk, L['waistheightomphalion']), 'chestcircumference': flat(trunk, L['chestheight']), 'buttockcircumference': flat(low, L['buttockheight']), 'thighcircumference': flat(left, fork-.025),
                   'calfcircumference': best(shin, np.linspace(foot+.12, knee-.05, 18), max), 'anklecircumference': best(shin, np.linspace(foot+.02, foot+.14, 12), min)}
        n, h = at('Neck'), at('Head'); w = (h-n)/np.linalg.norm(h-n); s.lines['neckcircumference'] = min((l for l in (outline(X, F[s.has('neck', 'trunk', 'head') & (np.abs(X[F][..., 0]) < .095).all(1)], n+(h-n)*k, w) for k in np.linspace(.35, .75, 7)) if l), key=size)
        a, b = at('LeftLowerArm'), at('LeftHand'); w = (b-a)/np.linalg.norm(b-a); s.lines['wristcircumference'] = min((l for l in (outline(X, F[s.has('arm', 'hand') & (X[F][..., 0] > .1).all(1)], a+(b-a)*k, w) for k in np.linspace(.86, .97, 6)) if l), key=size)
        s.sole = np.where((s.part == 'foot') & (X[:, 0] > 0))[0]
    def read(s, X, J, tips, hung):
        """All measures as torch numbers. tips: ends of the fingers and toes, by name. hung: the same body with its arms at its sides."""
        at = lambda n: J[s.at(n)]; out = {k: girth(X, l) for k, l in s.lines.items()}; far = lambda *n: sum((at(a)-at(b)).norm() for a, b in zip(n, n[1:]))
        finger = tips['LeftMiddle']; hand = far('LeftHand', 'LeftMiddleProximal', 'LeftMiddleIntermediate', 'LeftMiddleDistal')+(at('LeftMiddleDistal')-finger).norm()
        z = X[s.sole, 2]; y = J[s.at('LeftUpperArm'), 1]; k = (hung[:, 1] < y+.02) & (hung[:, 1] > y-.14)
        out.update(crotchheight=X[s.fork, 1], lateralfemoralepicondyleheight=at('LeftLowerLeg')[1], footlength=z.max()-z.min(), handlength=hand, bideltoidbreadth=hung[k, 0].max()-hung[k, 0].min(),
                   span=(at('LeftUpperArm')-at('RightUpperArm')).norm()+2*(far('LeftUpperArm', 'LeftLowerArm', 'LeftHand')+hand))
        return out
