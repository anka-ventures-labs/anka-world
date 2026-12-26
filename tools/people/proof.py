"""What has to hold of everybody who is finished: python proof.py NAME [NAME ...]

Each rule is a fault that was made once, found by eye, and must not come back. It is measured on the finished person: in the engine after every correction, on the bare
body, on the drawing beside the picture. make.py runs this last and stops when one is broken. A fault that is known and not mended yet can be let through by hand, with its
value, in debts.json: then it may not get worse. LEDGER says for each fault what guards it, a rule here or a test in tests/people_tools.py; that test breaks every rule once.

Reads NAME/report.json, features.json, stance.json, fitted.json and the body. Writes NAME/proof.json.
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# rule: (how far off at most, unit, what it was)
RULES = {
    'head before the shoulders': (1.5, 'cm', 'a neck craned forward'), 'eyes over the shoulders': (1.8, 'cm', 'a neck too short, or shoulders drawn up'), 'neck leans': (6., 'degrees', 'a neck craned forward'),
    'line of the back': (1., 'cm', 'a round back, seen on the skin and not on the joints'), 'tilted in their portrait': (7., 'degrees', 'a face solved as looking down, with a short chin'), 'head tilts': (2.5, 'degrees', 'the tilt of whoever was recorded'), 'shoulders before the hips': (1.8, 'cm', 'a slouch, or a back that falls behind'), 'back leans': (5., 'degrees', 'a round back'), 'shoulders level': (.6, 'cm', 'one shoulder higher'),
    'face in the picture of the body': (8., 'mm', 'a body fitted without its head'), 'marks off the own profile': (4., 'mm', 'one point of a chin laid on another, or a chin that is no chin'), 'arms off the outline': (3., 'mm', "a man's shoulder muscle on a woman"), 'trunk off the outline': (2.5, 'mm', 'a figure that is flattened'), 'steps in the outline of the legs': (1.2, 'cm', 'a hand taken for hip: a pinch across the thighs'),
    'ridges down the front, too many': (.5, '', 'a chest that is a crease'), 'shoulders': (1.2, 'cm', 'too broad'), 'arms': (1.2, 'cm', 'too thin or thick'), 'waist': (1.2, 'cm', ''), 'seat': (1.5, 'cm', ''), 'deep at the chest': (1.5, 'cm', 'flat'), 'deep at the waist': (1.5, 'cm', ''), 'hips to waist': (.05, '', 'flattened'), 'height': (1., 'cm', ''), 'neck': (1.2, 'cm', 'too thick or thin'),
    'chin, hangs below the jaw': (4., 'mm', 'a long face'), 'eyes apart': (1., 'mm', ''), 'hair, light': (9., 'of 255', 'hair of another colour'), 'hair, brown': (.25, 'of its middle', 'dark hair that is grey and not brown'), 'skin': (9., 'of 255', 'pale skin'),
    'eyes, open': (.8, 'mm', 'a stare'), 'jaw, broad': (4., 'mm', 'a narrow jaw'), 'face, long': (3., 'mm', ''), 'nose, broad': (2., 'mm', ''), 'nose, long': (2., 'mm', ''), 'mouth, broad': (2.5, 'mm', ''), 'brows, over the eyes': (2., 'mm', ''), 'upper lip': (1.5, 'mm', ''), 'lower lip': (1.2, 'mm', ''),
    'shade left on the neck': (9., '% of its tone', 'the shadow of a jaw painted into the skin'), 'undersuit to be seen': (1.5, 'points', 'what is worn below shows behind a collar'), 'cloth longer than cut': (45., '%', 'trousers torn open at the back'), 'locks bend at their joints': (28., 'degrees', 'waves drawn with too few points: stacked ribbons'), 'hair stands before the brow': (3.2, 'cm', 'a fringe like the peak of a cap'), 'strands painted on the skin': (.6, '% of the forehead', 'a fringe left on the forehead')}
ONLY_OVER = {'undersuit to be seen', 'cloth longer than cut', 'locks bend at their joints', 'marks off the own profile', 'line of the back', 'hair stands before the brow', 'shade left on the neck', 'strands painted on the skin', 'steps in the outline of the legs', 'face in the picture of the body', 'arms off the outline', 'trunk off the outline', 'ridges down the front, too many', 'chin, hangs below the jaw'}
MARGIN = .15          # of a rule: how much worse a known fault may get before it counts as a new one
# fault: rules of this file, or functions of tests/people_tools.py, that would find it again
LEDGER = {
    'neck craned forward, shoulders drawn up': ['head before the shoulders', 'eyes over the shoulders', 'neck leans', 'finished_people', 'own_bearing'], 'head left out of the fit of a body': ['face in the picture of the body', 'a_profile'], 'fitted with one face and finished with another': ['face in the picture of the body', 'a_nodding_head', 'one_point_of_a_chin', 'marks off the own profile'], 'a clip brings its owner\'s back along': ['shoulders before the hips', 'back leans', 'line of the back', 'own_bearing'],
    'a bone between two was passed over: a stoop and one shoulder up': ['shoulders level', 'back leans', 'anka_actor.gd'],
    'a clip brings its owner\'s tilt of the head along': ['head tilts', 'own_bearing', 'anka_actor.gd'],
    'a chest that is a crease': ['ridges down the front, too many', 'one_ridge'], 'figures flattened': ['trunk off the outline', 'hips to waist'], 'shoulder muscle of a man': ['arms off the outline', 'shoulders', 'arms_and_hands'], 'an elbow taken for the back': ['trunk off the outline', 'arms_and_hands'], 'a hand taken for hip': ['steps in the outline of the legs', 'arms_and_hands'],
    'chin hangs': ['chin, hangs below the jaw', 'one_ridge'], 'another camera than that of the picture': ['light_and_dark_hair', 'face, long'], 'a short chin from a face that was solved tilted': ['tilted in their portrait', 'face, long'], 'narrow jaw': ['jaw, broad', 'a_jaw'], 'eyes that stare': ['eyes, open', 'features_of_a_face'], 'mouth runs on into the cheek': ['corners_of_a_mouth'], 'strands left on the skin': ['strands painted on the skin', 'a_forehead'], 'pale skin': ['skin'], 'shadow of the jaw and loose hair as stains on the neck': ['shade left on the neck', 'one_light_on_a_neck'],
    'hair like a cap': ['hair stands before the brow', 'finished_people'], 'locks over bare skin': ['rules_of_hair'], 'trousers torn open': ['cloth longer than cut', 'torn_cloth'], 'the undersuit shows behind a collar': ['undersuit to be seen', 'a_nape'], 'hair that got worse with every try': ['hair, light'], 'waves like stacked ribbons': ['locks bend at their joints', 'finished_people'], 'hair like paint': ['light_and_dark_hair'], 'orange stripes in a plait': ['light_and_dark_hair'], 'hair of an old colour': ['hair, light'], 'dark hair without its brown': ['hair, brown', 'light_and_dark_hair'], 'holes in a patch of skin': ['patches'], 'scans creep back in': ['only_our_own'], 'trousers do not go over a calf': ['a_forehead'], 'looks at their feet on a stair': ['a_gaze']}


def held(at):
    """How somebody holds themselves, out of the places of their joints, metres, y up and facing +z."""
    a = {k: np.array(v, float) for k, v in at.items()}; sh, hip = (a['LeftUpperArm']+a['RightUpperArm'])/2, (a['LeftUpperLeg']+a['RightUpperLeg'])/2; lean = lambda p, q: float(np.degrees(np.arctan2(q[2]-p[2], q[1]-p[1])))
    return {'head before the shoulders': 100*float(a['Head'][2]-sh[2]), 'eyes over the shoulders': 100*float((a['LeftEye'][1]+a['RightEye'][1])/2-sh[1]), 'neck leans': lean(a['Neck'], a['Head']), 'shoulders before the hips': 100*float(sh[2]-hip[2]), 'back leans': lean(a['Spine'], a['UpperChest'])}


def carried_along(X, B, names, moved):
    """The skin where the engine has it. `moved`: for each bone twelve numbers, three rows of four."""
    A = np.stack([np.array(moved[n], float).reshape(3, 4) for n in names]); return np.einsum('vb,bij,vj->vi', B/B.sum(1, keepdims=True), A, np.c_[X, np.ones(len(X))])


def back_line(P, Q, trunk, low, high):
    """How far apart two lines of a back are between two heights, centimetres in the mean, when they lie on each other as well as they can: where somebody stands is not how they stand."""
    hs = np.arange(low, high, .01); line = lambda V: np.array([V[k, 2].min() if (k := trunk & (np.abs(V[:, 1]-h) < .008)).any() else np.nan for h in hs]); d = line(Q)-line(P); d = d[np.isfinite(d)]; return 100*float(np.abs(d-np.median(d)).mean()) if len(d) > 5 else float('nan')


def bends(V, rows, share=.9):
    """How far locks turn from one of their points to the next, degrees: nine tenths of all turns are smaller. `V`: both edges of each lock, one after the other; `rows`: its points."""
    out, o = [], 0
    for n in map(int, rows):
        d = np.diff((V[o:o+n]+V[o+n:o+2*n])/2, axis=0); o += 2*n; l = np.linalg.norm(d, axis=1); d = d[l > 2e-4]/l[l > 2e-4, None]
        if len(d) > 1: out.append(np.degrees(np.arccos(np.clip((d[1:]*d[:-1]).sum(1), -1, 1))))
    return float(np.quantile(np.concatenate(out), share)) if out else float('nan')


def uncovered(X, suit, worn, near=.012):
    """How many points of the body that are painted as undersuit have no cloth within `near` metres."""
    from scipy.spatial import cKDTree
    return float((cKDTree(worn).query(X[suit])[0] > near).sum()) if suit.any() else 0.


def off_profile(V, eyes, chin, nose_mark, chin_mark):
    """How far behind the points of a face that stand out furthest its marks for them lie, millimetres. `V`: the head near its middle; `eyes`, `chin`: heights."""
    out = []
    for m, lo, hi in ((nose_mark, .18, .62), (chin_mark, .86, 1.)): k = (V[:, 1] < eyes-(eyes-chin)*lo) & (V[:, 1] > eyes-(eyes-chin)*hi); out.append(1000*float(V[k, 2].max()-m[2]) if k.any() else float('nan'))
    return max(out)


def leg_steps(X, part, knee, waist):
    """The largest bend in the breadth of legs and hips from one centimetre of height to the next, centimetres: a body has none."""
    P = X[np.isin(part, ['trunk', 'leg'])]; hs = np.arange(knee, waist, .01); r = np.array([np.abs(P[np.abs(P[:, 1]-h) < .012, 0]).max(initial=0) for h in hs]); r = np.convolve(r, [.25, .5, .25], 'valid'); return 100*float(np.abs(r[4:]-2*r[2:-2]+r[:-4]).max()) if len(r) > 6 else 0.


def before_brow(V, brow, forehead, wide=.05):
    """How far hair stands out before the forehead at the height of the brows, centimetres."""
    k = (np.abs(V[:, 1]-brow) < .02) & (np.abs(V[:, 0]) < wide); return 100*float(max(np.quantile(V[k, 2], .98)-forehead, 0)) if k.sum() > 20 else 0.


def judged(off, known={}):
    """[(rule, off, verdict)], the worst first: holds, known, or BROKEN."""
    out = []
    for k, v in off.items():
        if k not in RULES or v is None or not np.isfinite(v): continue
        most = RULES[k][0]; far = max(v, 0.) if k in ONLY_OVER else abs(v); verdict = 'holds' if far <= most else 'known' if k in known and far <= abs(known[k])+MARGIN*most else 'BROKEN'; out.append((k, float(v), verdict))
    return sorted(out, key=lambda q: -((max(q[1], 0.) if q[0] in ONLY_OVER else abs(q[1]))/RULES[q[0]][0]))


def missing(off, dark=('neck',)):
    """Rules of which nothing was measured. A neck under hair is no fault; anything else unmeasured is."""
    return [k for k in RULES if k not in dark and (off.get(k) is None or not np.isfinite(off[k]))]


def measured(NAME):
    from outfit import Scene, ROOT, NAMES
    from bearing import carried
    R = ROOT+NAME+'/'; J = lambda f: json.load(open(R+f)); off = dict(J('report.json')['off']); f = J('features.json'); off.update({k: f[k][1]-f[k][0] for k in f if k in RULES}); fit = J('fitted.json'); off.update({k: fit[k] for k in fit if k in RULES}); at, moved = (J('stance.json')[k] for k in ('at', 'skin'))
    s = Scene(NAME, 'suit'); r = np.load(R+'rest.npz', allow_pickle=True); X, part, Jr = r['X'].astype(float), r['part'], r['J']; own, eng = held({k: carried(s.X, s.P, Jr[NAMES.index(k)]) for k in at}), held(at); off.update({k: eng[k]-own[k] for k in own}); v = np.array(moved['Head']).reshape(3, 4)[:, 2]; o = J('bearing.json')['Head']; off['head tilts'] = float(np.degrees(np.arctan2(v[1], v[2])-np.arctan2(o[1], o[2]))); off['tilted in their portrait'] = float(np.degrees(np.arctan2(o[1], o[2]))); off['line of the back'] = back_line(s.P, carried_along(X, r['B'].astype(float), NAMES, moved), part == 'trunk', at['Spine'][1], at['Neck'][1]); off['shoulders level'] = 100*(at['LeftUpperArm'][1]-at['RightUpperArm'][1])
    f = s.face_off(); off['face in the picture of the body'] = 10*max(float(np.linalg.norm(q, axis=1).mean()) for q in f) if f else float('nan')          # the finished face, not the one it was fitted with: they are two
    j = lambda n: Jr[NAMES.index(n)]; off['steps in the outline of the legs'] = leg_steps(X, part, j('LeftLowerLeg')[1]+.05, j('Spine')[1]); Z = np.load(R+'face_fit.npz'); low = Z['X'][:, 1].min()-X[:, 1].min(); brow = float(Z['top'][1]-(Z['marks'][0][[105, 334], 1].mean()-Z['t0'][1])/Z['s0'])-low; hd = X[(part == 'head') & (np.abs(X[:, 0]) < .03) & (np.abs(X[:, 1]-brow-.02) < .01)]
    from picture import marks_on; t_, w_ = marks_on(np.load(R+'person.npz', allow_pickle=True)['F'].astype(int), [33, 152, 4, 199]); q_ = (X[t_]*w_[..., None]).sum(1); off['marks off the own profile'] = off_profile(X[(part == 'head') & (np.abs(X[:, 0]) < .02)], q_[0, 1], q_[1, 1], q_[2], q_[3])
    look = J('look.json'); q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; Fa = np.load(R+'person.npz', allow_pickle=True)['F'].astype(int); at_uv = np.zeros((len(X), 2)); at_uv[Fa.ravel()] = uv[uf.ravel()]; from PIL import Image
    img = np.asarray(Image.open(R+'out/body_albedo.png').convert('RGB')).astype(int); hw = np.array(img.shape[:2]); px = img[((1-at_uv[:, 1])*(hw[0]-1)).round().astype(int).clip(0, hw[0]-1), (at_uv[:, 0]*(hw[1]-1)).round().astype(int).clip(0, hw[1]-1)]; suit = (px[:, 2] > px[:, 0]+8) & np.isin(part, ['trunk', 'neck']) & (X[:, 1] > j('Chest')[1])
    worn = [np.load(R+f, allow_pickle=True) for k in ('under', 'top') if k in look for f in (f'worn_{t}_{look[k]}.npz' for t in ('sewn', 'hung')) if os.path.exists(R+f)]; off['undersuit to be seen'] = uncovered(X, suit, np.vstack([w['V' if 'V' in w.files else 'X'] for w in worn])) if worn else float('nan'); fit_ = J('fitted.json'); hung = [g for g in look.values() if isinstance(g, str) and os.path.exists(R+f'worn_hung_{g}.npz')]; off['cloth longer than cut'] = max([fit_.get(f'stretch of {g}'.replace('_', ' '), float('nan')) for g in hung], default=0.)
    H = np.load(R+'hair_rest.npz', allow_pickle=True); from scan import settings; off['locks bend at their joints'] = 0. if settings(NAME).get('groom', {}).get('ringlets') else bends(H['hair/V'].astype(float), H['rows'])          # a ringlet turns that far within millimetres
    off['hair stands before the brow'] = before_brow(H['hair/V'].astype(float), brow, float(hd[:, 2].max())); return off


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if a != 'accept']; f = os.path.join(HERE, 'debts.json'); debts = json.load(open(f)) if os.path.exists(f) else {}; broken = 0
    from scan import ROOT
    for NAME in names:
        off = measured(NAME); rows = judged(off, debts.get(NAME, {})); gone = missing(off); json.dump({'off': {k: round(v, 3) for k, v, _ in rows}, 'broken': [k for k, _, q in rows if q == 'BROKEN'], 'known': [k for k, _, q in rows if q == 'known'], 'unmeasured': gone}, open(ROOT+NAME+'/proof.json', 'w'), indent=1)
        for k, v, q in rows:
            if q != 'holds': print('%-6s %s %s: %+.2f %s, at most %g (%s)' % (q, NAME, k, v, RULES[k][1], RULES[k][0], RULES[k][2]))
        for k in gone: print('BROKEN %s %s: not measured' % (NAME, k))
        bad = [k for k, _, q in rows if q == 'BROKEN']+gone; print('%s: %d rules hold, %d known, %d broken' % (NAME, sum(q == 'holds' for *_, q in rows), sum(q == 'known' for *_, q in rows), len(bad))); broken += len(bad)
        if 'accept' in sys.argv: debts[NAME] = {k: round(v, 2) for k, v, q in rows if q != 'holds'}
    if 'accept' in sys.argv: json.dump({k: v for k, v in sorted(debts.items()) if v}, open(f, 'w'), indent=1)
    elif broken: raise SystemExit(1)
