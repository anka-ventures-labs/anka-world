"""A new person out of several real ones: python mix.py NAME [body|head|skin ...]

Nobody in particular was captured for them. NAME.json says under "mix":

  even     1 (or left out): both halves of the face alike in shape and broad tone,
           0: as crooked as the people it comes from
  survey   whose build: sex, age, stature and weight of real people, see tape.py.
           The body takes the mean of their measures
  like     whose body it starts from, in shares: a woman's for a woman
  shape    whose face, region by region: {"all": {KEY: share}, "nose": {..}}.
           Shares of a region add up to 1. `more` moves the result away from
           the plain mean of everybody used, which keeps it from looking bland
  tone     whose skin colour, in shares
  detail   whose brows, lips, pores and creases, region by region, one each
  scalp, eyes, body: whose hair roots, irises, and skin below the neck

KEY is a person (mara) or a capture (HSR0042-018) that went through wrap.py,
face.py, eyes.py and rest.py. All of them share one mesh and one texture
layout, so a point means the same place on everybody.

Writes NAME/person.npz, rest.npz, wrap.npz, head_raw.npz and NAME/out, which is
what shape.py and bare.py write for a captured person. Then supple.py, and the
clothes and hair are fitted as for anybody else.
"""
import sys, shutil
from scan import *
import torch, scipy.sparse as sp, scipy.sparse.linalg as sl
from mhr import MHR
from rig import *
import tape
from fit import nearest

REGIONS = ('all', 'brow', 'eyes', 'nose', 'mouth', 'jaw', 'ears')
T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32)


def source(key):
    """The head of a person or a capture in the rest pose, seen from the head's joint."""
    r = np.load(ROOT+key+'/rest.npz', allow_pickle=True); X = r['X_true'] if 'X_true' in r else r['X']; J = r['J']; o = J[NAMES.index('Head')]
    eyes = {k: (r[k]-o if k.endswith('/V') else r[k]) for k in r.files if k.startswith('eye_')}
    return dict(X=X.astype(float)-o, part=r['part'], F=r['F'], B=r['B_true'] if 'B_true' in r else r['B'], eyes=eyes, eye={n: J[NAMES.index(n)]-o for n in ('LeftEye', 'RightEye')})


def places(base, part):
    """How much each point belongs to each region of the face, 1 in all. Regions run into one another over some 2 cm."""
    E = np.load('data/mhr_eyes.npz'); head = part == 'head'; f = base[head]; nose = f[f[:, 2].argmax()]; eye = {s: base[E['loop_'+s]].mean(0) for s in 'lr'}; mid = (eye['l']+eye['r'])/2
    lips = np.array([0, nose[1]-.032, nose[2]-.018]); chin = f[(np.abs(f[:, 0]) < .004) & (f[:, 1] < lips[1]-.02)]; chin = chin[chin[:, 2].argmax()]; ear = np.abs(f[:, 0]).max()
    bump = lambda at, r: np.exp(-(((base-at)/r)**2).sum(1)); w = {}
    w['eyes'] = np.maximum(*(bump(eye[s], np.array([.021, .012, .03])) for s in 'lr')); w['brow'] = np.maximum(*(bump(eye[s]+[0, .024, 0], np.array([.03, .012, .04])) for s in 'lr'))
    w['nose'] = np.maximum(bump(nose+[0, 0, -.008], np.array([.02, .017, .024])), bump((nose+mid)/2+[0, 0, .004], np.array([.012, .02, .03]))); w['mouth'] = bump(lips, np.array([.031, .017, .03])); w['jaw'] = np.maximum(bump(chin, np.array([.05, .024, .06])), np.maximum(*(bump(chin+[s*.05, .022, -.05], np.array([.03, .03, .04])) for s in (1, -1))))
    w['ears'] = np.clip((np.abs(base[:, 0])-(ear-.022))/.012, 0, 1)*(np.abs(base[:, 1]-nose[1]-.01) < .05)
    w = {k: np.where(head, v, 0)*1.6 for k, v in w.items()}; much = sum(w.values()); return {'all': np.clip(1-much, 0, 1), **{k: v/np.maximum(much, 1) for k, v in w.items()}}


def shares(want, region): return want.get(region, want['all'])


def blend(want, get, w):
    """Sum over regions and people. get(key): what is blended, one row for each point of w."""
    keys = sorted({k for q in want.values() for k in q}); out = 0
    for k in keys:
        s = sum(v*shares(want, r).get(k, 0.) for r, v in w.items()); q = get(k); out = out+q*s.reshape(-1, *[1]*(q.ndim-1))
    return out


# --- body --------------------------------------------------------------------
def hanging():
    """The pose of somebody standing with their arms at their sides, in the model's own numbers."""
    p = np.zeros(204); at = MHR_PARAMETERS.index
    for s in 'lr': p[at(f'{s}_uparm_ry')] = -.78
    return p


def body(NAME, mix):
    s = tape.Survey(ROOT+'survey', mix['survey']); print('%d people in the survey are like this' % s.count); goal = dict(s.mean); goal.update(mix.get('measures', {})); off = {k: max(s.spread[k], .003) for k in tape.AT}
    m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); any_ = source(next(iter(mix['shape']['all']))); F, part = any_['F'].astype(np.int64), any_['part']; Ft = torch.as_tensor(F)
    PN = MHR_PARAMETERS; at = {n: i for i, n in enumerate(PN)}; long = np.array([any(k in n for k in ('scale', 'length', 'width')) for n in PN]); twin = [at.get(n.replace('scale_l_', 'scale_r_') if n.startswith('scale_l_') else 'r_'+n[2:] if n.startswith('l_') else n, i) for i, n in enumerate(PN)]
    H, w = heads(mix); size = head_size(H, F, part, w, mix, s); print('by the survey the skull gets %.3f of its width, the face %.3f, both %.3f of their height and %.3f of their length' % tuple(size[:4])); top = H['X'][part == 'head'][:, 1].max()*size[2]
    like = np.zeros((1, 45), np.float32)
    for k, v in mix.get('like', {}).items():
        p = ROOT+(settings(k).get('captures') or [k])[0]+'/person.npz'; like += v*np.load(p, allow_pickle=True)['idc']          # the model's zero is neither a man nor a woman
    like[:, 20:] = 0; like = T(like); idc, pose = like.clone().requires_grad_(True), torch.zeros(1, 204, requires_grad=True); Lt, on = T(long*1.), torch.as_tensor(ON); arms = T(hanging())[None]; tp = {k: ix(v) for k, v in TIPS.items()}; t = tape.Tape(F, part, goal, NAMES)
    def stand(add=0):
        p, j = m(idc*T(np.arange(45) < 20), pose*Lt+add, torch.zeros(1, 72), False); p, j = p[0]/100, j[0, :, :3]/100; low = torch.stack([torch.zeros(()), p[:, 1].min(), torch.zeros(())]); return p-low, j-low
    def read():
        p, j = stand(); q, _ = stand(arms); o = t.read(p, j[on], {k: j[i] for k, i in tp.items()}, q); o['stature'] = j[ON[NAMES.index('Head')], 1]+top; a = p[Ft]; o['weight'] = (a[:, 0]*torch.linalg.cross(a[:, 1], a[:, 2])).sum().abs()/6*1000; return p, j, o
    steps = 420; o = torch.optim.Adam([{'params': [idc], 'lr': .05}, {'params': [pose], 'lr': .012}]); down = torch.optim.lr_scheduler.CosineAnnealingLR(o, steps, 5e-4)
    for k in range(steps):
        if k % 60 == 0:
            with torch.no_grad(): p, j = stand(); t.lay(p.numpy().astype(float), j[on].numpy().astype(float))
        p, j, r = read(); L = sum(((r[n]-goal[n])/off[n])**2 for n in tape.AT)+((r['weight']-goal['weight'])/.6)**2+mix.get('hold', .05)*((idc-like)**2).sum()+6*((pose*Lt)**2).sum()+40*((pose[0]-pose[0, twin])*Lt).pow(2).sum(); o.zero_grad(); L.backward(); o.step(); down.step()
    with torch.no_grad(): p, j = stand(); t.lay(p.numpy().astype(float), j[on].numpy().astype(float)); p, j, r = read()
    print('%-32s %8s %8s %6s' % ('cm, kg', 'survey', 'body', 'off by'))
    for n in tape.AT: print('%-32s %8.1f %8.1f %6.1f spreads' % (n, goal[n]*100, float(r[n])*100, float((r[n]-goal[n])/off[n])))
    print('%-32s %8.1f %8.1f   (volume at 1 kg a litre)' % ('weight', goal['weight'], float(r['weight'])), ' shape numbers up to %.1f, lengths up to %.2f' % (float(idc.abs().max()), float((pose*Lt).abs().max())))
    I = (idc*T(np.arange(45) < 20)).detach().numpy(); P = (pose*Lt).detach().numpy()
    with torch.no_grad(): rest, state = m(T(I), T(P), torch.zeros(1, 72), False)
    os.makedirs(ROOT+NAME+'/out', exist_ok=True); np.savez(ROOT+NAME+'/person.npz', P=rest[0].numpy()/100, F=any_['F'], part=part, pose=P, idc=I, ex=np.zeros((1, 72), np.float32), state=state[0].numpy(), rstate=state[0].numpy(), rest=rest[0].numpy()/100, size=size, neck=goal['neckcircumference'])


# --- head --------------------------------------------------------------------
def heads(mix):
    """The blended head round its joint, with eyes that move with their lids."""
    want = mix['shape']; keys = sorted({k for q in want.values() for k in q}); S = {k: source(k) for k in keys}; part = S[keys[0]]['part']; base = np.mean([S[k]['X'] for k in keys], 0); w = places(base, part)
    for q in want.values(): assert abs(sum(q.values())-1) < 1e-6, 'shares of a region add up to 1: '+str(q)
    more = mix.get('more', 1.); X = blend(want, lambda k: S[k]['X'], w); X = base+(X-base)*more; one = shares(want, 'eyes'); mean = lambda f: (lambda b, q: b+(q-b)*more)(sum(f(S[k]) for k in keys)/len(keys), sum(f(S[k])*v for k, v in one.items()))
    even = mix.get('even', 1.)          # nobody's face is the same on both sides, and nobody asked for four people's crooked noses in one
    flip = np.array([-1., 1, 1]); q = np.load('mhr/assets/lod1.npz')['base_shape']/100.; _, i, b, _ = nearest(q*flip, q, S[keys[0]]['F']); X = X+(((X[S[keys[0]]['F'][i]]*b[..., None]).sum(1)*flip)-X)*.5*even
    out = dict(X=X, base=base, part=part, F=S[keys[0]]['F'], B=S[keys[0]]['B'], eye={n: mean(lambda s: s['eye'][n]) for n in ('LeftEye', 'RightEye')}, eyes=dict(S[max(one, key=one.get)]['eyes']))
    for s, n in (('l', 'LeftEye'), ('r', 'RightEye')): v = S[max(one, key=one.get)]; out['eyes'][f'eye_{s}/V'] = v['eyes'][f'eye_{s}/V']-v['eye'][n]+out['eye'][n]
    for n, m in (('LeftEye', 'RightEye'),): l, r = out['eye'][n], out['eye'][m]*flip; mid = (l+r)/2; move = {n: (mid-l)*even, m: ((mid-r)*even)*flip}
    for s, n in (('l', 'LeftEye'), ('r', 'RightEye')): out['eye'][n] = out['eye'][n]+move[n]; out['eyes'][f'eye_{s}/V'] = out['eyes'][f'eye_{s}/V']+move[n]
    return out, w


def head_size(H, F, part, w, mix, s):
    """How much wider, higher and longer the blended head has to be to agree with the heads in the survey. A heavy man's cheeks and a small woman's skull would otherwise stay in it."""
    X = H['X']; face = X[part == 'head']; E = np.load('data/mhr_eyes.npz'); eye = (X[E['loop_l']].mean(0)+X[E['loop_r']].mean(0))/2; mid = face[np.abs(face[:, 0]) < .004]; chin = mid[(mid[:, 2] > mid[:, 2].max()-.05)][:, 1].min()
    skin = (part == 'head') & (w['ears'] < .01); at = lambda lo, hi: skin & (X[:, 1] > eye[1]+lo) & (X[:, 1] < eye[1]+hi)
    have = {'headbreadth': np.ptp(X[at(.045, .08), 0]), 'headlength': np.ptp(X[at(.015, .06), 2]), 'bizygomaticbreadth': np.ptp(X[at(-.035, -.005) & (X[:, 2] > eye[2]-.065), 0]), 'mentonsellionlength': eye[1]+.005-chin, 'interpupillarybreadth': np.linalg.norm(H['eye']['LeftEye']-H['eye']['RightEye'])}
    print('head, cm: '+', '.join('%s %.1f (survey %.1f)' % (k, v*100, s.mean[k]*100) for k, v in have.items())); r = {k: s.mean[k]/v for k, v in have.items()}
    q = np.clip([r['headbreadth'], r['bizygomaticbreadth'], r['mentonsellionlength'], r['headlength'], r['interpupillarybreadth']], .88, 1.1); return np.r_[q, eye[1], have['interpupillarybreadth']/2, have['bizygomaticbreadth']/2]


def sized(P, q):
    """Points of the blended head at the size the survey asks for. The width goes over from the skull's to the face's between the brows and the cheekbones, and across the face from the eyes' distance to the cheekbones'."""
    skull, face, high, long, eyes, level, inner, outer = q; k = lambda t: (lambda t: t*t*(3-2*t))(np.clip(t, 0, 1)); x = np.abs(P[..., 0]); a, b = eyes*inner, face*outer
    wide = np.where(x < inner, x*eyes, np.where(x < outer, a+(x-inner)*(b-a)/(outer-inner), x*face)); t = k((P[..., 1]-level+.005)/.045); wide = wide+(x*skull-wide)*t
    return np.stack([np.sign(P[..., 0])*wide, P[..., 1]*high, P[..., 2]*long], -1)


def head(NAME, mix):
    """The blended head on the body, and the neck run into both."""
    H, w = heads(mix); W = dict(np.load(ROOT+NAME+'/person.npz', allow_pickle=True)); size = W['size']; F, part = H['F'], H['part']; X = W['rest'].astype(float); state = W['state'].astype(float); J = state[ON, :3]/100; at = lambda n: J[NAMES.index(n)]
    D = sized(H['X'], size)+at('Head')-X; base, top = at('Neck')[1], at('Head')[1]; fixed = (part == 'head') | ((part == 'neck') & (X[:, 1] > top-.005)); free = ~fixed & np.isin(part, ['neck', 'trunk']) & (X[:, 1] > base-.03); free |= (part == 'neck') & ~fixed
    A = adjacency(F, len(X)); L = sp.identity(len(X))-sp.diags(1/np.asarray(A.sum(1)).ravel())@A; Q = (L.T@L).tocsc(); hold = np.where(free, 1e-9, 1e4); D[~fixed & ~free] = 0; D = sl.splu((sp.diags(hold)+Q).tocsc()).solve(hold[:, None]*np.where(free[:, None], 0, D)); X = X+D
    # the model has hardly a number for a neck alone, and under the jaw it comes from the faces, so its girth is brought to the survey's here: about its own axis, fading out into the shoulders and towards the chin
    a, b = at('Neck'), at('Head'); way = b-a; way_ = way/np.linalg.norm(way); f = F[np.isin(part, ['neck', 'trunk', 'head'])[F].all(1)]
    for turn_ in range(6):
        near_ = f[(np.linalg.norm(X[f]-a-((X[f]-a)@way_)[..., None]*way_, axis=2) < .1).all(1)]; have = min(float(tape.girth(X, l)) for l in (tape.outline(X, near_, a+way*q, tilted) for q in np.linspace(.4, 1, 7) for tilted in (np.array([0, np.cos(g), np.sin(g)]) for g in (.15, .3, .45))) if l)
        if turn_ == 0: was = have
        t = ((X-a)@way_)/np.linalg.norm(way); mid = a+np.outer((X-a)@way_, way_); far = np.linalg.norm(X-mid, axis=1); k = np.interp(t, [-.2, .35, 1., 1.5], [0, 1, 1, 0])*np.clip((.115-far)/.035, 0, 1)*np.isin(part, ['neck', 'trunk', 'head']); X = X+(X-mid)*(float(W['neck'])/have-1)*k[:, None]
    print('neck %.1f cm, was %.1f, the survey says %.1f' % (have*100, was*100, float(W['neck'])*100))
    eyes = dict(H['eyes']); caps = np.load('data/mhr_eyes.npz')
    for s, n in (('l', 'LeftEye'), ('r', 'RightEye')):
        J[NAMES.index(n)] = c = at('Head')+sized(H['eye'][n], size); V = eyes[f'eye_{s}/V']; eyes[f'eye_{s}/V'] = V-H['eye'][n]+c          # an eyeball is an eyeball: 24 mm on everybody
        near = np.where(np.linalg.norm(X-c, axis=1) < .03)[0]; d = X[near]-c; r = np.linalg.norm(d, axis=1); k = (r < .01245) & (d[:, 2] > 0); X[near[k]] = c+d[k]/r[k, None]*.01245
        r = np.linalg.norm(X[caps['loop_'+s]]-c, axis=1)*1000; print('lid', s, 'to the middle of the eyeball, mm: %.1f to %.1f (ball 12.1)' % (r.min(), r.max()))
    tips = np.array([state[ix(v), :3]/100 for v in TIPS.values()]); low = X[:, 1].min(); X[:, 1] -= low; J[:, 1] -= low; tips[:, 1] -= low
    for k in eyes:
        if k.endswith('/V'): eyes[k][:, 1] -= low
    np.savez_compressed(ROOT+NAME+'/rest.npz', X=X, F=F, part=part, B=H['B'], J=J, names=NAMES, parents=PARENT, tips=tips, tip_names=list(TIPS), **eyes)
    np.savez(ROOT+NAME+'/wrap.npz', X=X, F=F, part=part, **{k: W[k] for k in ('state', 'rstate', 'pose', 'idc', 'ex')}); shutil.copy(ROOT+next(iter(mix['shape']['all']))+'/head_raw.npz', ROOT+NAME+'/head_raw.npz')
    print('eyes %.1f mm apart' % (1000*np.linalg.norm(at('LeftEye')-at('RightEye')))); print('%s stands %.3f m tall' % (NAME, np.ptp(X[:, 1])))


# --- skin --------------------------------------------------------------------
SIDE = 4096
# where the features lie in the head's picture, as shares of its side: middle and half width of each patch
SPOTS = {'brow': [(.375, .735, .085, .034), (.625, .735, .085, .034)], 'eyes': [(.375, .635, .10, .075), (.625, .635, .10, .075)], 'nose': [(.5, .53, .10, .09)], 'mouth': [(.5, .385, .13, .115)], 'jaw': [(.5, .25, .22, .11)], 'ears': [(.13, .55, .085, .14), (.87, .55, .085, .14)], 'crown': [(.5, 1.06, .7, .20)], 'neck': [(.5, .06, .6, .11)]}


def patches(names, side):
    """The regions of the face in its picture, softly edged, 1 in all."""
    y, x = np.mgrid[0:side, 0:side].astype(np.float32)/side; out = {}
    for n in names:
        if n != 'all': out[n] = np.max([np.clip((1.25-np.sqrt(((x-a)/c)**2+((y-b)/d)**2))/.5, 0, 1) for a, b, c, d in SPOTS[n]], 0); out[n] = out[n]*out[n]*(3-2*out[n])
    much = sum(out.values()) if out else np.zeros((side, side), np.float32); return {'all': np.clip(1-much, 0, 1), **{k: v/np.maximum(much, 1) for k, v in out.items()}}


def skin(NAME, mix):
    """Colour in two layers: broad tone, mixed from everybody, and all finer things (brows, lips, pores, creases) as what they make of the tone under them, each region from one person."""
    import cv2, gl; from bake import fill, layout
    O = ROOT+NAME+'/out/'; os.makedirs(O, exist_ok=True); want = mix['detail']; keys = sorted({k for q in want.values() for k in q} | set(mix['tone'])); at = patches(want, SIDE); cover = mix['scalp']; big = lambda a: cv2.resize(a, (SIDE, SIDE), interpolation=cv2.INTER_CUBIC)
    pic = lambda k, n: np.asarray(Image.open(ROOT+k+'/out/'+n+'.png').convert('RGB')).astype(np.float32); roots = lambda k: big(pic(k, 'head_surface')[..., 2]/255).clip(0, 1); small = 512
    y, x = np.mgrid[0:small, 0:small].astype(np.float32)/small; plain = np.ones((small, small), np.float32)
    for n, r in (('brow', 1.25), ('eyes', 1.15), ('mouth', .75), ('nose', .5)): plain *= np.min([np.sqrt(((x-a)/c)**2+((y-b)/d)**2) > r for a, b, c, d in SPOTS[n]], 0)
    tone = np.zeros((small, small, 3), np.float32); fine = np.zeros((SIDE, SIDE, 3), np.float32); bumps = np.zeros((SIDE, SIDE, 3), np.float32); gloss = 0
    for k in keys:
        C = pic(k, 'head_albedo'); C = big(C) if len(C) != SIDE else C; h = roots(k); c = cv2.resize(C, (small, small), interpolation=cv2.INTER_AREA); ok = plain*(cv2.resize(h, (small, small), interpolation=cv2.INTER_AREA) < .03); ok = cv2.erode(ok, np.ones((5, 5)))
        flat = fill(c, ok); flat = cv2.GaussianBlur(flat, (0, 0), 22); share = sum(v*shares(want, r).get(k, 0.) for r, v in at.items()); tone += flat*mix['tone'].get(k, 0.); print(k, 'skin', np.median(c[ok > .5], 0).round())
        if share.max() > 0:
            d = np.log((C+2)/(big(flat)+2)); free = big(1-cv2.GaussianBlur(np.clip(cv2.dilate(cv2.resize(h, (1024, 1024), interpolation=cv2.INTER_AREA), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))*4, 0, 1), (0, 0), 8)).clip(0, 1); fine += d*(share*free)[..., None]; n = pic(k, 'head_normal'); n = big(n) if len(n) != SIDE else n; bumps += (n/127.5-1)*share[..., None]; gloss = gloss+pic(k, 'head_surface')*cv2.resize(share, (1024, 1024), interpolation=cv2.INTER_AREA)[..., None]
        del C, h
    tone = tone+(tone[:, ::-1]-tone)*.5*mix.get('even', 1.)          # a lamp stood on one side; freckles and brows stay as they are
    tone = tone/sum(mix['tone'].values())*np.array(mix.get('shade', [1, 1, 1]), np.float32); out = np.exp(fine)*(big(tone)+2)-2
    h = roots(cover)[..., None]; hair = np.array(settings(mix.get('hair_like', cover))['hair']['scalp'] if 'hair' in settings(mix.get('hair_like', cover)) else [36, 28, 24], np.float32); grain = pic(cover, 'head_albedo'); out = out*(1-h)+np.minimum(grain, 255)*h
    n = pic(cover, 'head_normal')/127.5-1; bumps = bumps*(1-h)+n*h; bumps /= np.linalg.norm(bumps, axis=2, keepdims=True)+1e-6; hs = cv2.resize(h[..., 0], (1024, 1024), interpolation=cv2.INTER_AREA)[..., None]; gloss = gloss*(1-hs)+pic(cover, 'head_surface')*hs
    sv = lambda a, n: Image.fromarray(np.clip(a+.5, 0, 255).astype(np.uint8)).save(O+n+'.png'); sv(out, 'head_albedo'); sv((bumps*.5+.5)*255, 'head_normal'); sv(gloss, 'head_surface')
    shutil.copy(ROOT+mix['eyes']+'/out/eye_albedo.png', O+'eye_albedo.png')
    # below the neck: one person's skin, moved to the new tone. Where head and body meet the change is read off the head's two pictures, from there it runs on over the body
    R = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True); X, F, part = R['X'], R['F'], R['part']; q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; Z = np.load(ROOT+NAME+'/head_raw.npz'); ab, ff = Z['ab'], Z['ff']; rest = np.ones(len(F), bool); rest[ff] = False
    b = mix['body']; old = pic(b, 'head_albedo'); old = big(old) if len(old) != SIDE else old; soft = lambda a: cv2.GaussianBlur(a, (0, 0), 16); ratio = np.log((soft(out)+2)/(soft(old)+2)); fv, fu = F[ff].ravel(), uf[ff].ravel(); seam = np.isin(fv, F[rest].ravel()); px = ((uv[fu[seam]]-ab[:2])/(ab[2:]-ab[:2])*[SIDE, -SIDE]+[0, SIDE]).astype(int).clip(8, SIDE-9)
    go, count = np.zeros((len(X), 3)), np.zeros(len(X)); np.add.at(go, fv[seam], ratio[px[:, 1], px[:, 0]]); np.add.at(count, fv[seam], 1); go /= np.maximum(count, 1)[:, None]; mean = np.median(go[count > 0], 0); A = adjacency(F, len(X)); L = sp.diags(np.asarray(A.sum(1)).ravel())-A
    hold = np.where(count > 0, 1e3, 2e-3); go = sl.splu((sp.diags(hold)+L).tocsc()).solve(hold[:, None]*np.where(count[:, None] > 0, go, mean)); print('skin below the neck becomes %s of %s\'s' % (np.exp(mean).round(2), b))
    _, _, G, m = layout(X, normals(X, F), go, F[rest], uv, uf[rest], 2048); G = big(fill(G, m.astype(np.float32)).astype(np.float32)); C = pic(b, 'body_albedo'); C = big(C) if len(C) != SIDE else C; sv((C+2)*np.exp(G)-2, 'body_albedo')
    for n in ('body_normal', 'body_surface'): shutil.copy(ROOT+b+'/out/'+n+'.png', O+n+'.png')


def look(NAME):
    import gl
    r = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True); X, F = r['X'], r['F']; q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; Z = np.load(ROOT+NAME+'/head_raw.npz'); ab, ff = Z['ab'], Z['ff']; rest = np.ones(len(F), bool); rest[ff] = False; N = normals(X, F); O = ROOT+NAME+'/out/'; tx = lambda n: gl.tex(Image.open(O+n+'.png').convert('RGB'))
    ms = [gl.mesh(X, F[ff], N, t=(uv-ab[:2])/(ab[2:]-ab[:2]), g=uf[ff], tx=tx('head_albedo'), lit=.3), gl.mesh(X, F[rest], N, t=uv, g=uf[rest], tx=tx('body_albedo'), lit=.3)]+[gl.mesh(r[f'eye_{s}/V'], r[f'eye_{s}/F'], t=r[f'eye_{s}/uv'], g=r[f'eye_{s}/F'], tx=tx('eye_albedo'), lit=.1) for s in 'lr']
    c = X[r['part'] == 'head'].mean(0); gl.sheet([gl.draw(ms, y, c, .145, (900, 1100)) for y in (0, .7, 1.57)]+[gl.draw(ms, y, (0, .94, 0), .99, (620, 1100)) for y in (0, 3.14)], f'mix_{NAME}.png')


if __name__ == '__main__':
    NAME = sys.argv[1]; MIX = settings(NAME)['mix']
    for step in sys.argv[2:] or ['body', 'head', 'skin']: print('==', step); globals()[step](NAME, MIX)
    if os.path.exists(ROOT+NAME+'/out/body_albedo.png'): look(NAME)
