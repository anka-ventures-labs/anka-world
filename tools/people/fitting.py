"""What a tailor would write down about each body: python fitting.py [NAME ...]

GarmentCode cuts its patterns from some thirty measures, listed with drawings in
its docs. They are taken here off a body in the shared rest pose, in centimetres
and degrees, and written to $ATUM_HUMANS/patterns/measures/NAME.json.
"""
import sys
from scan import *
from rig import NAMES
from tape import outline, girth


def pieces(X, line, z0):
    """The part of a taut tape behind the balance line, the plane through the sides of the body."""
    e, t = line; p = X[e[:, 0]]*(1-t[:, None])+X[e[:, 1]]*t[:, None]; q = np.roll(p, -1, 0); n = 40; s = np.linspace(0, 1, n+1)[None, :, None]; r = p[:, None]*(1-s)+q[:, None]*s; m = (r[:, 1:]+r[:, :-1])/2; d = np.linalg.norm(np.diff(r, axis=1), axis=2)
    return float(d[m[..., 2] < z0].sum())


def measures(r):
    X, F, part, J = r['X'].astype(float), r['F'].astype(int), r['part'], r['J']; at = lambda n: J[NAMES.index(n)]; up = np.array([0, 1., 0]); has = lambda *p: np.isin(part, p)[F].all(1); mid = lambda n: abs(at('Left'+n)-at('Right'+n))
    trunk, low = F[has('trunk')], F[has('trunk', 'leg')]; ring = lambda f, y: outline(X, f, np.array([0, y, 0]), up); size = lambda f, y: float(girth(X, ring(f, y))); hip, neck, sh = at('Hips')[1], at('Neck'), at('LeftUpperArm')
    # the shoulder's outer point: over the joint of the arm, on the skin
    tip = X[np.isin(part, ['trunk', 'arm']) & (np.abs(X[:, 0]-sh[0]) < .012) & (np.abs(X[:, 2]-sh[2]) < .03)]; tip = tip[tip[:, 1].argmax()]; line_ = X[np.isin(part, ['trunk', 'neck']) & (np.abs(X[:, 2]-neck[2]) < .03) & (X[:, 1] > tip[1]-.01) & (X[:, 1] < neck[1]+.07)]
    # the root of the neck, where a collar sits: a bit over half of its girth wide, and as high as the outline is at that width
    way = at('Head')-neck; way = way/np.linalg.norm(way); near = F[has('neck', 'trunk', 'head') & (np.abs(X[F][..., 0]) < .095).all(1)]; thin = min(float(girth(X, l)) for l in (outline(X, near, neck+(at('Head')-neck)*k, way) for k in np.linspace(.35, .75, 7)) if l); side = .27*thin
    ys_ = np.linspace(neck[1]+.06, tip[1]+.01, 40); xs_ = np.array([np.abs(line_[np.abs(line_[:, 1]-y) < .008][:, 0]).max(initial=0) for y in ys_]); root_y = float(ys_[int(np.argmax(xs_ >= side))])
    body = X[part == 'trunk']; central = X[np.isin(part, ['trunk', 'neck']) & (np.abs(X[:, 0]) < .012)]; nape_y = root_y-.004; back = central[np.abs(central[:, 1]-nape_y) < .012]; nape = back[back[:, 2].argmin()]
    m = np.isin(part, ['trunk', 'leg']) & (np.abs(X[:, 0]) < .006) & (X[:, 1] < hip) & (X[:, 1] > at('LeftLowerLeg')[1]); fork = float(X[m, 1].min());
    # chest where it stands out furthest in front, seat where it does behind, waist where it is narrowest between them, but never far from two fifths up
    chest = body[(body[:, 1] < sh[1]-.07) & (body[:, 1] > sh[1]-.23) & (np.abs(np.abs(body[:, 0])-.09) < .03)]; bust = chest[chest[:, 2].argmax()]; bust_y = float(np.clip(bust[1], sh[1]-.20, sh[1]-.135)); wide = {y: size(low, y) for y in np.linspace(fork+.075, hip-.02, 12)}; hips_y = float(max(wide, key=wide.get)); seat = X[np.isin(part, ['trunk', 'leg']) & (np.abs(np.abs(X[:, 0])-.08) < .045) & (np.abs(X[:, 1]-hips_y) < .03)]; bum = seat[seat[:, 2].argmin()]
    between = bust_y-hips_y; ys = np.linspace(hips_y+between*.40, hips_y+between*.62, 14); waist_y = float(ys[np.argmin([size(trunk, y) for y in ys])]); z0 = lambda f, y: (lambda e, t: (lambda p: float((p[p[:, 0].argmax(), 2]+p[p[:, 0].argmin(), 2])/2))(X[e[:, 0]]*(1-t[:, None])+X[e[:, 1]]*t[:, None]))(*ring(f, y)); rear = lambda f, y: pieces(X, ring(f, y), z0(f, y))
    left = F[has('leg', 'trunk') & (X[F][..., 0] > .002).all(1)]; h = X[:, 1].max()
    down = lambda a, b, x: (lambda p: float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()))(np.array([(lambda q: [q[:, 1].mean(), q[:, 2].max()])(X[np.isin(part, ['trunk', 'neck']) & (np.abs(X[:, 1]-y) < .012) & (np.abs(np.abs(X[:, 0])-x*min(1, max(.75, (root_y-y)*8))) < .02)]) for y in np.linspace(a, b, 9)]))
    behind = lambda a, b: (lambda p: float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum()))(np.array([(lambda q: [y, q[:, 2].min()])(X[np.isin(part, ['trunk', 'neck']) & (np.abs(X[:, 1]-y) < .014) & (np.abs(X[:, 0]) < .03)]) for y in np.linspace(a, b, 9)]))
    arm = at('LeftHand')-sh; hang = float(np.degrees(np.arctan2(-arm[1], np.hypot(arm[0], arm[2])))); pit = X[(part == 'trunk') & (X[:, 0] > sh[0]*.72) & (X[:, 1] < sh[1]) & (X[:, 1] > sh[1]-.17)]; pit_y = float(np.quantile(pit[:, 1], .5)) if len(pit) else sh[1]-.11
    a, b = at('LeftLowerArm'), at('LeftHand'); way = (b-a)/np.linalg.norm(b-a); wrist = min(float(girth(X, l)) for l in (outline(X, F[has('arm', 'hand') & (X[F][..., 0] > .1).all(1)], a+(b-a)*k, way) for k in np.linspace(.86, .97, 6)) if l)
    shoulder_y = float(tip[1]); out = dict(height=h, head_l=h-nape[1], arm_length=np.linalg.norm(at('LeftLowerArm')-tip)+np.linalg.norm(b-a), arm_pose_angle=hang/100, armscye_depth=shoulder_y-pit_y, back_width=rear(trunk, bust_y), waist_back_width=rear(trunk, waist_y), hip_back_width=rear(low, hips_y),
        bust=size(trunk, bust_y), underbust=size(trunk, bust_y-.06), waist=size(trunk, waist_y), hips=size(low, hips_y), leg_circ=size(left, fork-.03), wrist=wrist, neck_w=2*side, shoulder_w=2*float(tip[0]), shoulder_incl=float(np.degrees(np.arctan2(root_y-shoulder_y, tip[0]-side)))/100,
        bust_line=down(root_y-.02, bust_y, .09), waist_over_bust_line=down(root_y-.02, waist_y, .09), vert_bust_line=nape[1]-bust_y, bust_points=2*abs(float(bust[0])), waist_line=behind(nape[1], waist_y), hips_line=waist_y-hips_y, crotch_hip_diff=max(hips_y-fork, .03), bum_points=2*abs(float(bum[0])), hip_inclination=0.)
    w_, h_ = (X[np.isin(part, ['trunk', 'leg']) & (np.abs(X[:, 1]-y) < .008)][:, 0].max() for y in (waist_y, hips_y)); out['hip_inclination'] = float(np.degrees(np.arctan2(max(h_-w_, .002), waist_y-hips_y)))/100
    return {k: round(float(v)*100, 3) for k, v in out.items()}, {'z': float(neck[2]), 'waist': waist_y, 'hips': hips_y, 'fork': fork, 'bust': bust_y}


if __name__ == '__main__':
    os.makedirs(ROOT+'patterns/measures', exist_ok=True); all_ = {}
    for name in sys.argv[1:] or json.load(open(os.path.join(HERE, 'library.json')))['bodies']: m, where = measures(np.load(ROOT+name+'/rest.npz', allow_pickle=True)); json.dump({'body': m, 'at': where}, open(ROOT+f'patterns/measures/{name}.json', 'w'), indent=1); all_[name] = m
    print('%-22s' % 'cm and degrees'+''.join('%9s' % n for n in all_)); [print('%-22s' % k+''.join('%9.1f' % m[k] for m in all_.values())) for k in next(iter(all_.values()))]
