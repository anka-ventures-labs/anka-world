"""A person out of pictures of them from the front, the side and the back: python picture.py NAME [body ...]

The pictures are $ATUM_HUMANS/pictures/NAME/suit.png (three views in one row, in tight
clothes, arms off the body, on a plain ground) and face.png (front, three quarters, side).
NAME.json says under "picture": stature in metres, `like` a person to start from.

body    the body model's shape, lengths and posture, until its outline lies on
        the three outlines. Both halves are kept alike.

Writes NAME/person.npz and rest.npz like shape.py.
"""
import sys
from scan import *
import torch, cv2
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from mhr import MHR
from rig import *

T = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32)
VIEWS = ('front', 'side', 'back')


def cutouts(path):
    """The people in a row on a plain ground: for each its mask on the whole picture."""
    a = cv2.imread(path).astype(np.float32)/255; lab = cv2.cvtColor(a, cv2.COLOR_BGR2LAB); ground = np.median(np.hstack([lab[:, :12], lab[:, -12:]]), axis=1)[:, None]
    m = np.linalg.norm((lab-ground)*[.7, 1.4, 1.4], axis=2) > 7; m = nd.binary_fill_holes(nd.binary_opening(m, iterations=2)); l, n = nd.label(m); size = nd.sum(m, l, range(1, n+1)); k = np.argsort(-size)[:3]+1
    return a, [l == i for i in sorted(k, key=lambda i: np.where((l == i).any(0))[0][0])]


def outline(m, step=3):
    """Points along the edge of a mask, with the way out."""
    c = max(cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0].astype(float); s = np.stack([nd.gaussian_filter1d(c[:, i], 2, mode='wrap') for i in (0, 1)], 1); t = np.roll(s, -3, 0)-np.roll(s, 3, 0); n = np.c_[t[:, 1], -t[:, 0]]; n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; y, x = np.clip((s+n*4).round().astype(int).T[::-1], 0, np.array(m.shape)[:, None]-1)
    n = np.where(m[y, x].mean() > .5, -1, 1)*n; return s[::step], n[::step]


def body(NAME, how):
    a, masks = cutouts(ROOT+f'pictures/{NAME}/suit.png'); like = np.load(ROOT+how['like']+'/person.npz', allow_pickle=True); F, part = like['F'].astype(np.int64), like['part']; m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); PN = MHR_PARAMETERS; at = {n: i for i, n in enumerate(PN)}
    from tape import Survey
    long = T([any(k in n for k in ('scale', 'length', 'width')) for n in PN]); other = {'l_': 'r_', 'r_': 'l_', 'scale_l_': 'scale_r_', 'scale_r_': 'scale_l_'}; twin = [next((at[b+n[len(a):]] for a, b in other.items() if n.startswith(a) and b+n[len(a):] in at), i) for i, n in enumerate(PN)]; centre = torch.as_tensor([i for i, n in enumerate(MHR_NAMES) if n.startswith('c_')])
    lines = [outline(q) for q in masks]; feet = max(l[:, 1].max() for l, _ in lines); high = min(l[:, 1].min() for l, _ in lines); skull = how.get('hair', .035); scale = (feet-high)/(how['stature']+skull); print('one metre is %.0f pixels, the hair stands %.0f mm over the skull (said, not measured)' % (scale, skull*1000))
    cut = [l[:, 1] > high+(feet-high)*.135 for l, _ in lines]; want = [(l[c], n[c]) for (l, n), c in zip(lines, cut)]          # hair says nothing about a skull
    idc0 = T(like['idc']); idc, pose = idc0.clone().requires_grad_(True), T(like['pose']).clone().requires_grad_(True); start = T(like['pose']); mid = [np.mean([l[c][:, 0].min(), l[c][:, 0].max()]) for (l, n), c in zip(lines, cut)]; shift = torch.tensor([[x, feet] for x in mid], dtype=torch.float32, requires_grad=True); size = torch.tensor([scale], dtype=torch.float32, requires_grad=True); eye = torch.tensor([how.get('eye', 1.0)]); far = torch.tensor([6.0], requires_grad=True); on = torch.as_tensor(ON); turn = torch.zeros(3, 3, requires_grad=True)
    arms = [i for i, n in enumerate(PN) if any(k in n for k in ('uparm', 'lowarm', 'wrist', 'clavicle', 'upleg', 'lowleg', 'foot', 'spine', 'neck', 'root', 'ball', 'head', 'talocrural', 'subtalar'))]; free = np.zeros(204); free[arms] = 1; free = T(free)
    def stand():
        q = pose*(long+free*(1-long)); q = (q+q[:, twin])/2; p, j = m(idc, q, torch.zeros(1, 72), False); p, j = p[0]/100, j[0, :, :3]/100; low = p[:, 1].min(); return p-torch.stack([low*0, low, low*0]), q, j[centre, 0]
    def look(p, i):
        X = {'front': p[:, 0], 'back': -p[:, 0], 'side': p[:, 2]}[VIEWS[i]]; Z = {'front': p[:, 2], 'back': -p[:, 2], 'side': -p[:, 0]}[VIEWS[i]]; k = far/(far-Z); return torch.stack([shift[i, 0]+X*k*size, shift[i, 1]-((p[:, 1]-eye)*k+eye)*size], 1)
    keep = ~np.isin(part, ['head']); body_ = np.where(keep)[0]; H, W = masks[0].shape
    def rim(q):
        r = np.zeros((H, W), np.uint8); cv2.setNumThreads(2)
        for t in q[F].round().astype(np.int32): cv2.fillConvexPoly(r, t, 1)
        l, n = outline(r > 0, 1); d, k = cKDTree(q).query(l); u, w = np.unique(k, return_index=True); ok = keep[u] & (d[w] < 3); return u[ok], n[w[ok]], r > 0
    steps = how.get('steps', 420); o = torch.optim.Adam([{'params': [idc], 'lr': .04}, {'params': [pose], 'lr': .008}, {'params': [shift], 'lr': 1.}, {'params': [size], 'lr': .3}, {'params': [far], 'lr': .05}]); down = torch.optim.lr_scheduler.CosineAnnealingLR(o, steps, 1e-3)
    for k in range(steps+1):
        p, q, spine = stand(); s = [look(p, i) for i in range(3)]
        if k % 10 == 0:
            R = [rim(x.detach().numpy()) for x in s]
            if k % 140 == 0 or k == steps: print(k, 'mean distance of the outlines, mm:', ', '.join('%s %.1f' % (VIEWS[i], 1000/float(size)*np.mean(cKDTree(s[i].detach().numpy()[R[i][0]]).query(want[i][0])[0])) for i in range(3)), flush=True)
        if k == steps: break
        L = 0
        for i in range(3):
            u, n, _ = R[i]; v = s[i][torch.as_tensor(u)]; c, cn = want[i]; vv = v.detach().numpy(); f = lambda x, nx: np.c_[x, nx*25]          # near, and facing the same way
            d, j = cKDTree(f(vv, n)).query(f(c, cn)); g = np.clip(1.5-d/60, 0, 1); e = ((v[torch.as_tensor(j)]-T(c))*T(cn)).sum(1); L = L+(T(g)*torch.nn.functional.huber_loss(e, torch.zeros_like(e), reduction='none', delta=8.)).mean()
            d, j = cKDTree(f(c, cn)).query(f(vv, n)); g = np.clip(1.5-d/60, 0, 1)*(vv[:, 1] > high+(feet-high)*.135); e = ((v-T(c[j]))*T(cn[j])).sum(1); L = L+(T(g)*torch.nn.functional.huber_loss(e, torch.zeros_like(e), reduction='none', delta=8.)).mean()
        L = L+how.get('hold', .08)*((idc-idc0)**2).sum()+4e4*(spine**2).sum()+how.get('stiff', 12.)*(((pose-start)*long)**2).sum()+.6*((pose*free*(1-long))**2).sum()+50*((size/scale-1)**2).sum()*10+.2*((far-6)**2).sum(); o.zero_grad(); L.backward(); o.step(); down.step()
    with torch.no_grad(): p, q, _ = stand(); s = [look(p, i).numpy() for i in range(3)]
    print('camera %.1f m away, stature with that skull %.3f m' % (float(far), float(p[:, 1].max()))); print('shape numbers', idc.detach().numpy()[0, :20].round(2).tolist())
    show = []
    for i in range(3):
        c = (a*255).astype(np.uint8).copy(); r = rim(s[i])[2]; e = r ^ nd.binary_erosion(r, iterations=1); c[e] = (0, 0, 255); y, x = np.where(masks[i]); show.append(cv2.resize(c[y.min()-5:y.max()+5, int((x.min()+x.max())/2)-230:int((x.min()+x.max())/2)+230], None, fx=1.6, fy=1.6))
    h = min(x.shape[0] for x in show); cv2.imwrite('picture_body.png', np.hstack([x[:h] for x in show]))
    P = (q*long).detach().numpy(); I = idc.detach().numpy(); state = lambda P_: m(T(I), T(P_), torch.zeros(1, 72), False)
    with torch.no_grad(): rest, st = state(P); posed, ps = state(q.detach().numpy())
    os.makedirs(ROOT+NAME+'/out', exist_ok=True); np.savez(ROOT+NAME+'/person.npz', P=rest[0].numpy()/100, F=like['F'], part=part, pose=P, posture=q.detach().numpy(), idc=I, ex=np.zeros((1, 72), np.float32), state=st[0].numpy(), rstate=st[0].numpy(), rest=rest[0].numpy()/100, size=like['size'], neck=like['neck'])


# --- head --------------------------------------------------------------------
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


LIDS = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246, 263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]


def panels(path):
    """The three pictures of the face and where each begins in the file."""
    a = cv2.imread(path); g = np.abs(np.diff(a.astype(np.float32), axis=1)).mean((0, 2)); _, m = cutouts(path); at = [(np.where(q.any(0))[0][0], np.where(q.any(0))[0][-1]) for q in m]; cut = [0]+[(at[i][1]+at[i+1][0])//2 for i in range(2)]+[a.shape[1]]; return a, cut, m


def landmarks(a, cut):
    """The 478 points of MediaPipe in each picture where it finds a face, in pixels of the whole file."""
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    D = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions('data/face.task'), num_faces=1, min_face_detection_confidence=.2, min_face_presence_confidence=.2)); out = []
    for i in range(3):
        q = cv2.cvtColor(a[:, cut[i]:cut[i+1]], cv2.COLOR_BGR2RGB).copy(); r = D.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=q)); out.append(np.array([[p.x*q.shape[1]+cut[i], p.y*q.shape[0]] for p in r.face_landmarks[0]]) if r.face_landmarks else None)
    return out


def rodrigues(r):
    a = torch.sqrt((r*r).sum()+1e-12); k = r/a; z = torch.zeros(()); K = torch.stack([torch.stack([z, -k[2], k[1]]), torch.stack([k[2], z, -k[0]]), torch.stack([-k[1], k[0], z])]); return torch.eye(3)+torch.sin(a)*K+(1-torch.cos(a))*(K@K)


def head(NAME, how):
    import scipy.sparse as sp
    W = dict(np.load(ROOT+NAME+'/person.npz', allow_pickle=True)); F, part = W['F'].astype(np.int64), W['part']; m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); a, cut, masks = panels(ROOT+f'pictures/{NAME}/face.png'); L2 = landmarks(a, cut); print('faces found:', [x is not None for x in L2])
    Q = np.load(ROOT+how.get('marks', 'HSR0040-037')+'/mhr_marks.npz'); ok = np.where(Q['ok'])[0]; base = np.load('mhr/assets/lod1.npz')['base_shape']/100.; from fit import nearest
    donor = np.load(ROOT+how.get('marks', 'HSR0040-037')+'/body.npz', allow_pickle=True)['P']; _, f, w, _ = nearest(Q['point'], donor.astype(float), F); tri = torch.as_tensor(F[f]); w = T(w)          # the same place on anybody
    weight = np.ones(len(ok)); weight[np.isin(ok, OVAL)] = .15; weight[np.isin(ok, LIDS)] = how.get('lids', 8.); keep = part[F[f][:, 0]] == 'head'; weight = T(weight*keep); idc0 = T(W['idc']); idc = idc0.clone().requires_grad_(True); P = T(W['pose']); hd = np.isin(part, ['head']); top = T(W['rest'][hd].mean(0)); body_ = torch.arange(45) < 20
    # the profile, from under the hair to the neck: the side of the outline that looks ahead
    l, n = outline(masks[2], 1); prof = L2[2] if L2[2] is not None else None; eye_y = np.mean([x[[33, 263], 1].mean() for x in L2[:2] if x is not None]); chin_y = np.mean([x[152, 1] for x in L2[:2] if x is not None]); tall = chin_y-eye_y; ahead = l[:, 0] > l[(l[:, 1] > eye_y) & (l[:, 1] < chin_y)][:, 0].max()-tall*1.0; c = ahead & (l[:, 1] > eye_y-tall*how.get('brow', -.02)) & (l[:, 1] < chin_y+tall*.30); line, way = l[c][::2], n[c][::2]
    px = float(np.linalg.norm(L2[0][468]-L2[0][473]))/how.get('pupils', .0640); print('one metre is %.0f pixels, if his pupils are %.0f mm apart' % (px, 1000*how.get('pupils', .0640))); r = torch.tensor([[0, 0, 0], [0, .6, 0], [0, 1.5708, 0]], dtype=torch.float32, requires_grad=True); mid = [np.mean(x[[33, 263], 0]) if x is not None else line[:, 0].max()-.09*px for x in L2]; t = torch.tensor([[x, eye_y+.02*px] for x in mid], dtype=torch.float32, requires_grad=True); size = torch.tensor([px]*3, dtype=torch.float32, requires_grad=True); far = 2.2
    def shape(D=None): p, _ = m(torch.where(body_, idc0, idc), P, torch.zeros(1, 72), False); p = p[0]/100; return p if D is None else p+D
    def look(p, i): q = (p-top)@rodrigues(r[i]).T; k = far/(far-q[:, 2]); return torch.stack([t[i, 0]+q[:, 0]*k*size[i], t[i, 1]-q[:, 1]*k*size[i]], 1), q
    def errors(p):
        e, seen_ = 0, []
        for i in range(2):
            if L2[i] is None: continue
            q, z = look((p[tri]*w[..., None]).sum(1), i); d = (q-T(L2[i][ok]))/size[i]*1000; g = weight.clone()
            if i == 1: nose = T(p.detach().numpy()[F[f]].mean(1)-top.numpy()); g = g*T((nose[:, 0] < .012).float() if False else (np.asarray(nose[:, 0]) < .02)*1.)*T((~np.isin(ok, OVAL))*1.)          # what lies beyond the nose is guessed by the finder
            e = e+(g*torch.nn.functional.huber_loss(d, torch.zeros_like(d), reduction='none', delta=4.).sum(1)).sum()/weight.gt(0).sum(); seen_.append(float((d.detach().norm(dim=1)*g).sum()/g.sum()))
        idx = np.where(hd | (part == 'neck'))[0]; q, z = look(p[torch.as_tensor(idx)], 2); v = q.detach().numpy(); s = v[:, 0]; o = np.lexsort((-s, (v[:, 1]/2).round())); _, u = np.unique((v[o, 1]/2).round(), return_index=True); u = o[u]; u = u[(v[u, 1] > line[:, 1].min()-6) & (v[u, 1] < line[:, 1].max()+6)]; d, j = cKDTree(np.c_[v[u]]).query(line); g = T(np.clip(2-d/25, 0, 1)); x = ((q[torch.as_tensor(u[j])]-T(line))*T(way)).sum(1)/size[2]*1000
        y = (q[torch.as_tensor(u[j])]-T(line))[:, 1]/size[2]*1000; seen_.append(float((x.detach().abs()*g).sum()/g.sum())); e = e+2.*(g*torch.nn.functional.huber_loss(x, torch.zeros_like(x), reduction='none', delta=4.)).mean()
        nose_tip = q[torch.as_tensor(int(s.argmax()))] if True else None; tip = line[line[:, 1] < eye_y+tall*.75]; tip = tip[tip[:, 0].argmax()]; near = np.where((v[:, 1] < v[:, 1].max()) & (np.abs(p.detach().numpy()[idx, 0]) < .004) & (v[:, 0] > s.max()-8))[0]; hi = near[v[near, 0].argmax()]; e = e+.6*(((q[int(hi)]-T(tip))/size[2]*1000)**2).sum()/4
        return e, seen_
    side = lambda r: 400*((r[2]-torch.tensor([0, 1.5708, 0]))**2).sum()+40*(r[:2, 2]**2).sum()          # a profile is a profile
    o = torch.optim.Adam([{'params': [idc], 'lr': .04}, {'params': [r], 'lr': .01}, {'params': [t, size], 'lr': 1.}])
    for k in range(500):
        p = shape(); e, s = errors(p); e = e+how.get('hold_face', .03)*((idc-idc0)[:, 20:40]**2).sum()+side(r)+3000*(torch.log(size[:2]/px)**2).sum()+300*(torch.log(size[2]/px)**2)
        o.zero_grad(); e.backward(); o.step()
        if k % 125 == 0 or k == 499: print('shape numbers', k, 'off by mm: '+', '.join('%.2f' % x for x in s), flush=True)
    print('turned by', np.degrees(r.detach().numpy()).round(1).tolist(), 'one metre is', size.detach().numpy().round())
    # what twenty numbers cannot say: every point of the face moves, together with its neighbours, the same on both sides
    with torch.no_grad(): p0 = shape()
    A = adjacency(F, len(part)); deg = np.asarray(A.sum(1)).ravel(); Lp = (sp.identity(len(part))-sp.diags(1/deg)@A).tocoo(); Lt = torch.sparse_coo_tensor(np.vstack([Lp.row, Lp.col]), T(Lp.data), Lp.shape).coalesce(); soft = T(hd*np.clip((p0.numpy()[:, 2]-(p0.numpy()[hd][:, 2].max()-.13))/.03, 0, 1))[:, None]
    flip = np.array([-1., 1, 1]); _, fi, fw, _ = nearest(base*flip, base, F); mt, mw = torch.as_tensor(F[fi]), T(fw)[..., None]; D = torch.zeros_like(p0, requires_grad=True); o = torch.optim.Adam([{'params': [D], 'lr': .0002}, {'params': [r], 'lr': .001}, {'params': [t, size], 'lr': .2}])
    def moved(): d = torch.sparse.mm(Lt_s, D) if False else D*soft; mirror = (d[mt]*mw).sum(1)*T(flip); return (d+mirror)/2
    for k in range(600):
        d = moved(); e, s = errors(p0+d); e = e+side(r)+3000*(torch.log(size[:2]/px)**2).sum()+300*(torch.log(size[2]/px)**2)+how.get('smooth', 4e4)*(torch.sparse.mm(Lt, d)**2).sum()+how.get('near', 100.)*(d**2).sum(); o.zero_grad(); e.backward(); o.step()
        if k % 200 == 0 or k == 599: print('points', k, 'off by mm: '+', '.join('%.2f' % x for x in s), 'moved up to %.1f mm' % float(d.norm(dim=1).max()*1000), flush=True)
    with torch.no_grad(): X = (p0+moved()).numpy().astype(float); cams = [dict(r=rodrigues(r[i]).numpy(), t=t[i].numpy(), s=float(size[i])) for i in range(3)]
    np.savez(ROOT+NAME+'/face_fit.npz', marks=np.stack([x if x is not None else np.full((478, 2), np.nan) for x in L2]), X=X, top=top.numpy(), far=far, idc=torch.where(body_, idc0, idc).detach().numpy(), **{f'{k}{i}': v for i, c in enumerate(cams) for k, v in c.items()})
    show = []
    N = normals(X, F)
    for i in range(3):
        with torch.no_grad(): q, z = look(T(X), i)
        q, z = q.numpy(), z.numpy(); R_ = cams[i]['r']; nn = N@R_.T; c = a[:, cut[i]:cut[i+1]].copy(); g = c.copy(); use = F[np.isin(part[F[:, 0]], ['head', 'neck'])]; use = use[nn[use].mean(1)[:, 2] > 0]; use = use[np.argsort(z[use].mean(1)[:, 2])]
        for f_ in use: b = 60+170*max(0, float(nn[f_].mean(0)@[-.3, .4, .85])); cv2.fillConvexPoly(g, ((q[f_]-[cut[i], 0])*16).round().astype(np.int32), (b*.8, b*.88, b), cv2.LINE_AA, 4)
        show += [c, g]
    h = 700; cv2.imwrite('picture_face.png', np.hstack([x[:h] for x in show]))


def whole(NAME, how):
    """The face on the body, eyeballs behind the lids, and rest.npz as shape.py writes it."""
    import shutil
    W = dict(np.load(ROOT+NAME+'/person.npz', allow_pickle=True)); Z = np.load(ROOT+NAME+'/face_fit.npz'); D = dict(np.load(ROOT+how['like']+'/rest.npz', allow_pickle=True)); X, F, part = Z['X'].copy(), W['F'], W['part']; state = W['state'].astype(float); J = state[ON, :3]/100; tips = np.array([state[ix(v), :3]/100 for v in TIPS.values()]); caps = np.load('data/mhr_eyes.npz'); eyes = {k: D[k] for k in D if k.startswith('eye_')}
    from scipy.optimize import least_squares
    c = {}
    for s in 'lr':          # the ball touches the rims of both lids, a tear's film inside them
        ring = X[caps['loop_'+s]]; far = lambda q: np.linalg.norm(ring-q, axis=1)-.0123; iris = Z['marks'][0][473 if s == 'l' else 468]; cam = lambda q: (lambda z: np.array([Z['t0'][0]+z[0]*Z['s0']*Z['far']/(Z['far']-z[2]), Z['t0'][1]-z[1]*Z['s0']*Z['far']/(Z['far']-z[2])]))(Z['r0']@(q-Z['top']))
        c[s] = least_squares(lambda q: np.r_[far(q)*1000, (cam(q)-iris)/Z['s0']*1000*4], ring.mean(0)-[0, 0, .010]).x; print('lid', s, 'to the middle of the eyeball, mm: %.1f to %.1f (ball 12.1)' % tuple(1000*(far(c[s])[[far(c[s]).argmin(), far(c[s]).argmax()]]+.0123)))
    mid = (c['l']+c['r']*[-1, 1, 1])/2; c = {'l': mid, 'r': mid*[-1, 1, 1]}
    for s, n in (('l', 'LeftEye'), ('r', 'RightEye')):
        i = NAMES.index(n); eyes[f'eye_{s}/V'] = eyes[f'eye_{s}/V']-D['J'][i]+c[s]; J[i] = c[s]; near = np.where(np.linalg.norm(X-c[s], axis=1) < .03)[0]; d = X[near]-c[s]; r = np.linalg.norm(d, axis=1); k = (r < .01245) & (d[:, 2] > 0); X[near[k]] = c[s]+d[k]/r[k, None]*.01245
    # the rims of the lids lie on the ball, and the skin round about goes with them
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    move, hold = np.zeros_like(X), np.zeros(len(X)); skin_ = np.delete(F, np.r_[caps['cap_l'], caps['cap_r']], 0)
    for s in 'lr': i = caps['loop_'+s]; d = X[i]-c[s]; q = np.linalg.norm(d, axis=1); side = np.clip((np.abs(d[:, 0])-.008)/.005, 0, 1); move[i] = d/q[:, None]*(np.clip(q, .01245, .0129+.003*side)-q)[:, None]; hold[i] = 1e4; print('rim of the lid', s, 'moved by up to %.1f mm' % (1000*np.linalg.norm(move[i], axis=1).max()))
    near = np.min([np.linalg.norm(X-c[s], axis=1) for s in 'lr'], 0); hold[(near > .024) & (hold == 0)] = 1e4; A = adjacency(skin_, len(X)); G = sp.identity(len(X))-sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A; X = X+sl.splu((sp.diags(np.maximum(hold, 1e-9))+(G.T@G)).tocsc()).solve(hold[:, None]*move)
    for s in 'lr': d = X-c[s]; q = np.linalg.norm(d, axis=1); k = (q < .01245) & (d[:, 2] > 0); X[k] = c[s]+d[k]/q[k, None]*.01245
    low = X[:, 1].min(); X[:, 1] -= low; J[:, 1] -= low; tips[:, 1] -= low
    for k in eyes:
        if k.endswith('/V'): eyes[k][:, 1] -= low
    np.savez_compressed(ROOT+NAME+'/rest.npz', X=X, F=F, part=part, B=D['B'], J=J, names=NAMES, parents=PARENT, tips=tips, tip_names=list(TIPS), **eyes); np.savez(ROOT+NAME+'/wrap.npz', X=X, F=F, part=part, **{k: W[k] for k in ('state', 'rstate', 'pose', 'ex')}, idc=Z['idc']); shutil.copy(ROOT+how['like']+'/head_raw.npz', ROOT+NAME+'/head_raw.npz')
    print('eyes %.1f mm apart, %.3f m tall' % (1000*np.linalg.norm(c['l']-c['r']), np.ptp(X[:, 1])))


def skin(NAME, how):
    """The three pictures laid onto the head, each where it looks straight at it. What hair covers is taken from the other half of the face. Then on like a person that was mixed."""
    import mix; from bake import layout, fill; from embreex.rtcore_scene import EmbreeScene; from embreex.mesh_construction import TriangleMesh; import shutil
    S = 2048; a, cut, masks = panels(ROOT+f'pictures/{NAME}/face.png'); Z = np.load(ROOT+NAME+'/face_fit.npz'); X, top, far = Z['X'], Z['top'], float(Z['far']); W = np.load(ROOT+NAME+'/wrap.npz', allow_pickle=True); F, part = W['F'], W['part']; R = np.load(ROOT+NAME+'/head_raw.npz'); ab, ff = R['ab'], R['ff']; q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; u2 = (uv-ab[:2])/(ab[2:]-ab[:2])
    P, N, _, m = layout(X, normals(X, F), X, F[ff], u2, uf[ff], S); N = N/(np.linalg.norm(N, axis=2, keepdims=True)+1e-9); caps = np.load('data/mhr_eyes.npz'); scene = EmbreeScene(); solid = np.delete(F, np.r_[caps['cap_r'], caps['cap_l']], 0) if 'cap_r' in caps else F; TriangleMesh(scene, X[solid].astype(np.float32)); lum = a.astype(np.float32)@np.array([.11, .59, .3], np.float32); sums, weights, single = 0, 0, []
    for i in range(3):
        r, t, s = Z[f'r{i}'], Z[f't{i}'], float(Z[f's{i}']); z = (P-top)@r.T; k = far/(far-z[..., 2]); px = np.stack([t[0]+z[..., 0]*k*s, t[1]-z[..., 1]*k*s], 2).astype(np.float32); eye = top+np.array([0, 0, far])@r; to = eye-P; to /= np.linalg.norm(to, axis=2, keepdims=True); face = (to*N).sum(2); on = m & (face > .15); hit = np.zeros(m.shape, bool); hit[on] = scene.run((P[on]+N[on]*.0012).astype(np.float32), to[on].astype(np.float32)) >= 0
        # hair: dark, and hanging together with the crown
        dark = (lum < how.get('dark', 62)).astype(np.uint8); dark[:, :cut[i]] = 0; dark[:, cut[i+1]:] = 0; dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((3, 3))); l_, n_ = nd.label(dark); size = nd.sum(dark, l_, range(1, n_+1)); hair = l_ == 1+int(np.argmax(size)); hair = cv2.dilate(hair.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))); bad = (hair > 0) | ~masks[i]; ground = cv2.erode(1-bad.astype(np.uint8), np.ones((7, 7))); soft = cv2.GaussianBlur(ground.astype(np.float32), (0, 0), 3)*ground
        M = Z['marks'][0 if i == 0 else i]; level = M[[33, 263], 1].mean(); long = M[152, 1]-level; bad_ = np.zeros(a.shape[:2], bool); y_, x_ = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        if i < 2:          # strands of the fringe: thin, darker than the skin beside them. What lies behind them, towards the hair, goes too
            thin = cv2.morphologyEx(cv2.GaussianBlur(lum, (0, 0), 1), cv2.MORPH_CLOSE, np.ones((25, 25)))-cv2.GaussianBlur(lum, (0, 0), 1) > 14; left = how.get('fringe', 'left') == 'left'; inner, outer = (M[285 if left else 55, 0], M[33 if left else 263, 0])
            for y in range(0, int(level+long*.45)):
                end = inner-6 if y < level-long*.10 else outer-6; x = np.where(thin[y, cut[i]:cut[i+1]] | (hair[y, cut[i]:cut[i+1]] > 0))[0]+cut[i]; x = x[x < end] if left else x[x > 2*M[1, 0]-end]
                if len(x): bad_[y, cut[i]:x.max()+14] = left; bad_[y, x.min()-14:cut[i+1]] |= not left
        else: bad_ |= y_ < level+long*.12
        shirt = cv2.medianBlur(((a[..., 0].astype(np.float32) > a[..., 2]) & masks[i]).astype(np.uint8), 7); shirt[:int(M[152, 1])] = 0; row = np.where(shirt[:, cut[i]:cut[i+1]].sum(1) > 15)[0]; bad_ |= y_ > (row.min()-10 if len(row) else 1e9)
        soft = soft*(1-cv2.GaussianBlur(bad_.astype(np.float32), (0, 0), 4))*~bad_
        blue = a[..., 0].astype(np.float32) > a[..., 2]; soft *= 1-cv2.dilate((cv2.medianBlur(blue.astype(np.uint8), 7)*(np.arange(a.shape[0])[:, None] > float(Z['t0'][1]))).astype(np.uint8), np.ones((15, 15)))          # the shirt
        C = cv2.remap(a, px[..., 0], px[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)[..., ::-1]; w = cv2.remap(soft, px[..., 0], px[..., 1], cv2.INTER_LINEAR)*on*~hit*np.clip((face-.2)/.6, 0, 1)**2; w = cv2.GaussianBlur(cv2.erode(w.astype(np.float32), np.ones((5, 5))), (0, 0), 3)*(w > 0); single.append((C, w))
    # one light for all: the broad tone of the second and third picture goes to that of the first where both see
    C0, w0 = single[0]; out = [(C0, w0*2.5)]
    for C, w in single[1:]: both = np.minimum(w0, w); d = np.log((C0+4)/(C+4)); g = fill(d, np.clip(both*3, 0, 1)*(both > .05)); g = cv2.GaussianBlur(g.astype(np.float32), (0, 0), S/24); out.append((C*np.exp(g), w))
    full = sum(C*(w**2)[..., None] for C, w in out)/np.maximum(sum(w**2 for C, w in out), 1e-6)[..., None]; w = np.clip(np.max([w for C, w in out], 0)*2, 0, 1); C2, w2 = full[:, ::-1], w[:, ::-1]*.9; own = np.clip(w*1.6, 0, 1); K = full*own[..., None]+C2*((1-own)*np.clip(w2*1.6, 0, 1))[..., None]; k = own+(1-own)*np.clip(w2*1.6, 0, 1); K = fill(K/np.maximum(k, 1e-3)[..., None], k*(k > .1)); print('seen: %.0f %% of the head, with the other half %.0f %%' % (100*(w > .5)[m].mean(), 100*(k > .5)[m].mean()))
    src = ROOT+NAME+'_photo/'; os.makedirs(src+'out', exist_ok=True); Image.fromarray(np.clip(K, 0, 255).round().astype(np.uint8)).resize((4096, 4096), Image.LANCZOS).save(src+'out/head_albedo.png')
    for n in ('head_normal', 'head_surface'): shutil.copy(ROOT+how['like']+f'/out/{n}.png', src+f'out/{n}.png')
    Image.fromarray((np.clip(k, 0, 1)*255).astype(np.uint8)).resize((900, 900)).save('picture_seen.png'); me = NAME+'_photo'; mix.skin(NAME, {'tone': {me: 1.}, 'detail': {'all': {me: 1.}, 'crown': {how['scalp']: 1.}, 'ears': {how['scalp']: 1.}}, 'scalp': how['scalp'], 'eyes': how['eyes'], 'body': how['body'], 'even': how.get('even', 0.)}); mix.look(NAME)


if __name__ == '__main__':
    NAME = sys.argv[1]; HOW = settings(NAME)['picture']
    for step in sys.argv[2:] or ['body', 'head', 'whole', 'skin']: print('==', step); globals()[step](NAME, HOW)
