"""A person out of pictures of them from the front, the side and the back: python picture.py NAME [body ...]

The pictures are $ATUM_HUMANS/pictures/NAME/suit.png (three views in one row, in tight
clothes, arms off the body, on a plain ground) and face.png (front, three quarters, side).
NAME.json says under "picture": stature in metres, `like` a person to start from.

body    the body model's shape, lengths and posture, until its outline lies on
        the three outlines. Both halves are kept alike.

Writes NAME/person.npz and rest.npz like shape.py.

Later settings under "picture", none of which changes anybody who does not have it: `ear` is found if it is not given (hairmask.ear). `mole` is a box in
the front picture whose dark spot stays on its own side, as `scar` keeps a pale line. `clean` 1 lays both halves of the face in one light, takes single
hairs off the skin and keeps straps off the shoulders: use it for everybody new. `roots` is how dark the skin under hair is painted (.86, less for fair
hair). `tight` is for hair that is tied back: whatever stands further off the skull than that many metres is a tail, which combed.py makes, and `tie` the
band round it if it cannot be found. Glasses come off first, with unworn.py.
"""
import sys
from scan import *
import torch, cv2
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from mhr import MHR
from rig import *
from ear import slid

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


def hanging(a, masks, low=.155):
    """Hair that hangs over neck and back in the pictures of the whole body, view by view, or None where it ends at the nape: its outline is not the body's, and its colour not the skin's. `low` in shares of the height."""
    import hairmask; out = []
    for m in masks:
        y, x = np.where(m); h = np.ptp(y); top = y.min(); y0, y1 = max(top-10, 0), int(top+.34*h); xs = x[y < top+.13*h]; c, w = int((xs.min()+xs.max())/2), int(.17*h); x0 = max(c-w, 0); q = hairmask.hair(a[y0:y1, x0:c+w, ::-1]*255) > .5; full = np.zeros(m.shape, bool); full[y0:y1, x0:x0+q.shape[1]] = q
        out.append(full if (full.sum(1) > 2).nonzero()[0].max() > top+low*h else None)
    return out


def face_in(a, mask):
    """Where the face is in a small picture of a whole person from the front: the 478 marks in its pixels, or None."""
    y, x = np.where(mask); y0, h = y.min(), np.ptp(y); y1 = int(y0+h*.17); c, w = int(np.median(x[y < y1])), int(h*.10); x0, y0 = max(c-w, 0), max(y0-10, 0); q = cv2.resize((a[y0:y1, x0:c+w]*255).astype(np.uint8), None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)
    m = landmarks(np.hstack([q]*3), [0, q.shape[1], 2*q.shape[1], 3*q.shape[1]])[0]; return None if m is None else m/5+[x0, y0]


def profile_of(mask, eyes, chin):
    """Nose and chin of a mask seen from the side, facing to the right: (x, y) of what stands out furthest between eyes and mouth, and of the chin. Hair never lies there. `eyes` and
    `chin` are the rows they lie in."""
    out = []; e = lambda y: (lambda k: k.max() if len(k) else -1)(np.flatnonzero(mask[y])); tall = chin-eyes
    for lo, hi in ((.18, .62), (.86, 1.0)): rows = np.arange(int(eyes+lo*tall), int(eyes+hi*tall)+1); x = np.array([e(y) for y in rows]); k = np.flatnonzero(x >= x.max()-.5); out.append([float(x.max()), float(rows[k].mean())])
    return np.array(out)


MARKS = [33, 263, 4, 152, 199]          # outer corners of the eyes, tip of the nose, under the chin, and before it: what a profile shows furthest out is a centimetre from where a chin ends below
FROM = ([0, 1, 2, 3], [2, 4])          # which of them the front shows, and which the side


def marks_on(F, which=MARKS):
    """Where marks of a face lie on anybody's body: triangles and shares."""
    from fit import nearest
    q = np.load(ROOT+'base/mhr_marks.npz'); ok = np.where(q['ok'])[0]; row = [int(np.flatnonzero(ok == k)[0]) for k in which]; _, f, w, _ = nearest(q['point'][row], np.load(ROOT+'base/body.npz', allow_pickle=True)['P'].astype(float), F); return F[f], np.asarray(w)


def face_seen(a, masks):
    """Those marks in a picture of the whole body, pixels: what `FROM` says for the front and for the side. None where no face is found."""
    f = face_in(a, masks[0])
    if f is None: return None
    foot = [np.where(q)[0].max() for q in masks]; e, c = f[[33, 263], 1].mean(), f[152, 1]; return f[MARKS][FROM[0]], profile_of(masks[1], e-foot[0]+foot[1], c-foot[0]+foot[1])


def turned(q, v):
    """Points turned by a quaternion x, y, z, w, in torch."""
    u = q[:3].expand_as(v); t = 2*torch.linalg.cross(u, v); return v+q[3]*t+torch.linalg.cross(u, t)


def body(NAME, how, picture='suit', known=False, own=False):
    """`known`: the body is there already, find only how it stands in this picture, and give back the posed points and the cameras. `own`: a face has been made for it: stand it with that one."""
    a, masks = cutouts(ROOT+f'pictures/{NAME}/{picture}.png'); like = dict(np.load(ROOT+(NAME if known else how.get('like', 'base_'+how.get('moves', 'f')))+'/person.npz', allow_pickle=True)); like['pose'] = like['posture'] if known else like['pose']; F, part = like['F'].astype(np.int64), like['part']; m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); PN = MHR_PARAMETERS; at = {n: i for i, n in enumerate(PN)}
    from tape import Survey
    long = T([any(k in n for k in ('scale', 'length', 'width')) for n in PN]); other = {'l_': 'r_', 'r_': 'l_', 'scale_l_': 'scale_r_', 'scale_r_': 'scale_l_'}; twin = [next((at[b+n[len(a):]] for a, b in other.items() if n.startswith(a) and b+n[len(a):] in at), i) for i, n in enumerate(PN)]; centre = torch.as_tensor([i for i, n in enumerate(MHR_NAMES) if n.startswith('c_')])
    lines = [outline(q) for q in masks]; feet = max(l[:, 1].max() for l, _ in lines); high = min(l[:, 1].min() for l, _ in lines); skull = how.get('hair', .035); scale = (feet-high)/(how['stature']+skull); print('one metre is %.0f pixels, the hair stands %.0f mm over the skull (said, not measured)' % (scale, skull*1000))
    cut = [l[:, 1] > high+(feet-high)*.135 for l, _ in lines]; loose = hanging(a, masks); cut = [c if h is None else c & (nd.distance_transform_edt(~h)[tuple(np.clip(l.round().astype(int).T[::-1], 0, np.array(h.shape)[:, None]-1))] > 9) for (l, _), c, h in zip(lines, cut, loose)]; print('hair hangs over the body in', [VIEWS[i] for i in range(3) if loose[i] is not None]); want = [(l[c], n[c]) for (l, n), c in zip(lines, cut)]          # hair says nothing about a skull
    idc0 = T(like['idc']); idc, pose = idc0.clone().requires_grad_(True), T(like['pose']).clone().requires_grad_(True); start = T(like['pose']); mid = [np.mean([l[c][:, 0].min(), l[c][:, 0].max()]) for (l, n), c in zip(lines, cut)]; shift = torch.tensor([[x, feet] for x in mid], dtype=torch.float32, requires_grad=True); size = torch.tensor([scale], dtype=torch.float32, requires_grad=True); eye = torch.tensor([how.get('eye', 1.0)]); far = torch.tensor([6.0], requires_grad=True); on = torch.as_tensor(ON); turn = torch.zeros(3, 3, requires_grad=True)
    arms = [i for i, n in enumerate(PN) if any(k in n for k in ('uparm', 'lowarm', 'wrist', 'clavicle', 'upleg', 'lowleg', 'foot', 'spine', 'neck', 'root', 'ball', 'head', 'talocrural', 'subtalar'))]; free = np.zeros(204); free[arms] = 1; free = T(free)
    seen_ = face_seen(a, masks) if how.get('face', 6.) else None; at_face = own_ = None
    if seen_ is not None:          # where the head is: hair hides its outline, and a body fitted without it bowed its head and got a long back and a short neck
        tri_, w_ = marks_on(F); at_face = [T(q) for q in seen_]
        if (known or own) and os.path.exists(ROOT+NAME+'/face_fit.npz'):          # the face they have reaches otherwise from the joint it turns on than the model's: it is this one that has to be where the picture has it
            Z_, W_ = np.load(ROOT+NAME+'/face_fit.npz'), np.load(ROOT+NAME+'/person.npz', allow_pickle=True); at_ = W_['rstate'][ON[NAMES.index('Head')]].astype(float); back_ = T(at_[3:7]*[-1, -1, -1, 1]); own_ = turned(back_, T((Z_['X'][tri_]*w_[..., None]).sum(1)-at_[:3]/100))
        tri_, w_ = torch.as_tensor(tri_), T(w_)[..., None]; print('the face is in the picture: eyes %.1f and chin %.1f %% of the way up; stood with %s' % (*[100*(np.where(masks[0])[0].max()-y)/(np.where(masks[0])[0].max()-high) for y in (seen_[0][:2, 1].mean(), seen_[0][3, 1])], 'their own face' if own_ is not None else 'the face of the model'))
    def face_of(p): h = stand.head; return h+turned(stand.nod, own_) if own_ is not None else h+((p[tri_]*w_).sum(1)-h)*how.get('head', 1.)
    def off_face(p): q = face_of(p); return sum(torch.nn.functional.huber_loss(look(q[k], i), at_face[i], delta=8., reduction='none').mean() for i, k in enumerate(FROM))
    def stand():
        q = pose*(long+free*(1-long)); q = (q+q[:, twin])/2; p, j = m(idc, q, torch.zeros(1, 72), False); stand.nod = j[0, ON[NAMES.index('Head')], 3:7]; p, j = p[0]/100, j[0, :, :3]/100; low = p[:, 1].min(); stand.head = j[ON[NAMES.index('Head')]]-torch.stack([low*0, low, low*0]); return p-torch.stack([low*0, low, low*0]), q, j[centre, 0]
    def look(p, i):
        X = {'front': p[:, 0], 'back': -p[:, 0], 'side': p[:, 2]}[VIEWS[i]]; Z = {'front': p[:, 2], 'back': -p[:, 2], 'side': -p[:, 0]}[VIEWS[i]]; k = far/(far-Z); return torch.stack([shift[i, 0]+X*k*size, shift[i, 1]-((p[:, 1]-eye)*k+eye)*size], 1)
    keep = ~np.isin(part, ['head']); body_ = np.where(keep)[0]; H, W = masks[0].shape
    def rim(q):
        r = np.zeros((H, W), np.uint8); cv2.setNumThreads(2)
        for t in q[F].round().astype(np.int32): cv2.fillConvexPoly(r, t, 1)
        l, n = outline(r > 0, 1); d, k = cKDTree(q).query(l); u, w = np.unique(k, return_index=True); ok = keep[u] & (d[w] < 3); return u[ok], n[w[ok]], r > 0
    goal, tapes = {}, {}
    if how.get('sheet') and not known:          # a sheet of design targets: pictures say how he is made, the sheet how large
        import targets; goal = {**targets.wanted(how), **how.get('aim', {})}; goal = {**({'shoulder_joints_cm': goal['shoulder_cm']-2.} if 'shoulder_cm' in goal else {}), **goal};          # the joints lie a centimetre inside the bone that a tailor feels: left free, a broad back made up the chest of a woman without one
                 # `aim`: what to ask for so that it comes out right after the face has been fitted
        hj, big_ = ON[NAMES.index('Head')], how.get('head', 1.); crown_ = int(like['P'][:, 1].argmax()); sole_ = torch.as_tensor(np.where((part == 'foot') & (like['P'][:, 0] > 0))[0]); slack = {'chest_cm': 1, 'rib_cm': 1, 'waist_cm': 1, 'hip_cm': 1, 'thigh_cm': 1, 'calf_cm': 1, 'ankle_cm': 1, 'neck_cm': .4, 'biceps_cm': 1, 'wrist_cm': .5, 'forearm_cm': 1}; slack = {k: v for k, v in slack.items() if k in goal}
        def rest_(): q = pose*long; q = (q+q[:, twin])/2; p, j = m(idc, q, torch.zeros(1, 72), False); p, j = p[0]/100, j[0, :, :3]/100; low = p[:, 1].min(); d = torch.stack([low*0, low, low*0]); return p-d, j-d
        def off_sheet():
            p, j = rest_(); far_ = lambda *n: sum((j[ON[NAMES.index(a)]]-j[ON[NAMES.index(b)]]).norm() for a, b in zip(n, n[1:])); L = sum(((targets.tape.girth(p, tapes[k])*100-goal[k])/v)**2 for k, v in slack.items())*how.get('sheet_weight', .3)/how.get('lengths', 1.5); high_ = j[hj, 1]+(p[crown_, 1]-j[hj, 1])*big_; finger = far_('LeftHand', 'LeftMiddleProximal', 'LeftMiddleIntermediate', 'LeftMiddleDistal')+(j[ON[NAMES.index('LeftMiddleDistal')]]-j[ix(TIPS['LeftMiddle'])]).norm(); z_ = p[sole_, 2]; L = L+((p[tapes['fork'], 1]*100-goal['inseam_cm'])/1.)**2+((finger*100-goal['hand_cm'])/.5)**2+(((z_.max()-z_.min())*100-goal['foot_cm'])/.5)**2; L = L+((far_('LeftUpperArm', 'RightUpperArm')*100-goal['shoulder_joints_cm'])/.5)**2 if 'shoulder_joints_cm' in goal else L; return L+((high_*100-goal['height_cm']-100*how.get('crown', 0))/.3)**2+((far_('LeftUpperArm', 'LeftLowerArm', 'LeftHand')*100+1.5-goal['arm_cm'])/1.)**2
    sure = 1.+how.get('sure', 400.)*((torch.arange(45) == 1) | (torch.arange(45) == 2))          # whether a man's or a woman's body: said, see neutral.py, and no outline changes it
    steps = 200 if known else how.get('steps', 420); o = torch.optim.Adam([{'params': [idc], 'lr': 0. if known else .04}, {'params': [pose], 'lr': .008}, {'params': [shift], 'lr': 1.}, {'params': [size], 'lr': .3}, {'params': [far], 'lr': .05}]); down = torch.optim.lr_scheduler.CosineAnnealingLR(o, steps, 1e-3)
    for k in range(steps+1):
        p, q, spine = stand(); s = [look(p, i) for i in range(3)]
        if goal and k % 60 == 0:
            with torch.no_grad(): p_, j_ = rest_(); tapes = targets.lines(p_.numpy().astype(float), F, part, j_[ON].numpy().astype(float))[0]; tapes['fork'] = targets.fork()
        if k % 10 == 0:
            R = [rim(x.detach().numpy()) for x in s]
            if k % 140 == 0 or k == steps: print(k, 'mean distance of the outlines, mm:', ', '.join('%s %.1f' % (VIEWS[i], 1000/float(size)*np.mean(cKDTree(s[i].detach().numpy()[R[i][0]]).query(want[i][0])[0])) for i in range(3)), flush=True)
        if k == steps: break
        L = 0
        for i in range(3):
            say = float(how.get('views', (1, 1, 1))[i]); u, n, _ = R[i]; v = s[i][torch.as_tensor(u)]; c, cn = want[i]; vv = v.detach().numpy(); f = lambda x, nx: np.c_[x, nx*25]          # near, and facing the same way
            d, j = cKDTree(f(vv, n)).query(f(c, cn)); g = np.clip(1.5-d/60, 0, 1); e = ((v[torch.as_tensor(j)]-T(c))*T(cn)).sum(1); L = L+say*(T(g)*torch.nn.functional.huber_loss(e, torch.zeros_like(e), reduction='none', delta=8.)).mean()
            d, j = cKDTree(f(c, cn)).query(f(vv, n)); g = np.clip(1.5-d/60, 0, 1)*(vv[:, 1] > high+(feet-high)*.135); e = ((v-T(c[j]))*T(cn[j])).sum(1); L = L+say*(T(g)*torch.nn.functional.huber_loss(e, torch.zeros_like(e), reduction='none', delta=8.)).mean()
        if at_face is not None: L = L+how.get('face', 6.)*off_face(p)
        # how long somebody is the sheet knows best, how round they are the pictures
        L = L+how.get('hold', .3)*((idc-idc0)**2*sure).sum()+4e4*(spine**2).sum()+(1e4 if known else how.get('stiff', 2.))*(((pose-start)*long)**2).sum()+.6*((pose*free*(1-long))**2).sum()+(30 if goal else 500)*((size/scale-1)**2).sum()+.2*((far-6)**2).sum()+(how.get('lengths', 1.5)*off_sheet() if goal else 0); o.zero_grad(); L.backward(); o.step(); down.step()
    with torch.no_grad(): p, q, _ = stand(); s = [look(p, i).numpy() for i in range(3)]
    if at_face is not None:
        with torch.no_grad(): far_ = [1000/float(size)*float((look(face_of(p)[k], i)-at_face[i]).norm(dim=1).mean()) for i, k in enumerate(FROM)]
        print('the face is off by, mm: front %.1f, side %.1f' % tuple(far_))
    apart = [1000/float(size)*float(np.mean(cKDTree(s[i][R[i][0]]).query(want[i][0])[0])) for i in range(3)]
    if max(apart) > 22: raise SystemExit('the body is still %.0f mm off its picture: nothing was fitted' % max(apart))
    print('camera %.1f m away, stature with that skull %.3f m' % (float(far), float(p[:, 1].max()))); print('shape numbers', idc.detach().numpy()[0, :20].round(2).tolist())
    show = []
    for i in range(3):
        c = (a*255).astype(np.uint8).copy(); r = rim(s[i])[2]; e = r ^ nd.binary_erosion(r, iterations=1); c[e] = (0, 0, 255); y, x = np.where(masks[i]); show.append(cv2.resize(c[y.min()-5:y.max()+5, int((x.min()+x.max())/2)-230:int((x.min()+x.max())/2)+230], None, fx=1.6, fy=1.6))
    h = min(x.shape[0] for x in show); cv2.imwrite('picture_body.png', np.hstack([x[:h] for x in show]))
    import figure
    if known: return p.numpy().astype(float)+figure.of(NAME), a, masks, [dict(shift=shift[i].detach().numpy(), size=float(size), far=float(far), eye=float(eye)) for i in range(3)]
    P = (q*long).detach().numpy(); I = idc.detach().numpy(); state = lambda P_: m(T(I), T(P_), torch.zeros(1, 72), False)
    with torch.no_grad(): rest, st = state(P); posed, ps = state(q.detach().numpy())
    os.makedirs(ROOT+NAME+'/out', exist_ok=True); np.savez(ROOT+NAME+'/person.npz', P=rest[0].numpy()/100, F=like['F'], part=part, pose=P, posture=q.detach().numpy(), idc=I, ex=np.zeros((1, 72), np.float32), state=st[0].numpy(), rstate=st[0].numpy(), rest=rest[0].numpy()/100, size=like['size'], neck=like['neck'], metre=float(size))


# --- head --------------------------------------------------------------------
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


JAW = [361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132]          # the lower half of the outline: from the front it is the jaw, and nothing else says how broad that is
LIDS = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246, 263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388, 466]


def panels(path, bare=True):
    """The three pictures of the face, where each begins in the file, and who is in it. `bare`: without glasses, if unworn.py has taken them off."""
    without = ROOT+os.path.basename(os.path.dirname(path))+('/face_skin.png' if bare == 'skin' else '/face_bare.png'); path = without if bare and os.path.exists(without) else path
    a = cv2.imread(path); W = a.shape[1]; _, m = cutouts(path); size = [int(q.sum()) for q in m]
    if len(m) == 3 and min(size) > .3*max(size): at = [(np.where(q.any(0))[0][0], np.where(q.any(0))[0][-1]) for q in m]; return a, [0]+[(at[i][1]+at[i+1][0])//2 for i in range(2)]+[W], m
    cut, m = [0, W//3, 2*W//3, W], []          # the wall changes its shade from one picture to the next: thirds, each before its own wall
    for i in range(3): q = np.zeros(a.shape[:2], bool); q[:, cut[i]+3:cut[i+1]-3] = before_wall(a[:, cut[i]+3:cut[i+1]-3]); m.append(q)
    return a, cut, m


def before_wall(q):
    """Who stands before a plain wall that may be lighter at one end: a smooth wall is laid through the edges of the picture and what differs from it is kept."""
    lab = cv2.cvtColor(q.astype(np.float32)/255, cv2.COLOR_BGR2LAB); h, w = q.shape[:2]; y, x = np.mgrid[0:h, 0:w]/float(max(h, w)); at = np.zeros((h, w), bool); at[4:14] = True; at[4:h*2//5, 4:14] = True; at[4:h*2//5, -14:-4] = True; terms = np.stack([np.ones_like(x), x, y, x*y, x*x], -1)
    import hairmask; who = hairmask.classes(q[..., ::-1])[..., hairmask.GROUND] < .5; reach = max(h//50, 5); round_ = lambda k: cv2.dilate(who.astype(np.uint8), np.ones((k, k))) > 0          # roughly who, from a model; exactly where, from the wall
    keep = ~round_(3*reach); keep[:4] = keep[:, :4] = keep[:, -4:] = False; keep = keep if keep.mean() > .05 else at
    for _ in range(4): c = np.linalg.lstsq(terms[keep][::7], lab[keep][::7], rcond=None)[0]; off = np.linalg.norm((lab-terms@c)*[.7, 1.4, 1.4], axis=2); keep = keep & (off < max(3., 2.5*np.median(off[keep])))
    m = nd.binary_opening((off > 7) & round_(reach), iterations=2); l, n = nd.label(m); m = l == 1+int(np.argmax(nd.sum(m, l, range(1, n+1)))); return nd.binary_fill_holes(np.pad(m, ((0, 1), (0, 0)), constant_values=True))[:-1]


def landmarks(a, cut):
    """The 478 points of MediaPipe in each picture where it finds a face, in pixels of the whole file."""
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    D = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions('data/face.task'), num_faces=1, min_face_detection_confidence=.2, min_face_presence_confidence=.2)); out = []
    for i in range(3):
        q = cv2.cvtColor(a[:, cut[i]:cut[i+1]], cv2.COLOR_BGR2RGB).copy(); r = D.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=q)); out.append(np.array([[p.x*q.shape[1]+cut[i], p.y*q.shape[0]] for p in r.face_landmarks[0]]) if r.face_landmarks else None)
    return out


def face_scale(NAME, W, big):
    """Pixels to a metre in the picture of the face: all its points laid on those of the small faces in the pictures of the whole body, whose scale is known from his height."""
    out = []
    for name in ('suit', 'swim'):          # barefoot in both
        p = ROOT+f'pictures/{NAME}/{name}.png'
        if 'metre' not in W or not os.path.exists(p): continue
        a, masks = cutouts(p); y, x = np.where(masks[0]); h = np.ptp(y); y0, y1 = y.min(), int(y.min()+h*.16); c = int(np.median(x[y < y1])); w = int(h*.09); q = cv2.resize((a[max(y0-10, 0):y1, c-w:c+w]*255).astype(np.uint8), None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC); m = landmarks(np.hstack([q]*3), [0, q.shape[1], 2*q.shape[1], 3*q.shape[1]])[0]
        if m is None: continue
        u, v = big-big.mean(0), m/5-(m/5).mean(0); k = np.linalg.svd(v.T@u)[1].sum()/(u**2).sum(); out.append(float(W['metre'])*(h/np.ptp(np.where(cutouts(ROOT+f'pictures/{NAME}/suit.png')[1][0])[0]))/k)
    print('one metre in the picture of the face, by each picture of the body:', np.round(out)); return float(np.median(out)) if out else None


def hair_beside(a, cut, i, points, who, marks, wide, near=9):
    """Which points of an outline lie on hair in picture i of the face: hair before a cheek has an outline too, and says nothing about the cheek. `who` is in the picture, `marks` the points of the face, `wide` pixels to a metre."""
    import hairmask
    img = a[:, cut[i]:cut[i+1], ::-1].astype(np.float32); P = hairmask.classes(img); h = np.zeros(a.shape[:2], np.uint8); h[:, cut[i]:cut[i+1]] = hairmask.hair(img, P) > .5; skin_ = np.zeros(a.shape[:2], np.uint8); skin_[:, cut[i]:cut[i+1]] = P[..., hairmask.FACE]+P[..., hairmask.BODY] > .5; skin_ = cv2.dilate(skin_, np.ones((7, 7), np.uint8)); h = cv2.dilate(h, np.ones((near, near), np.uint8)); x, y = points.round().astype(int).T; body = who.astype(np.uint8); body = cv2.dilate(cv2.morphologyEx(body, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))), np.ones((5, 5), np.uint8))          # and a single strand is nobody's cheek
    far = cKDTree(marks[:468]).query(points)[0] > .006*wide          # nor is anything far from where the finder of faces sees one
    x, y = x.clip(0, h.shape[1]-1), y.clip(0, h.shape[0]-1); return (h[y, x] > 0) | (body[y, x] == 0) | (skin_[y, x] == 0) | far


def rodrigues(r):
    a = torch.sqrt((r*r).sum()+1e-12); k = r/a; z = torch.zeros(()); K = torch.stack([torch.stack([z, -k[2], k[1]]), torch.stack([k[2], z, -k[0]]), torch.stack([-k[1], k[0], z])]); return torch.eye(3)+torch.sin(a)*K+(1-torch.cos(a))*(K@K)


def hanging_under(q, jaw):
    """How far points of a picture (y down) lie below the line of a jaw, given by marks from ear to ear. Beside it nothing counts."""
    o = np.argsort(jaw[:, 0]); own = hasattr(q, 'detach'); y = np.interp(q[:, 0].detach().numpy() if own else q[:, 0], jaw[o, 0], jaw[o, 1], left=1e9, right=1e9); return q[:, 1]-(torch.as_tensor(y, dtype=q.dtype) if own else y)


def eased(rgb, P, m, corners, much=.7, far=.013):
    """The shadow beside the corners of a mouth taken back: the engine darkens the fold there itself, and with the picture's own shadow under it the mouth ran on into
    the cheek. `P` the place of every pixel, `corners` x and y of both. Only what lies outside the lips, and only as far as the skin round about is light."""
    out = rgb.astype(np.float32).copy(); lum = np.array([.3, .59, .11], np.float32)
    for x, y in corners:
        d = np.hypot(P[..., 0]-x, (P[..., 1]-y)*1.3); near = m & (d < 2*far) & (P[..., 2] > 0)
        if not near.any(): continue
        i, j = np.where(near); box = (slice(i.min(), i.max()+1), slice(j.min(), j.max()+1)); q, on, p_, dd = out[box], near[box].astype(np.float32), P[box], d[box]; Y = q@lum; pink = (q[..., 0]-q[..., 1]) > np.median((q[..., 0]-q[..., 1])[on > 0])+14; ring = on*(dd > .75*far)*~pink
        if ring.sum() < 50: continue
        level = np.median(Y[ring > 0]); beyond = np.clip(((p_[..., 0]-x)*np.sign(x-P[m][:, 0].mean())+.001)/.002, 0, 1); w = much*on*beyond*np.clip(1.6-1.6*dd/far, 0, 1)*~pink; k = np.clip(level*.96/np.maximum(Y, 1), 1, 2.2); w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 4); q *= (1+(k-1)*w)[..., None]
    return out


def strands_on(rgb, P, m, brows):
    """How much of a forehead dark, thin and long marks take up, in hundredths."""
    n = max(min(m.shape)//1024, 1); q, p, on = rgb[::n, ::n].astype(np.float32), P[::n, ::n], m[::n, ::n].astype(bool); y = p[..., 1]-brows; on = on & (y > .008) & (y < .055) & (np.abs(p[..., 0]) < .045) & (p[..., 2] > 0)
    if on.sum() < 500: return 0.
    mm = .001/max(float(np.median(np.linalg.norm(np.diff(p, axis=1), axis=2)[on[:, 1:] & on[:, :-1]])), 1e-7); Y = cv2.GaussianBlur(q@np.array([.3, .59, .11], np.float32), (0, 0), max(.15*mm, .6)); r = max(int(1.7*mm), 1); hat = (cv2.morphologyEx(Y, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)))-Y)/np.maximum(Y, 1)
    k, lab, st, _ = cv2.connectedComponentsWithStats(((hat > .08) & on).astype(np.uint8), connectivity=8); long_ = np.hypot(st[:, cv2.CC_STAT_WIDTH], st[:, cv2.CC_STAT_HEIGHT]) > 4*mm; long_[0] = False; return 100*float((long_[lab] & on).sum()/on.sum())


def neck_and_behind(P, N, m, eyes, chin, ear, ear_size=(.040, .024)):
    """0 to 1: the underside of a jaw, the neck, and the cheek behind the face as far up as the eyes, but not an ear. Heights in metres; `ear`: height and depth of its middle."""
    s = lambda q: (lambda t: t*t*(3-2*t))(np.clip(q, 0, 1)); y = P[..., 1]; round_ = np.abs(np.arctan2(P[..., 0], P[..., 2]-ear[1]+.004)); e = ((y-ear[0])/ear_size[0])**2+((P[..., 2]-ear[1])/ear_size[1])**2
    front = float(P[..., 2][m & (np.abs(y-chin-.004) < .004)].max()); back = s((front-.022-P[..., 2])/.02); w = np.maximum.reduce([s((chin+.004-y)/.014), np.maximum(s((-N[..., 1]-.25)/.3)*s((eyes-.060-y)/.02), s((chin+.034-y)/.02))*back, s((round_-1.05)/.35)*s((eyes-.006-y)/.02)]); return (w*np.where((np.abs(P[..., 0]) > .058) & (y > chin), s((e-1)/.5), 1)*m).astype(np.float32)


def shade_on(rgb, w):
    """How uneven the broad tone of a neck is, in hundredths of it: a tenth of it is darker and a tenth lighter by this much."""
    n = max(w.shape[0]//512, 1); q, v = cv2.blur(rgb.astype(np.float32), (4*n+1, 4*n+1))[::n, ::n]@np.array([.3, .59, .11], np.float32), cv2.erode(w[::n, ::n], np.ones((9, 9))) > .9
    return 100*float(np.subtract(*np.quantile(q[v], [.9, .1]))/2/np.median(q[v])) if v.sum() > 200 else float('nan')


def one_light(rgb, P, w, keep=.18, wide=.011):
    """Neck and jaw without the shade and the loose hair that lay on them in the pictures: painted into skin they stay where they are when the light goes round. The broad tone
    becomes one, of which `keep` stays as it was; pores and small spots stay."""
    S = w.shape[0]; n = max(S//1024, 1); q, v = rgb[::n, ::n].astype(np.float32), w[::n, ::n]; on = P[::n, ::n, 1] != 0; mm = np.linalg.norm(np.diff(P[::n, ::n], axis=1), axis=2)[on[:, 1:] & on[:, :-1]]; r = wide/max(float(np.median(mm)), 1e-6); Y = q@np.array([.3, .59, .11], np.float32); k = v > .6
    if k.sum() < 500: return rgb
    lo, hi = np.quantile(Y[k], [.68, .92]); tone = np.median(q[k & (Y >= lo) & (Y <= hi)], 0); mask = (Y > 1).astype(np.float32); soft = cv2.GaussianBlur(q*mask[..., None], (0, 0), r)/np.maximum(cv2.GaussianBlur(mask, (0, 0), r), 1e-3)[..., None]
    goal = np.exp(keep*np.log(np.maximum(soft, 1))+(1-keep)*np.log(tone)).astype(np.float32); out = rgb.astype(np.float32).copy(); near = max(.0016/wide*r*n, 1)
    for c in range(3):          # one colour at a time: four of these pictures at once are gigabytes
        x = rgb[..., c].astype(np.float32); fine = np.clip(x/np.maximum(cv2.GaussianBlur(x, (0, 0), near), 1), .93, 1.05); out[..., c] += w*(cv2.resize(goal[..., c], (w.shape[1], S), interpolation=cv2.INTER_CUBIC)*fine-x)
    return out


def plain_forehead(rgb, P, m, brows, pitch=None, corner=.0475):
    """A forehead and temples without what a fringe left on them. Strands are thin and long: they are filled from the skin right beside them, and freckles and moles, which are
    not long, stay. Patches of another light, where the skin came from another picture, are eased towards the skin round about. `P` the place of every pixel, `brows` the
    height of their upper edge, `corner` how far out the outer corner of an eye is, metres."""
    n = 4 if min(m.shape) > 3000 else 2 if min(m.shape) > 1500 else 1; q, p, on = rgb[::n, ::n].astype(np.float32), P[::n, ::n], m[::n, ::n].astype(bool); x, y = np.abs(p[..., 0]), p[..., 1]-brows
    on = on & (((y > .006) & (y < .085) & (x < .066)) | ((x > .057) & (x < .085) & (y > -.055) & (y < .085)) | ((x > corner+.0015) & (x < .070) & (y > -.060) & (y < -.024)) | ((x < .0095) & (y > -.030) & (y < .007))) & (p[..., 2] > np.quantile(p[..., 2][on], .9)-.085)
    if on.sum() < 500: return rgb
    pitch = pitch or float(np.median(np.linalg.norm(np.diff(p, axis=1), axis=2)[on[:, 1:] & on[:, :-1]])); mm = .001/max(pitch, 1e-7); blur = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), max(s*mm, .6)); lum = np.array([.3, .59, .11], np.float32); f = on.astype(np.float32); Y = blur(q@lum, .15); r = max(int(1.7*mm), 1); disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
    thin = np.maximum(cv2.morphologyEx(Y, cv2.MORPH_CLOSE, disc)-Y, Y-cv2.morphologyEx(Y, cv2.MORPH_OPEN, disc))/np.maximum(Y, 1); mark = ((thin > .055) & on).astype(np.uint8); k, lab, stat, _ = cv2.connectedComponentsWithStats(mark, connectivity=8); long_ = np.hypot(stat[:, cv2.CC_STAT_WIDTH], stat[:, cv2.CC_STAT_HEIGHT]) > 3.2*mm; long_[0] = False
    lids = m[::n, ::n].astype(bool) & (y < -.006) & (y > -.025) & (x < .052) & (x > .008) & (p[..., 2] > np.quantile(p[..., 2][m[::n, ::n].astype(bool)], .9)-.085); glint = lids & (y > -.021) & (Y > 1.12*np.median(Y[on & (y > .006) & (y < .03) & (x < .03)])); glint = cv2.dilate(glint.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*max(int(1.1*mm), 1)+1,)*2)) > 0; on = on | (glint & lids); f = on.astype(np.float32)          # what a rim of glasses left on the lids shines
    bad = glint & lids | (cv2.dilate(long_[lab].astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*max(int(.6*mm), 1)+1,)*2)) > 0); g = (on & ~bad).astype(np.float32); near = lambda a, s: blur(a*g, s)/np.maximum(blur(g, s), 1e-4); g = np.maximum(g, (lids & ~bad)*1.); some = np.clip(blur(g, 1.6)*6, 0, 1)[..., None]; fill_ = np.dstack([near(q[..., c], 1.6) for c in range(3)])*some+np.dstack([near(q[..., c], 7.) for c in range(3)])*(1-some)
    out = np.where(bad[..., None], fill_, q); own, wide = np.dstack([near(out[..., c], 3.) for c in range(3)]), np.dstack([near(out[..., c], 13.) for c in range(3)]); inner = np.clip(blur(f, 3.)*2-1, 0, 1)[..., None]; even = 1+(np.clip(wide/np.maximum(own, 1), .8, 1.25)-1)*np.where(x > .044, .85, .55)[..., None]*inner
    size = (m.shape[1], m.shape[0]); w = cv2.resize(blur(bad, .35)*np.maximum(np.clip(blur(f, .5)*2-1, 0, 1), glint), size, interpolation=cv2.INTER_LINEAR); w = np.clip(w*2.2, 0, 1)[..., None]; grain = cv2.GaussianBlur(np.random.default_rng(5).normal(size=m.shape).astype(np.float32), (0, 0), 1.6); grain = (1+.02*grain/grain.std())[..., None]
    return (rgb*(1-w)+cv2.resize(fill_, size, interpolation=cv2.INTER_LINEAR)*grain*w)*cv2.resize(even, size, interpolation=cv2.INTER_LINEAR)


def chin_of(line, eyes, chin):
    """The front of the chin on a profile that looks to the right, pixels, or None. `eyes`, `chin`: the rows of both in the picture from the front, and from them no more than how long the face is:
    the head may lie higher or lower in the other picture, so heights are counted from the tip of its own nose, which is three tenths of the way down."""
    long = chin-eyes; c = line[(line[:, 1] > eyes) & (line[:, 1] < eyes+.70*long)]
    if not len(c): return None
    top = c[c[:, 0].argmax(), 1]-.30*long; c = line[(line[:, 1] > top+.86*long) & (line[:, 1] < top+long)]; return c[c[:, 0].argmax()] if len(c) else None


def reaching(q, jaw, middle, near):
    """How much further out the outline of points of a picture lies than each mark of a jaw, at the height of that mark, pixels. Negative: it does not reach it."""
    v = np.asarray(q.detach().numpy() if hasattr(q, 'detach') else q); out = []
    for x, y in jaw:
        side = np.sign(x-middle); k = np.where(np.abs(v[:, 1]-y) < near)[0]; k = k if len(k) else np.abs(v[:, 1]-y).argsort()[:6]; i = int(k[(v[k, 0]*side).argmax()]); out.append((q[i, 0]-float(x))*float(side))
    return torch.stack(out) if hasattr(q, 'detach') else np.array(out)


def carried(marks, seen, other, X, F, top, far):
    """Where the points of the face found in one picture are in another in which no face was found: over the fitted head."""
    from embreex.rtcore_scene import EmbreeScene; from embreex.mesh_construction import TriangleMesh
    s = EmbreeScene(); TriangleMesh(s, X[F].astype(np.float32)); eye = top+np.array([0, 0, far])@seen['r']; d = np.c_[(marks[:, 0]-seen['t'][0])/seen['s'], (seen['t'][1]-marks[:, 1])/seen['s'], np.full(len(marks), -far)]@seen['r']; d /= np.linalg.norm(d, axis=1, keepdims=True); h = s.run(np.repeat(eye[None], len(d), 0).astype(np.float32), d.astype(np.float32), output=True)
    reach = np.where(h['primID'] >= 0, h['tfar'], np.median(h['tfar'][h['primID'] >= 0])); p = eye+d*reach[:, None]; return onto(p, other, top, far)


def head(NAME, how):
    import scipy.sparse as sp
    W = dict(np.load(ROOT+NAME+'/person.npz', allow_pickle=True)); F, part = W['F'].astype(np.int64), W['part']; m = MHR.from_files(folder='mhr/assets', device=torch.device('cpu'), lod=1); a, cut, masks = panels(ROOT+f'pictures/{NAME}/face.png'); L2 = landmarks(a, cut); print('faces found:', [x is not None for x in L2])
    Q = np.load(ROOT+how.get('marks', 'base')+'/mhr_marks.npz'); ok = np.where(Q['ok'])[0]; base = np.load('mhr/assets/lod1.npz')['base_shape']/100.; from fit import nearest
    donor = np.load(ROOT+how.get('marks', 'base')+'/body.npz', allow_pickle=True)['P']; _, f, w, _ = nearest(Q['point'], donor.astype(float), F); tri = torch.as_tensor(F[f]); w = T(w)          # the same place on anybody
    weight = np.ones(len(ok)); weight[np.isin(ok, OVAL)] = .15; weight[np.isin(ok, LIDS)] = how.get('lids', 8.); keep = part[F[f][:, 0]] == 'head'; weight = T(weight*keep); idc0 = T(W['idc']); idc = idc0.clone().requires_grad_(True); P = T(W['pose']); hd = np.isin(part, ['head']); top = T(W['rest'][hd].mean(0)); body_ = torch.arange(45) < 20
    # the profile, from under the hair to the neck: the side of the outline that looks ahead
    l, n = outline(masks[2], 1); prof = L2[2] if L2[2] is not None else None; eye_y = np.mean([x[[33, 263], 1].mean() for x in L2[:2] if x is not None]); chin_y = np.mean([x[152, 1] for x in L2[:2] if x is not None]); tall = chin_y-eye_y; ahead = l[:, 0] > l[(l[:, 1] > eye_y) & (l[:, 1] < chin_y)][:, 0].max()-tall*1.0; c = ahead & (l[:, 1] > eye_y-tall*how.get('brow', -.02)) & (l[:, 1] < chin_y+tall*.30); line, way = l[c][::2], n[c][::2]
    l1, n1 = outline(masks[1], 1); e1, c1 = (np.mean(L2[1][[33, 263], 1]), L2[1][152, 1]) if L2[1] is not None else (0, 0); far_cheek = (l1[:, 0] > np.median(l1[:, 0])) & (n1[:, 0]*np.sign(n1[l1[:, 0].argmax(), 0]) > .2) & (l1[:, 1] > e1) & (l1[:, 1] < c1-.10*(c1-e1)); far_cheek &= ~hair_beside(a, cut, 1, l1, masks[1], L2[1], np.linalg.norm(L2[0][468]-L2[0][473])/.063) if L2[0] is not None and L2[1] is not None else False; cheek, cway = l1[far_cheek][::2], n1[far_cheek][::2]; print('far cheek: %d points of its outline' % len(cheek))          # from three quarters, the far side of the face against the ground
    eyes_ = float(np.linalg.norm(L2[0][468]-L2[0][473])); px = eyes_/how['pupils'] if how.get('pupils') else face_scale(NAME, W, L2[0]) or eyes_/.0640; print('one metre is %.0f pixels here, his pupils are %.1f mm apart' % (px, 1000*eyes_/px)); r = torch.tensor([[0, 0, 0], [0, .6, 0], [0, 1.5708, 0]], dtype=torch.float32, requires_grad=True); mid = [np.mean(x[[33, 263], 0]) if x is not None else line[:, 0].max()-.09*px for x in L2]; t = torch.tensor([[x, eye_y+.02*px] for x in mid], dtype=torch.float32, requires_grad=True); size = torch.tensor([px]*3, dtype=torch.float32, requires_grad=True); far = 2.2
    # `head`: how much larger the head is than the body model makes it for this body. It grows about the joint it turns on, and the neck goes over into it
    big_ = how.get('head', 1.); joint = T(W['rstate'][ON[NAMES.index('Head')], :3]/100); A_ = adjacency(F, len(part)); free_ = part == 'neck'; share_ = hd*1.
    for _ in range(3000): share_[free_] = ((A_@share_)/np.asarray(A_.sum(1)).ravel())[free_]
    share_ = T(share_)[:, None]; bump_ = (part == 'neck')*1.; bump_ = bump_ if bump_.any() else bump_
    for _ in range(60): bump_ = .5*bump_+.5*(A_@bump_)/np.asarray(A_.sum(1)).ravel()
    broad_ = T(np.stack([1+(how.get('neck', 1.)-1)*bump_, 1+0*bump_, 1+0*bump_], 1)); skull_ = F[np.isin(part, ['head'])[F].all(1)]
    def round_head(p):          # the tape round the skull, over the brows, without the ears
        import tape; q = p.detach().numpy().astype(float); h_ = q[hd]; e_ = h_[np.abs(h_[:, 0]) > np.abs(h_[:, 0]).max()-.012]; away_ = ~((np.abs(q[:, 0]) > .066) & (np.abs(q[:, 1]-e_[:, 1].mean()) < .045) & (np.abs(q[:, 2]-e_[:, 2].mean()) < .035)); top__ = h_[:, 1].max(); return max((l for l in (tape.outline(q, skull_[away_[skull_].all(1)], np.array([0, y, 0]), np.array([0, 1., 0])) for y in np.linspace(top__-.095, top__-.065, 6)) if l), key=lambda l: float(tape.girth(q, l)))
    girth_ = None; import tape as tape_; aim_ = None
    if how.get('sheet'): import targets; aim_ = targets.wanted(how)['head_cm']
    def shape(D=None): p, _ = m(torch.where(body_, idc0, idc), P, torch.zeros(1, 72), False); p = p[0]/100; p = (p+(p-joint)*share_*(big_-1))*broad_; return p if D is None else p+D
    def look(p, i): q = (p-top)@rodrigues(r[i]).T; k = far/(far-q[:, 2]); return torch.stack([t[i, 0]+q[:, 0]*k*size[i], t[i, 1]-q[:, 1]*k*size[i]], 1), q
    under_ = np.where(hd & (base[:, 2] > base[hd][:, 2].max()-.090) & (base[:, 1] < base[hd][:, 1].min()+.075) & (np.abs(base[:, 0]) < .045))[0]          # the chin and what is under it, as far as the throat
    beside_ = np.where(hd & (base[:, 2] > base[hd][:, 2].max()-.105) & (np.abs(base[:, 0]) < .074) & (base[:, 1] < base[hd][:, 1].min()+.11))[0]          # cheeks and jaw, without the ears
    def errors(p, out=.2):
        e, seen_ = 0, []
        for i in range(2):
            if L2[i] is None: continue
            q, z = look((p[tri]*w[..., None]).sum(1), i); d = (q-T(L2[i][ok]))/size[i]*1000; g = weight.clone()
            if i == 0: g[torch.as_tensor(np.isin(ok, JAW))] = how.get('jaw', 3.)
            if i == 0:          # nothing of the head hangs below the jaw that is seen from the front: marks lie on the chin, and what sags behind it made a long face
                q0, _ = look(p[torch.as_tensor(under_)], 0); low_ = hanging_under(q0, L2[0][JAW])/size[0]*1000-1.5; deep_ = torch.relu(low_); e = e+how.get('under', 4.)*torch.nn.functional.huber_loss(deep_, torch.zeros_like(deep_), reduction='none', delta=4.).sum()/((deep_ > 0).sum()+20); seen_.append(float(low_.max()))
            if i == 0:          # and the jaw reaches as far to each side as it is seen to: its marks may be met by points that are not its outline any more
                qb, _ = look(p[torch.as_tensor(beside_)], 0); short = reaching(qb, L2[0][[361, 288, 397, 365, 379, 136, 172, 58, 132, 150]], L2[0][152, 0], size[0].item()*.0016)/size[0]*1000; e = e+how.get('jaw_out', 1.)*out*torch.nn.functional.huber_loss(short, torch.zeros_like(short), reduction='none', delta=4.).mean(); seen_.append(float(short.detach().abs().mean()))
            if i == 1: nose = T(p.detach().numpy()[F[f]].mean(1)-top.numpy()); g = g*T((nose[:, 0] < .012).float() if False else (np.asarray(nose[:, 0]) < .02)*1.)*T((~np.isin(ok, OVAL))*1.)          # what lies beyond the nose is guessed by the finder
            e = e+(g*torch.nn.functional.huber_loss(d, torch.zeros_like(d), reduction='none', delta=4.).sum(1)).sum()/weight.gt(0).sum(); seen_.append(float((d.detach().norm(dim=1)*g).sum()/g.sum()))
        idx = np.where(hd | (part == 'neck'))[0]; q, z = look(p[torch.as_tensor(idx)], 2); v = q.detach().numpy(); s = v[:, 0]; o = np.lexsort((-s, (v[:, 1]/2).round())); _, u = np.unique((v[o, 1]/2).round(), return_index=True); u = o[u]; u = u[(v[u, 1] > line[:, 1].min()-6) & (v[u, 1] < line[:, 1].max()+6)]; d, j = cKDTree(np.c_[v[u]]).query(line); g = T(np.clip(2-d/25, 0, 1)); x = ((q[torch.as_tensor(u[j])]-T(line))*T(way)).sum(1)/size[2]*1000
        y = (q[torch.as_tensor(u[j])]-T(line))[:, 1]/size[2]*1000; seen_.append(float((x.detach().abs()*g).sum()/g.sum())); e = e+2.*(g*torch.nn.functional.huber_loss(x, torch.zeros_like(x), reduction='none', delta=4.)).mean()
        if len(cheek) > 20:
            q1, _ = look(p[torch.as_tensor(idx)], 1); v1 = q1.detach().numpy(); o1 = np.lexsort((-v1[:, 0], (v1[:, 1]/3).round())); _, u1 = np.unique((v1[o1, 1]/3).round(), return_index=True); u1 = o1[u1]; u1 = u1[(v1[u1, 1] > cheek[:, 1].min()-6) & (v1[u1, 1] < cheek[:, 1].max()+6)]; d1, j1 = cKDTree(v1[u1]).query(cheek); x1 = ((q1[torch.as_tensor(u1[j1])]-T(cheek))*T(cway)).sum(1)/size[1]*1000; seen_.append(float(x1.detach().abs().mean())); e = e+1.5*torch.nn.functional.huber_loss(x1, torch.zeros_like(x1), delta=4.)
        nose_tip = q[torch.as_tensor(int(s.argmax()))] if True else None; tip = line[line[:, 1] < eye_y+tall*.75]; tip = tip[tip[:, 0].argmax()]; near = np.where((v[:, 1] < v[:, 1].max()) & (np.abs(p.detach().numpy()[idx, 0]) < .004) & (v[:, 0] > s.max()-8))[0]; hi = near[v[near, 0].argmax()]; e = e+.6*(((q[int(hi)]-T(tip))/size[2]*1000)**2).sum()/4
        return e, seen_
    chin_at = chin_of(line, *((float(L2[0][[33, 263], 1].mean()), float(L2[0][152, 1])) if L2[0] is not None else (eye_y, chin_y))); chin_at = None if chin_at is None else T(chin_at); chin_row = np.flatnonzero(ok == 199)
    def chin_off(p):          # what stands out furthest of a chin in profile is the front of the chin and no other skin: matched by any point the mesh slid two centimetres under it, and speech would have moved the wrong place
        if chin_at is None or not len(chin_row): return torch.zeros(())
        q, _ = look((p[tri[chin_row]]*w[chin_row][..., None]).sum(1), 2); d = (q-chin_at)/size[2]*1000; return how.get('chin', 1.)*torch.nn.functional.huber_loss(d, torch.zeros_like(d), reduction='none', delta=4.).sum()/4
    side = lambda r: 400*((r[2]-torch.tensor([0, 1.5708, 0]))**2).sum()+40*(r[:2, 2]**2).sum()+how.get('level', 450.)*r[0, 0]**2          # a profile is a profile, and who is taken from the front looks ahead: a face that was solved eleven degrees down got a short chin
    o = torch.optim.Adam([{'params': [idc], 'lr': .04}, {'params': [r], 'lr': .01}, {'params': [t, size], 'lr': 1.}])
    for k in range(500):
        p = shape(); e, s = errors(p); girth_ = round_head(p) if aim_ and k % 50 == 0 else girth_; e = e+(how.get('skull', 1.)*(tape_.girth(p, girth_)*100-aim_)**2 if aim_ else 0); e = e+chin_off(p)+how.get('hold_face', .03)*((idc-idc0)[:, 20:40]**2).sum()+side(r)+3000*(torch.log(size[:2]/px)**2).sum()+300*(torch.log(size[2]/px)**2)
        o.zero_grad(); e.backward(); o.step()
        if k % 125 == 0 or k == 499: print('shape numbers', k, 'off by mm: '+', '.join('%.2f' % x for x in s), flush=True)
    print('turned by', np.degrees(r.detach().numpy()).round(1).tolist(), 'one metre is', size.detach().numpy().round())
    # what twenty numbers cannot say: every point of the face moves, together with its neighbours, the same on both sides
    with torch.no_grad(): p0 = shape()
    A = adjacency(F, len(part)); deg = np.asarray(A.sum(1)).ravel(); Lp = (sp.identity(len(part))-sp.diags(1/deg)@A).tocoo(); Lt = torch.sparse_coo_tensor(np.vstack([Lp.row, Lp.col]), T(Lp.data), Lp.shape).coalesce(); soft = T(hd*np.clip((p0.numpy()[:, 2]-(p0.numpy()[hd][:, 2].max()-.13))/.03, 0, 1))[:, None]
    flip = np.array([-1., 1, 1]); _, fi, fw, _ = nearest(base*flip, base, F); mt, mw = torch.as_tensor(F[fi]), T(fw)[..., None]; D = torch.zeros_like(p0, requires_grad=True); o = torch.optim.Adam([{'params': [D], 'lr': .0002}, {'params': [r], 'lr': .001}, {'params': [t, size], 'lr': .2}])
    def moved(): d = torch.sparse.mm(Lt_s, D) if False else D*soft; mirror = (d[mt]*mw).sum(1)*T(flip); return (d+mirror)/2
    for k in range(600):
        d = moved(); e, s = errors(p0+d, 2.);          # how far a jaw reaches is a matter of the jaw: asked of the few numbers of a head it bent the nape and the chin
        e = e+chin_off(p0+d)+side(r)+3000*(torch.log(size[:2]/px)**2).sum()+300*(torch.log(size[2]/px)**2)+how.get('smooth', 4e4)*(torch.sparse.mm(Lt, d)**2).sum()+how.get('near', 100.)*(d**2).sum(); o.zero_grad(); e.backward(); o.step()
        if k % 200 == 0 or k == 599: print('points', k, 'off by mm: '+', '.join('%.2f' % x for x in s), 'moved up to %.1f mm' % float(d.norm(dim=1).max()*1000), flush=True)
    with torch.no_grad(): X = (p0+moved()).numpy().astype(float); cams = [dict(r=rodrigues(r[i]).numpy(), t=t[i].numpy(), s=float(size[i])) for i in range(3)]
    L2 = [x if x is not None else carried(L2[0], cams[0], cams[i], X, F, top.numpy(), far) for i, x in enumerate(L2)]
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
    import shutil; import figure
    if os.path.exists(ROOT+NAME+'/figure.npz'): os.remove(ROOT+NAME+'/figure.npz'); print('the figure is gone with the old body: run figure.py', NAME)
    W = dict(np.load(ROOT+NAME+'/person.npz', allow_pickle=True)); Z = np.load(ROOT+NAME+'/face_fit.npz'); D = dict(np.load(ROOT+how.get('like', 'base_'+how.get('moves', 'f'))+'/rest.npz', allow_pickle=True)); X, F, part = Z['X'].copy(), W['F'], W['part']; state = W['state'].astype(float); J = state[ON, :3]/100; tips = np.array([state[ix(v), :3]/100 for v in TIPS.values()]); caps = np.load('data/mhr_eyes.npz'); eyes = {k: D[k] for k in D if k.startswith('eye_')}
    from scipy.optimize import least_squares
    c = {}
    for s in 'lr':          # the ball touches the rims of both lids, a tear's film inside them
        ring = X[caps['loop_'+s]]; far = lambda q: np.linalg.norm(ring-q, axis=1)-.0123; iris = Z['marks'][0][473 if s == 'l' else 468]; cam = lambda q: (lambda z: np.array([Z['t0'][0]+z[0]*Z['s0']*Z['far']/(Z['far']-z[2]), Z['t0'][1]-z[1]*Z['s0']*Z['far']/(Z['far']-z[2])]))(Z['r0']@(q-Z['top']))
        c[s] = least_squares(lambda q: np.r_[far(q)*1000, (cam(q)-iris)/Z['s0']*1000*4], ring.mean(0)-[0, 0, .010]).x; print('lid', s, 'to the middle of the eyeball, mm: %.1f to %.1f (ball 12.1)' % tuple(1000*(far(c[s])[[far(c[s]).argmin(), far(c[s]).argmax()]]+.0123)))
    mid = (c['l']+c['r']*[-1, 1, 1])/2; c = {'l': mid, 'r': mid*[-1, 1, 1]}
    for s, n in (('l', 'LeftEye'), ('r', 'RightEye')):
        i = NAMES.index(n); eyes[f'eye_{s}/V'] = eyes[f'eye_{s}/V']-D['J'][i]+c[s]; J[i] = c[s]; near = np.where(np.linalg.norm(X-c[s], axis=1) < .03)[0]; d = X[near]-c[s]; r = np.linalg.norm(d, axis=1); k = (r < .01245) & (d[:, 2] > 0); X[near[k]] = c[s]+d[k]/r[k, None]*.01245
    # ears first, then the rims of the lids: they lie on the ball, where the picture shows them, and the skin round about goes with them
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    if 'ear' in how: X = ears(X, part, how['ear'], Z)
    move, hold = np.zeros_like(X), np.zeros(len(X)); skin_ = np.delete(F, np.r_[caps['cap_l'], caps['cap_r']], 0); clean = 'l' if how.get('fringe', 'left') == 'left' else 'r'; M = Z['marks'][0]; flip = np.array([-1., 1, 1])
    UP = {'l': [362, 398, 384, 385, 386, 387, 388, 466, 263], 'r': [133, 173, 157, 158, 159, 160, 161, 246, 33]}; LOW = {'l': [362, 382, 381, 380, 374, 373, 390, 249, 263], 'r': [133, 155, 154, 153, 145, 144, 163, 7, 33]}
    def back_(px, c_):          # where the line of sight through a pixel meets the ball, or the plane of the corner beside it
        z = np.full(len(px), c_[2]+.011)
        for _ in range(12):
            q3 = Z['r0'][2]@np.stack([np.zeros(len(px)), np.zeros(len(px)), z-Z['top'][2]]); k = Z['far']/(Z['far']-q3); q1, q2 = (px[:, 0]-Z['t0'][0])/(Z['s0']*k), -(px[:, 1]-Z['t0'][1])/(Z['s0']*k); w_ = np.stack([q1, q2, q3], 1)@Z['r0']+Z['top']; rr = (w_[:, 0]-c_[0])**2+(w_[:, 1]-c_[1])**2; z = c_[2]+np.sqrt(np.maximum(.0126**2-rr, .0062**2))
        return np.c_[w_[:, :2], z]
    up, low_ = (back_(M[q[clean]], c[clean]) for q in (UP, LOW))
    for s in 'lr':
        i = caps['loop_'+s]; u, l = (up, low_) if s == clean else (up*flip, low_*flip); sg = 1 if s == 'l' else -1; L = X[i]; n_ = len(i); x = L[:, 0]*sg; inn, out_ = x.argmin(), x.argmax(); r1 = np.arange(inn, inn+(out_-inn) % n_+1) % n_; r2 = np.arange(out_, out_+(inn-out_) % n_+1) % n_; top_ = r1 if L[r1][:, 1].mean() > L[r2][:, 1].mean() else r2
        t = (x-x.min())/np.ptp(x); goal = np.zeros_like(L)
        for k_, line in ((np.arange(n_), l), (top_, u)): e = line[:, 0]*sg; o = np.argsort(e); f_ = (e[o]-e.min())/np.ptp(e); goal[k_] = np.stack([np.interp(t[k_], f_, line[o, j]) for j in range(3)], 1)
        move[i] = goal-L; hold[i] = 1e4; print('lid', s, 'opens %.1f mm, was %.1f' % (1000*(np.interp(.5, *(lambda q: (np.sort(t[q]), goal[q][np.argsort(t[q]), 1]))(top_))-np.interp(.5, *(lambda q: (np.sort(t[q]), goal[q][np.argsort(t[q]), 1]))(np.setdiff1d(np.arange(n_), top_)))), 1000*(L[top_, 1].max()-L[:, 1].min())), 'moved by up to %.1f' % (1000*np.linalg.norm(move[i], axis=1).max()))
    near = np.min([np.linalg.norm(X-c[s], axis=1) for s in 'lr'], 0); hold[(near > .024) & (hold == 0)] = 1e4; A = adjacency(skin_, len(X)); G = sp.identity(len(X))-sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A; X = X+sl.splu((sp.diags(np.maximum(hold, 1e-9))+(G.T@G)).tocsc()).solve(hold[:, None]*move)
    for s in 'lr': d = X-c[s]; q = np.linalg.norm(d, axis=1); k = (q < .01245) & (d[:, 2] > 0); X[k] = c[s]+d[k]/q[k, None]*.01245
    low = X[:, 1].min(); X[:, 1] -= low; J[:, 1] -= low; tips[:, 1] -= low
    for k in eyes:
        if k.endswith('/V'): eyes[k][:, 1] -= low
    np.savez_compressed(ROOT+NAME+'/rest.npz', X=X, F=F, part=part, B=D['B'], J=J, names=NAMES, parents=PARENT, tips=tips, tip_names=list(TIPS), M=np.tile(np.eye(3, 4), (len(NAMES), 1, 1)), **eyes); np.savez(ROOT+NAME+'/wrap.npz', X=X, F=F, part=part, **{k: W[k] for k in ('state', 'rstate', 'pose', 'ex')}, idc=Z['idc'], low=low); shutil.copy(ROOT+how.get('like', 'base_'+how.get('moves', 'f'))+'/head_raw.npz', ROOT+NAME+'/head_raw.npz')
    print('eyes %.1f mm apart, %.3f m tall' % (1000*np.linalg.norm(c['l']-c['r']), np.ptp(X[:, 1])))


def fit(NAME, how, rounds=3, necks=2):
    """Body, head and whole, measured against the sheet, and once more with what was off asked for on top. What was asked is written into NAME.json."""
    import json, targets
    if 'ear' not in how: how.update({k: v for k, v in (('ear', find_ear(NAME)),) if v})
    [how.pop(k, None) for k in ('aim', 'neck')]          # corrections of an earlier body are none for this one: asked for twice over, they bent a woman's chest into a man's
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), NAME+'.json'); want = targets.wanted(how)
    # three rounds: the second is the first with a face of their own, and only the third has corrections that were measured on such a body
    for k in range(rounds+necks):          # the face has the last word on the throat, so the neck is asked for again, up to `necks` times, on a body that stays
        if k < rounds: body(NAME, how, own=k > 0)          # from the second round on with the face that was made for it
        head(NAME, how); whole(NAME, how); R = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True); got = targets.read(R['X'].astype(float), R['F'].astype(np.int64), R['part'], R['J'].astype(float), dict(zip(R['tip_names'], R['tips']))); off = {n: want[n]-got[n] for n in want if n in got}
        print('round', k+1, 'off by', {n: round(-v, 1) for n, v in off.items() if abs(v) > .5 and n != 'mass_kg'}, flush=True)
        if k == rounds+necks-1 or k >= rounds-1 and abs(off['neck_cm']) < .6: break
        if k >= rounds-1:
            how['neck'] = round(float(np.clip(how.get('neck', 1.)+1.5*off['neck_cm']/want['neck_cm'], .75, 1.35)), 3); d = json.load(open(f)); d['picture'] = how; json.dump(d, open(f, 'w'), indent=1); continue
        aim = how.setdefault('aim', {}); how['pupils'] = round(how.get('pupils', want['ipd_mm']/1000)+off['ipd_mm']/1000, 4); how['crown'] = round(how.get('crown', 0)+off['height_cm']/100, 4); how['neck'] = round(float(np.clip(how.get('neck', 1.)+.75*2*off['neck_cm']/want['neck_cm'], .9, 1.35)), 3)
        for n in ('rib_cm', 'hip_cm', 'waist_cm', 'chest_cm', 'inseam_cm', 'neck_cm', 'ankle_cm', 'biceps_cm', 'forearm_cm'):
            if n in off and abs(off[n]) > .4: aim[n] = round(aim.get(n, want[n])+float(np.clip(off[n], -1.5, 1.5)), 2)
        if k == 0 and how.get('sheet'):          # how broad the shoulders are, the picture knows: a sheet's number is the bone, and what lies over it differs from one to the next
            import build; from outfit import Scene
            x, y = build.compare(Scene(NAME, 'suit'))['across, +0 cm from the joints']; now = 100*float(np.linalg.norm(R['J'][NAMES.index('LeftUpperArm')]-R['J'][NAMES.index('RightUpperArm')])); aim['shoulder_joints_cm'] = round(now-float(np.clip(y-x, -3, 3)), 2); print('shoulders %.1f cm too broad: joints from %.1f to %.1f cm' % (y-x, now, aim['shoulder_joints_cm']))
        d = json.load(open(f)); d['picture'] = how; json.dump(d, open(f, 'w'), indent=1)
    if how.get('figure', 1) and how.get('sheet'): import figure; figure.shape(NAME)          # girths are right by now, and the figure is flat
    import subprocess; subprocess.run([sys.executable, '-W', 'ignore', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bearing.py'), NAME], check=True)


def ears(X, part, box, Z):
    """Both ears moved and sized until the near one fills its box in the profile (left, top, right, bottom, read off the picture)."""
    base = np.load('mhr/assets/lod1.npz')['base_shape']/100.; hd = part == 'head'; at = base[hd].mean(0); y, z = base[:, 1]-at[1], base[:, 2]-at[2]          # where the ear lies on the shared mesh: 34 by 52 mm, read off a picture of it
    away = np.hypot((z+.0716)/.017, (y+.0123)/.026); side = np.abs(base[:, 0]); far = side[hd].max(); w = np.where(hd & (side > .05), np.clip((1.75-away)/.55, 0, 1), 0); w = w*w*(3-2*w); near = hd & (away < 1.12) & (side > far-.020) & (X[:, 0] < 0)
    cam = lambda p: (lambda q: np.stack([Z['t2'][0]+q[:, 0]*Z['s2']*Z['far']/(Z['far']-q[:, 2]), Z['t2'][1]-q[:, 1]*Z['s2']*Z['far']/(Z['far']-q[:, 2])], 1))((p-Z['top'])@Z['r2'].T)
    want = np.array(box, float); Y = X
    for turn in range(4):                                                                   # an ear that travels round the head turns with it and gets narrower to the eye: measured again
        q = cam(Y[near]); lo, hi = q.min(0), q.max(0); k = (want[2:]-want[:2])/(hi-lo); by = ((want[:2]+want[2:])/2-(lo+hi)/2)/Z['s2']
        if not turn: print('ear: %.0f by %.0f mm, was %.0f by %.0f, moved %.0f mm back and %.0f up' % (*(1000*(want[2:]-want[:2])/Z['s2']), *(1000*(hi-lo)/Z['s2']), -1000*by[0], -1000*by[1]))
        Y = slid(Y, hd, base, away, w, near, -by[1], by[0], k[::-1])
    return Y


def find_ear(NAME):
    """The box of the near ear in the third picture of face.png, for whom none is given. Where hair covers it, its place is carried over from the left side of another sheet, in a mirror, by the points of the face."""
    import hairmask
    a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png'); L = landmarks(a, cut); metre = np.linalg.norm(L[0][468]-L[0][473])/.063; eye = L[0][[33, 263], 1].mean()
    def look(img, eye, metre): img = img[..., ::-1].astype(np.float32); P = hairmask.classes(img); return hairmask.ear((P[..., hairmask.FACE]+P[..., hairmask.BODY] > .4) & (hairmask.hair(img, P) < .5), eye, metre)
    box = look(a[:, cut[2]:cut[3]], eye, metre); how = 'seen'
    if box is None and L[2] is not None and view_of(NAME, 'left')[0] is not None:
        f = cv2.flip(view_of(NAME, 'left')[0], 1); w = f.shape[1]; m = landmarks(np.hstack([f]*3), [0, w, 2*w, 3*w])[0]
        if m is not None:
            A, B = m[:468], L[2][:468]-[cut[2], 0]; k = np.linalg.norm(B-B.mean(0))/np.linalg.norm(A-A.mean(0)); other = look(f, m[[33, 263], 1].mean(), metre/k); how = 'carried over from the left side'
            if other is not None: q = (np.array(other, float).reshape(2, 2)-A.mean(0))*k+B.mean(0); box = q.ravel().tolist()
    print('ear:', how if box else 'nowhere seen', box); return [int(round(v+c)) for v, c in zip(box, (cut[2], 0, cut[2], 0))] if box else None


def solid(X, F):
    from embreex.rtcore_scene import EmbreeScene; from embreex.mesh_construction import TriangleMesh
    caps = np.load('data/mhr_eyes.npz'); s = EmbreeScene(); TriangleMesh(s, X[np.delete(F, np.r_[caps['cap_r'], caps['cap_l']], 0)].astype(np.float32)); return s


def relief(C, m, fine, strong=1.5):
    L = C@np.array([.3, .59, .11], np.float32); h = np.clip((L-cv2.GaussianBlur(L, (0, 0), fine))/255, -.04, .04); h = cv2.GaussianBlur(h, (0, 0), .9); n = np.dstack([-cv2.Sobel(h, cv2.CV_32F, 1, 0)*strong, cv2.Sobel(h, cv2.CV_32F, 0, 1)*strong]); n = np.dstack([n, np.sqrt(np.clip(1-(n**2).sum(-1), .05, 1))]); return np.where(m[..., None], n, [0, 0, 1]), h


def pores(size, seed=2):
    rng = np.random.default_rng(seed); return sum(cv2.resize(cv2.GaussianBlur(rng.normal(size=(size//k, size//k)).astype(np.float32), (0, 0), 1.2), (size, size), interpolation=cv2.INTER_CUBIC)*v for k, v in ((1, 4.), (2, 4.), (8, 4.), (32, 5.)))


def save(a, path, size): Image.fromarray(np.clip(a+.5, 0, 255).astype(np.uint8)).resize((size, size), Image.LANCZOS).save(path)


def face_to_body(NAME):
    """How dark the skin of throat and shoulders is beside that of the face, by colour, in the one picture that shows both in the same light. 1 where that cannot be read."""
    import hairmask; p = ROOT+f'pictures/{NAME}/swim.png'
    if not os.path.exists(p): return np.ones(3)
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32); a = a[:, :a.shape[1]//3]; m = np.abs(a-np.median(a[:40, :40].reshape(-1, 3), 0)).sum(2) > 40; y = np.nonzero(m.sum(1) > 8)[0]; tall = y[-1]-y[0]; a = a[max(y[0]-8, 0):y[0]+int(.30*tall)]; c = hairmask.classes(cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)); a = cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); f, b = c[..., hairmask.FACE] > .85, c[..., hairmask.BODY] > .85
    return np.clip(np.median(a[b], 0)/np.maximum(np.median(a[f], 0), 1), .75, 1.12) if min(f.sum(), b.sum()) > 400 else np.ones(3)


def lifted(K, P, on, eyes, beside):
    """A throat without the shadow of the chin: as light beside the face as `beside` says, where it is darker, from the jaw downwards and behind the chin. The whole body takes its tone from here."""
    x, y, z = P[..., 0], P[..., 1]-eyes[1], P[..., 2]; deep = float(np.quantile(z[on & (np.abs(x) < .02) & (np.abs(y+.02) < .03)], .5)) if (on & (np.abs(x) < .02) & (np.abs(y+.02) < .03)).any() else float(eyes[2]); face = on & (np.abs(x) < .062) & (y > -.11) & (y < .065) & (z > deep-.055)
    w = np.clip((-.085-y)/.045, 0, 1)*np.clip((deep-.040-z)/.030, 0, 1); throat = on & (w > .8)
    if face.sum() < 500 or throat.sum() < 500: return K
    gain = np.clip(np.median(K[face], 0)*beside/np.maximum(np.median(K[throat], 0), 1), .95, 2.); print('throat lifted by %s, as light as %s of the face' % (gain.round(2), np.round(beside, 2))); return (K*(1+(gain-1)*w[..., None])).astype(np.float32)


def iris_radius(Z):
    """How large the irises are in the front picture, metres. Between 5.5 and 6.8 mm: drawn faces have them larger than people, and an iris too small for its lids is a stare."""
    M = Z['marks'][0]; return float(np.clip(np.mean([np.linalg.norm(M[c+1:c+5]-M[c], axis=1).mean() for c in (468, 473)])/Z['s0'], .0055, .0068))


def eyeball(NAME, how):
    """The picture on the eyeballs: colour and size of the irises from the front picture. `iris` under "picture" for a colour set by hand."""
    import iris; Z = np.load(ROOT+NAME+'/face_fit.npz'); a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png'); lum = a.astype(np.float32)@np.array([.11, .59, .3], np.float32); O = ROOT+NAME+'/out/'
    c = Z['marks'][0][468]; rad = np.linalg.norm(Z['marks'][0][469:473]-c, axis=1).mean(); y_, x_ = np.mgrid[0:a.shape[0], 0:a.shape[1]]; d = np.hypot(x_-c[0], y_-c[1])/rad; at = (d > .45) & (d < .80) & (y_ > c[1]-.15*rad); at &= lum < np.quantile(lum[at], .88); tone = np.median(a[at], 0)[::-1];          # below the shadow of the lid, without the glint: a pale iris is bright all over
    tone = np.array(how.get('iris', tone*1.05)); wide_ = iris_radius(Z); print('iris', tone.round(), 'radius %.2f mm' % (1000*wide_)); Image.fromarray(iris.picture(tone.tolist(), wide_)).save(O+'eye_albedo.png')


def skin(NAME, how):
    """The three pictures laid onto the head, each where it looks straight at it. What hair covers is taken from the other half of the face. Nothing is anybody else's."""
    import iris, hairmask; from bake import layout, fill
    S = 4096; clear = os.path.exists(ROOT+NAME+'/face_skin.png'); a, cut, masks = panels(ROOT+f'pictures/{NAME}/face.png', 'skin' if clear else True); how = {**how, 'fringe': 'none'} if clear else how; Z = np.load(ROOT+NAME+'/face_fit.npz'); W = np.load(ROOT+NAME+'/wrap.npz', allow_pickle=True); top, far = Z['top'], float(Z['far']); X = W['X']+[0, float(W['low']), 0]; F, part = W['F'], W['part']; R = np.load(ROOT+NAME+'/head_raw.npz'); ab, ff = R['ab'], R['ff']; q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; u2 = (uv-ab[:2])/(ab[2:]-ab[:2]); base = q['base_shape']/100.
    P, N, _, m = layout(X, normals(X, F), base, F[ff], u2, uf[ff], S); P = P.astype(np.float32); N = N.astype(np.float32); N /= np.linalg.norm(N, axis=2, keepdims=True)+1e-9; top = np.asarray(top, np.float32); scene = solid(X, F); lum = a.astype(np.float32)@np.array([.11, .59, .3], np.float32); single, crown, known = [], np.zeros((S, S), np.float32), np.zeros((S, S), np.float32)
    q_ = cv2.GaussianBlur(lum, (0, 0), 1); x_ = np.arange(a.shape[1])[None]; y_ = np.arange(a.shape[0])[:, None]; stray = (cv2.morphologyEx(q_, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (27, 27)))-q_ > 12) & (x_ > cut[2]) & (x_ < cut[2]+(cut[3]-cut[2])*.68) & (q_ > 62) & (y_ > Z['marks'][2][[33, 263], 1].mean())          # single hairs on the neck and before the ear are painted over, in the picture itself
    ground = (np.ptp(a.astype(np.float32), axis=2) < 16) & (lum > 110); stray &= cv2.dilate(cv2.morphologyEx(ground.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9))), np.ones((25, 25))) == 0          # not at the outline: the backdrop would be painted onto the neck
    if 'ear' in how: b_ = how['ear']; stray[int(b_[1])-2:int(b_[3])+3, int(b_[0])-3:int(b_[2])+3] = False
    if 'ear' in how and how.get('clean'): box_ = slice(int(b_[1])-2, int(b_[3])+30), slice(int(b_[0])-3, int(b_[2])+25); L_ = lum[box_].astype(np.float32); stray[box_] = cv2.morphologyEx(L_, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))-L_ > 24          # single hairs across an ear
    if how.get('clean'):          # a loose strand over the skin, dark or fair, is less red than the skin on both sides of it. Eyes, nose and mouth are left alone
        red = cv2.GaussianBlur(cv2.cvtColor(a.astype(np.float32)/255, cv2.COLOR_BGR2LAB)[..., 1], (0, 0), 1.); less = cv2.morphologyEx(red, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (35, 35)))-red > 4; inner = np.zeros(less.shape, np.uint8)
        for m_ in Z['marks']: cv2.fillConvexPoly(inner, cv2.convexHull(np.vstack([m_[LIDS], m_[[70, 63, 105, 66, 107, 336, 296, 334, 293, 300, 61, 291, 17, 1, 98, 327]]]).round().astype(np.int32)), 1)
        kin = np.zeros(less.shape, np.float32)
        for i in range(3): P_ = hairmask.classes(a[:, cut[i]:cut[i+1], ::-1].astype(np.float32)); kin[:, cut[i]:cut[i+1]] = P_[..., hairmask.FACE]+P_[..., hairmask.BODY]
        less &= (cv2.dilate(inner, np.ones((15, 15))) == 0) & (cv2.dilate((kin > .5).astype(np.uint8), np.ones((9, 9))) > 0); n_, l_, st_, _ = cv2.connectedComponentsWithStats(less.astype(np.uint8)); less = np.isin(l_, [q for q in range(1, n_) if np.hypot(st_[q, 2], st_[q, 3]) > 45]); 
        if 'ear' in how: less[int(b_[1]):int(b_[3]), int(b_[0]):int(b_[2])] = False
        stray |= less
    a = cv2.inpaint(a, cv2.dilate(stray.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))), 7, cv2.INPAINT_TELEA)
    for i in range(3):
        r, t, s = Z[f'r{i}'].astype(np.float32), Z[f't{i}'].astype(np.float32), float(Z[f's{i}']); z = (P-top)@r.T; k = far/(far-z[..., 2]); px = np.stack([t[0]+z[..., 0]*k*s, t[1]-z[..., 1]*k*s], 2).astype(np.float32); eye = (top+np.array([0, 0, far], np.float32)@r).astype(np.float32); to = eye-P; to /= np.linalg.norm(to, axis=2, keepdims=True); face = (to*N).sum(2).astype(np.float32); on = m & (face > .12); hit = np.zeros(m.shape, bool); hit[on] = scene.run((P[on]+N[on]*.0012).astype(np.float32), to[on].astype(np.float32)) >= 0; see = on & ~hit
        # hair: dark, and hanging together with the crown
        import hairmask; dark = np.zeros(lum.shape, np.uint8); dark[:, cut[i]:cut[i+1]] = hairmask.hair(a[:, cut[i]:cut[i+1], ::-1].astype(np.float32)) > .5; l_, n_ = nd.label(dark); size = nd.sum(dark, l_, range(1, n_+1)); hair = (l_ == 1+int(np.argmax(size))).astype(np.uint8); core = cv2.erode(cv2.morphologyEx(hair, cv2.MORPH_CLOSE, np.ones((9, 9))), np.ones((9, 9))); hair = cv2.dilate(hair, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))); bad = (hair > 0) | ~masks[i]
        # jewellery is no skin: what the model calls neither hair, skin nor cloth, and what gleams right beside it
        P_ = hairmask.classes(a[:, cut[i]:cut[i+1], ::-1].astype(np.float32)); worn = np.zeros(lum.shape, np.uint8); worn[:, cut[i]:cut[i+1]] = (P_[..., hairmask.OTHER] > .3) & (P_[..., hairmask.FACE] < .6); n_, l_, st_, _ = cv2.connectedComponentsWithStats(worn); worn = np.isin(l_, [q for q in range(1, n_) if st_[q, 4] > 60]).astype(np.uint8); bad |= cv2.dilate(worn, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))) > 0
        M = Z['marks'][0 if i == 0 else i]; level = M[[33, 263], 1].mean(); long = M[152, 1]-level; bad_ = np.zeros(a.shape[:2], bool); y_, x_ = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        if i < 2 and how.get('fringe', 'left') != 'none':          # strands of the fringe: thin, darker than the skin beside them. What lies behind them, towards the hair, goes too
            thin = cv2.morphologyEx(cv2.GaussianBlur(lum, (0, 0), 1), cv2.MORPH_CLOSE, np.ones((25, 25)))-cv2.GaussianBlur(lum, (0, 0), 1) > 14; brows = np.zeros(thin.shape, np.uint8); [cv2.fillConvexPoly(brows, cv2.convexHull(M[b].round().astype(np.int32)), 1) for b in ([70, 63, 105, 66, 107, 55, 65, 52, 53, 46], [300, 293, 334, 296, 336, 285, 295, 282, 283, 276])]; thin &= cv2.dilate(brows, np.ones((13, 13))) == 0          # hairs of a brow are no fringe
            left = how.get('fringe', 'left') == 'left'; inner, outer = (M[285 if left else 55, 0], M[33 if left else 263, 0])
            for y in range(0, int(level+long*.45)):
                end = outer-6 if y >= level-long*.10 else M[8, 0] if y > min(M[105, 1], M[334, 1])-long*.06 else inner-6; x = np.where(thin[y, cut[i]:cut[i+1]] | (hair[y, cut[i]:cut[i+1]] > 0))[0]+cut[i]; x = x[x < end] if left else x[x > 2*M[1, 0]-end]
                if len(x): top_ = y > min(M[105, 1], M[334, 1])-long*.06 and y < level-long*.10; bad_[y, cut[i]:int(min(x.max()+14, M[8, 0] if top_ else 1e9))] = left; bad_[y, int(max(x.min()-14, M[8, 0] if top_ else 0)):cut[i+1]] |= not left          # beside the brows no further than the middle: the other brow begins there
        if i == 2: bad_ |= y_ < level+long*.04
        if i == 2 and 'ear' in how: b = how['ear']; bad_[int(b[1])-4:int(b[3])+6, int(b[0])-6:int(b[2])+8] = False; bad[int(b[1]):int(b[3])+4, int(b[0])-2:int(b[2])+4] &= hair[int(b[1]):int(b[3])+4, int(b[0])-2:int(b[2])+4] > 0
        bad |= cv2.dilate(worn, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))) > 0          # on an ear too
        shirt = np.zeros(a.shape[:2], np.uint8); shirt[:, cut[i]:cut[i+1]] = hairmask.classes(a[:, cut[i]:cut[i+1], ::-1].astype(np.float32))[..., hairmask.CLOTH] > .4; shirt[:int(M[152, 1])] = 0; row = np.where(shirt[:, cut[i]:cut[i+1]].sum(1) > 15)[0]; bad_ |= y_ > (row.min()-10 if len(row) else 1e9)
        ground = cv2.erode(1-(bad | bad_).astype(np.uint8), np.ones((7, 7))); soft = cv2.GaussianBlur(ground.astype(np.float32), (0, 0), 3)*ground
        if i == 2:          # the profile fades in down the cheek. A line where two pictures meet is seen, a passage is not
            fade = np.clip((y_-level-long*.04)/(long*.34), 0, 1); fade = fade*fade*(3-2*fade)
            if 'ear' in how: fade = np.maximum(fade, np.clip(1-(np.maximum(x_-how['ear'][2], 0))/(long*.12), 0, 1))
            soft = soft*fade
        C = cv2.remap(a, px[..., 0], px[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)[..., ::-1]; w = cv2.remap(soft, px[..., 0], px[..., 1], cv2.INTER_LINEAR)*see*np.clip((face-.2)/.6, 0, 1)**2; w = cv2.GaussianBlur(cv2.erode(w.astype(np.float32), np.ones((9, 9))), (0, 0), 6)*(w > 0); single.append((C, w)); h = cv2.remap(core.astype(np.float32), px[..., 0], px[..., 1], cv2.INTER_LINEAR)*see*(face > .25); crown = np.maximum(crown, h); known = np.maximum(known, see*(face > .25)*1.)
    C0, w0 = single[0]; out = [(C0, w0*2.5)]          # one light for all: the broad tone of the second and third picture goes to that of the first where both see
    small = lambda x: cv2.resize(x.astype(np.float32), (1024, 1024), interpolation=cv2.INTER_AREA); big = lambda x: cv2.resize(x, (S, S), interpolation=cv2.INTER_CUBIC)
    for C, w in single[1:]: both = small(np.minimum(w0, w)); d = np.log((small(C0)+4)/(small(C)+4)); g = fill(d, np.clip(both*3, 0, 1)*(both > .05)); out.append((C*np.exp(big(cv2.GaussianBlur(g.astype(np.float32), (0, 0), 42))), w))
    full = sum(C*(w**2)[..., None] for C, w in out)/np.maximum(sum(w**2 for C, w in out), 1e-6)[..., None]; w = np.clip(np.max([w for C, w in out], 0)*2, 0, 1); own = np.clip(w*1.6, 0, 1); other = full[:, ::-1].copy(); w2 = w[:, ::-1]
    if how.get('clean'):          # `clean`: both halves in one light, and one goes over into the other within two centimetres and not at a line
        d = np.log((small(full)+4)/(small(other)+4)); both = np.clip(small(np.minimum(w, w2))*3-.5, 0, 1); g = fill(d, both*(np.abs(d).max(2) < .7)); other *= np.exp(big(cv2.GaussianBlur(g.astype(np.float32), (0, 0), 14))); own *= big(cv2.GaussianBlur(np.clip(cv2.distanceTransform((small(w) > .1).astype(np.uint8), cv2.DIST_L2, 5)/30, 0, 1), (0, 0), 3)).clip(0, 1)
    # a scar or mole of one half is not given to the other: small pale lines (`scar`) and dark spots (`mole`) in that box of the front picture are filled from beside them
    for mark, hat in (('scar', cv2.MORPH_TOPHAT), ('mole', cv2.MORPH_BLACKHAT)):
        if not how.get(mark): continue
        x0, y0, x1, y1 = how[mark]; box = np.zeros(a.shape[:2], np.float32); box[y0:y1, x0:x1] = 1; r, t, s = Z['r0'], Z['t0'], float(Z['s0']); z = (P-top)@r.T; k = far/(far-z[..., 2]); on = cv2.remap(box, (t[0]+z[..., 0]*k*s).astype(np.float32), (t[1]-z[..., 1]*k*s).astype(np.float32), cv2.INTER_LINEAR)*m > .5; on = on[:, ::-1]; j = np.where(on); sl_ = slice(max(j[0].min()-40, 0), j[0].max()+40), slice(max(j[1].min()-40, 0), j[1].max()+40); part_ = np.clip(other[sl_], 0, 255).astype(np.uint8); L = part_.astype(np.float32)@np.array([.3, .59, .11], np.float32); line = (cv2.morphologyEx(L, hat, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45))) > 16) & on[sl_]; line = cv2.dilate(line.astype(np.uint8), np.ones((9, 9))); other[sl_] = cv2.inpaint(part_, line, 9, cv2.INPAINT_TELEA)
    K = full*own[..., None]+other*((1-own)*np.clip(w2*1.6, 0, 1))[..., None]; k = own+(1-own)*np.clip(w2*1.6, 0, 1); print('seen: %.0f %% of the head, with the other half %.0f %%' % (100*(w > .5)[m].mean(), 100*(k > .5)[m].mean())); K = K/np.maximum(k, 1e-3)[..., None]; throat = m & (P[..., 1] < top[1]-.13) & (k > .6); bright = K@np.array([.3, .59, .11], np.float32); w_ = k*(k > .1); K = K*w_[..., None]+fill(K, w_*(bright > .75*np.median(bright[m & (k > .6)])))*(1-w_[..., None]); K = K.astype(np.float32);          # lashes and brows do not run into what nobody saw
    del single, full, out, C, C0, w, w0, w2, hit, see, face, px, z, bright          # three gigabytes that nobody asks for again
    K = lifted(K, P, m & (k > .5), top, face_to_body(NAME))
    down_ = np.clip((float(np.quantile(P[..., 1][throat], .1))+.012-P[..., 1])/.02, 0, 1)*m if throat.any() else np.zeros((S, S)); K = K*(1-down_[..., None])+np.median(K[throat], 0)*down_[..., None] if throat.any() else K
    # the picture's own grain is no skin: curls some pixels long. Evened out away from the features, with pores instead
    s_ = np.clip(K, 0, 255).astype(np.uint8); calm = cv2.resize(cv2.bilateralFilter(cv2.resize(s_, (2048, 2048), interpolation=cv2.INTER_AREA), 11, 16, 6), (S, S), interpolation=cv2.INTER_CUBIC).astype(np.float32); edge = K@np.array([.3, .59, .11], np.float32); edge = cv2.GaussianBlur(np.abs(edge-cv2.GaussianBlur(edge, (0, 0), 24)), (0, 0), 24); g = np.maximum(np.clip((edge-5)/6, 0, 1), how.get('freckles', 0.))[..., None]; K = K*g+calm*(1-g)          # `freckles`: how much of the picture's own spots stays all over, 0 to 1
    X_ = (P-[0, float(W['low']), 0]).astype(np.float32)
    # roots of hair: where every picture that looks there sees hair, on this half and the other, and no skin
    k_ = np.maximum(known, known[:, ::-1]); h = np.maximum(crown, crown[:, ::-1])*(k < .25); h = fill(cv2.resize(h, (1024, 1024), interpolation=cv2.INTER_AREA), (cv2.resize(k_, (1024, 1024), interpolation=cv2.INTER_AREA) > .9).astype(np.float32))
    if os.path.exists(ROOT+NAME+'/roots.npz'):          # best known since groom.py traced the hairline: how thick it grows, place by place
        from groom import Head; k__ = Head(NAME); import combed; k__.M = combed.without_strands(k__) if settings(NAME).get('groom', {}).get('tail') else k__.M; half = X_[::2, ::2].astype(np.float32)-k__.mid.astype(np.float32); h = k__.at(k__.M, half/(np.linalg.norm(half, axis=2, keepdims=True)+1e-9)); off_ = np.linalg.norm(half, axis=2)-k__.at(k__.skull, half/(np.linalg.norm(half, axis=2, keepdims=True)+1e-9)); h = h*np.clip((.009-np.abs(off_))/.003, 0, 1); h = cv2.resize(h.astype(np.float32), (S, S))*m; h = np.clip((h-.30)/.6, 0, 1)          # on the skull, not on an ear before it
    else: h = cv2.erode((h > .5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))).astype(np.float32); h = cv2.GaussianBlur(h, (0, 0), 11); h = cv2.resize(h, (S, S));
    no = pores(S, 5); no /= no.std(); metre_ = float(np.median(np.linalg.norm(np.diff(P[S//2, :], axis=0), axis=1)[m[S//2, 1:] & m[S//2, :-1]])); h = np.minimum(h, cv2.GaussianBlur(h, (0, 0), float(np.clip(.0045/max(metre_, 1e-6), 8, 90)))**1.3*1.15); roots = np.clip((h+no*.16*np.clip(4*h*(1-h), 0, 1)-.18)/.72, 0, 1);          # hair gets denser over a centimetre: roots painted up to a line are a rim
    hairc = np.array(how.get('hair_color', np.quantile(a[:, cut[0]:cut[1], ::-1][hairmask.hair(a[:, cut[0]:cut[1], ::-1].astype(np.float32)) > .9], .25, axis=0)), np.float32)          # roots are as dark as the depth of the hair
    lit = np.clip(K, 0, 255)*(1+pores(S)[..., None]/255*.55*(1-g*.6)); lit = plain_forehead(lit, P, m, top[1]-(Z['marks'][0][[105, 334, 66, 296], 1].min()-Z['t0'][1])/Z['s0'], corner=float(np.linalg.norm(Z['marks'][0][263]-Z['marks'][0][33]))/2/float(Z['s0'])); noted(NAME, strands_painted_on_the_skin=strands_on(lit, P, m, top[1]-(Z['marks'][0][[105, 334, 66, 296], 1].min()-Z['t0'][1])/Z['s0'])); h_ = lambda q: top[1]-(Z['marks'][0][q, 1].mean()-Z['t0'][1])/Z['s0']; q_ = X[part == 'head']; q_ = q_[np.abs(q_[:, 0]) > np.abs(q_[:, 0]).max()-.012]; w_ = cv2.resize(neck_and_behind(P[::4, ::4], N[::4, ::4], m[::4, ::4], h_([33, 263]), h_([152]), (q_[:, 1].mean(), q_[:, 2].mean())), (S, S), interpolation=cv2.INTER_LINEAR); lit = one_light(lit, P, w_).astype(np.float32); noted(NAME, shade_left_on_the_neck=shade_on(lit, w_)); del w_; deep_ = how.get('roots', .86); out = lit*(1-roots[..., None]*deep_)+hairc*roots[..., None]*deep_;          # `roots`: how much of the skin roots hide, less for fair and fine hair
    out = np.where(m[..., None], out, fill(cv2.resize(out, (2048, 2048), interpolation=cv2.INTER_AREA).astype(np.float32), cv2.resize(m.astype(np.float32), (2048, 2048), interpolation=cv2.INTER_AREA) >= 1).repeat(2, 0).repeat(2, 1)); O = ROOT+NAME+'/out/'; os.makedirs(O, exist_ok=True)
    c_ = Z['marks'][0][[61, 291]]; out = eased(out, P, m, np.c_[(c_[:, 0]-Z['t0'][0])/Z['s0']+top[0], top[1]-(c_[:, 1]-Z['t0'][1])/Z['s0']])
    n, h1 = relief(out.astype(np.float32), m, 9); n[..., :2] *= (1-roots[..., None]*.7); front = base[part == 'head'][:, 2].max(); mk = Z['marks'][0]; lips = np.clip((out[..., 0]-out[..., 1]-58)/22, 0, 1)*(np.abs(P[..., 1]-top[1]-(-(mk[[13, 14], 1].mean()-Z['t0'][1])/Z['s0'])) < .016)*(np.abs(P[..., 0]) < .034)*(P[..., 2] > X[part == 'head'][:, 2].max()-.06)
    glo = np.maximum((.13+.07*np.clip(1-np.abs(P[..., 0])/.045, 0, 1)*(P[..., 2] > X[part == 'head'][:, 2].max()-.06))*(1-.5*roots), lips*.33)+np.clip(h1*1.5, -.05, .05); save(out, O+'head_albedo.png', S); save((n*.5+.5)*255, O+'head_normal.png', S); save(np.dstack([glo*255, 255-255*roots, 255*roots]), O+'head_surface.png', 1024)
    eyeball(NAME, how)


def on_the_nape(P, cloth, neck, wide=.0016, below=.028, beside=.062):
    """1 where cloth lies on the nape, above the collar of any shirt, and a little round it: from `below` the joint of the neck upwards and `beside` it, metres. The rest of what is worn stays:
    nobody is bare under their clothes."""
    near = (np.abs(P[..., 0]-neck[0]) < beside) & (P[..., 1] > neck[1]-below) & (P[..., 2] < neck[2]+.01); return cv2.dilate((cloth & near).astype(np.uint8), np.ones((15, 15), np.uint8))*near


def trunk(NAME, how):
    """Skin below the neck, from the three pictures in swimwear, in the tone of the head. What is worn in them stays on, so nobody is ever bare."""
    from bake import layout, fill
    P0, a, masks, cams = body(NAME, how, 'swim', True); S = 2048; W = np.load(ROOT+NAME+'/wrap.npz', allow_pickle=True); X, F, part = W['X'], W['F'], W['part']; R = np.load(ROOT+NAME+'/head_raw.npz'); ab, ff = R['ab'], R['ff']; rest = np.ones(len(F), bool); rest[ff] = False; q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; img = (a*255).astype(np.float32); P, N, _, m = layout(P0, normals(P0, F), P0, F[rest], uv, uf[rest], S); N /= np.linalg.norm(N, axis=2, keepdims=True)+1e-9; scene = solid(P0, F); limbs = layout(P0, normals(P0, F), np.repeat(np.isin(part, ['arm', 'hand'])[:, None], 3, 1).astype(float), F[rest], uv, uf[rest], S)[2][..., 0] > .5; LUM = np.array([.3, .59, .11], np.float32); got = []
    masks = [m_ if h is None else m_ & ~nd.binary_dilation(h, iterations=7) for m_, h in zip(masks, hanging(a, masks))]          # hair over a back is no skin
    if how.get('clean'):          # the wall between the legs is no skin, and what the side shows of a strap lies elsewhere once the arms are raised
        lab_ = cv2.cvtColor(a, cv2.COLOR_BGR2LAB); wall_ = np.linalg.norm((lab_-np.median(np.hstack([lab_[:, :12], lab_[:, -12:]]), axis=1)[:, None])*[.7, 1.4, 1.4], axis=2) < 6; wall_ = nd.binary_dilation(nd.binary_opening(wall_, iterations=1), iterations=4); masks = [m_ & ~wall_ for m_ in masks]
        by_arm = np.zeros(m.shape, bool); by_arm[m] = cKDTree(P0[np.isin(part, ['arm'])]).query(P[m], distance_upper_bound=.09, workers=-1)[0] < .09
    for i, v in enumerate(VIEWS):
        c = cams[i]; ax = {'front': (P[..., 0], P[..., 2], [0, 0, 1]), 'back': (-P[..., 0], -P[..., 2], [0, 0, -1]), 'side': (P[..., 2], -P[..., 0], [-1, 0, 0])}[v]; k = c['far']/(c['far']-ax[1]); px = np.stack([c['shift'][0]+ax[0]*k*c['size'], c['shift'][1]-((P[..., 1]-c['eye'])*k+c['eye'])*c['size']], 2).astype(np.float32); eye = np.array(ax[2])*c['far']+[0, c['eye'], 0]; to = eye-P; to /= np.linalg.norm(to, axis=2, keepdims=True); face = (to*N).sum(2); on = m & (face > .15); hit = np.zeros(m.shape, bool); hit[on] = scene.run((P[on]+N[on]*.002).astype(np.float32), to[on].astype(np.float32)) >= 0
        ground = cv2.GaussianBlur(cv2.erode(masks[i].astype(np.uint8), np.ones((5, 5))).astype(np.float32), (0, 0), 1.2); C = cv2.remap(img, px[..., 0], px[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)[..., ::-1]; w = cv2.remap(ground, px[..., 0], px[..., 1], cv2.INTER_LINEAR); w = np.where(w > .97, w, 0)*on*~hit*(~limbs | cv2.erode(((C[..., 0] > C[..., 2]*1.12) & (C[..., 0] > 60)).astype(np.uint8), np.ones((7, 7))).astype(bool))*np.clip((face-.2)/.6, 0, 1)**2; w = w*~(by_arm & ~((C[..., 0] > C[..., 2]*1.12) & (C[..., 0] > 60))) if how.get('clean') and v == 'side' else w; got.append((C, w.astype(np.float32)))
    layout_trunk = layout(P0, normals(P0, F), np.repeat(np.isin(part, ['trunk', 'leg'])[:, None], 3, 1).astype(float), F[rest], uv, uf[rest], S)[2][..., 0]
    # what the lamps did to a body of one colour: brightness as a smooth function of the way the skin faces, taken out
    skin_ = lambda C: (C[..., 0] > C[..., 2]*1.12) & (C[..., 0] > 60); sh = lambda n: np.stack([np.ones(n.shape[:-1]), n[..., 0], n[..., 1], n[..., 2], n[..., 0]*n[..., 1], n[..., 1]*n[..., 2], n[..., 2]**2, n[..., 0]*n[..., 2], n[..., 0]**2-n[..., 1]**2], -1); flat = []
    for C, w in got: k = (w > .4) & skin_(C); b = np.linalg.lstsq(sh(N[k][::7]), np.log(C[k][::7]@LUM+4), rcond=None)[0]; f = sh(N)@b; f = f-np.median(f[k]); flat.append((C*np.exp(-f*how.get('unlit', .8))[..., None], w))
    ref = np.median(flat[0][0][(flat[0][1] > .4) & skin_(flat[0][0])], 0); flat = [(C*(ref/np.median(C[(w > .4) & skin_(C)], 0)), w) for C, w in flat]; full = sum(C*(w**2)[..., None] for C, w in flat)/np.maximum(sum(w**2 for C, w in flat), 1e-6)[..., None]; w = np.clip(np.max([w for C, w in flat], 0)*2, 0, 1)
    # the other half of the body: by place, since the picture of the body is not laid out in halves
    flip = np.array([-1., 1, 1]); idx = np.where(m); tree = cKDTree(P[idx][::3]); need = m & (w < .5); d, j = tree.query(P[need]*flip, workers=-1); src = tuple(i[::3][j] for i in idx); C2, w2 = np.zeros_like(full), np.zeros_like(w); C2[need] = full[src]; w2[need] = w[src]*(d < .006); own = np.clip(w*1.6, 0, 1); o2 = (1-own)*np.clip(w2*1.6, 0, 1); k = own+o2; print('seen: %.0f %% of the body, with the other half %.0f %%' % (100*(w > .5)[m].mean(), 100*(k > .5)[m].mean()))
    mix_ = (full*own[..., None]+C2*o2[..., None])/np.maximum(k, 1e-3)[..., None]; clean_ = cv2.erode((k > .15).astype(np.uint8), np.ones((5, 5)))          # an arm before the hip leaves its edge on it
    import bearing; clean_ = clean_*(1-on_the_nape(P, m & ~skin_(mix_), bearing.carried(X, P0, np.load(ROOT+NAME+'/rest.npz', allow_pickle=True)['J'][NAMES.index('Neck')]), .0016))          # what is worn in the picture may go up to the neck, and no collar hides it there
    K = fill(mix_, k*clean_).astype(np.float32); level_ = P[..., 1]; cloth = (k > .3) & ~skin_(mix_) & (level_ > P0[part == 'leg'][:, 1].max()-.35) & (level_ < P0[part == 'trunk'][:, 1].max()-.1) & np.isin(layout(P0, normals(P0, F), np.repeat((part == 'hand')[:, None], 3, 1).astype(float), F[rest], uv, uf[rest], S)[2][..., 0] < .1, True)
    for lo_ in np.arange(level_[cloth].min(), level_[cloth].max(), .01):          # a ring round the body at one height: where most of it is cloth, all of it is
        ring_ = m & (np.abs(level_-lo_-.005) < .005) & (layout_trunk > .5); c_ = cloth & ring_; s_ = ring_ & (k > .3) & skin_(mix_)
        if c_.sum() > 1.2*s_.sum(): fix = ring_ & ~cloth; K[fix] = np.median(mix_[c_], 0)
    k = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 4)
    # one tone with the head: read at the seam, running out over the body
    O = ROOT+NAME+'/out/'; H = cv2.GaussianBlur(np.asarray(Image.open(O+'head_albedo.png').convert('RGB')).astype(np.float32), (0, 0), 16); B_ = cv2.GaussianBlur(K, (0, 0), 6); at_ = lambda I, u: I[np.clip(((1-u[:, 1])*len(I)).astype(int), 0, len(I)-1), np.clip((u[:, 0]*len(I)).astype(int), 0, len(I)-1)]; u2 = (uv-ab[:2])/(ab[2:]-ab[:2]); fv, fu = F[ff].ravel(), uf[ff].ravel(); bv, bu = F[rest].ravel(), uf[rest].ravel(); both = np.intersect1d(fv, bv); one = lambda v, u: dict(zip(v, u)); hu, bu_ = one(fv, fu), one(bv, bu); go = np.zeros((len(X), 3)); hold = np.full(len(X), 1e-6); go[both] = np.log((at_(H, u2[[hu[v] for v in both]])+3)/(at_(B_, uv[[bu_[v] for v in both]])+3)); mean = np.median(go[both], 0); hold[both] = 1e3; print('the body becomes %s of its picture to go with the head' % np.exp(mean).round(2))
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    A = adjacency(F, len(X)); G = sp.diags(np.asarray(A.sum(1)).ravel())-A; hold = np.where(hold > 1, 1e3, 3e-3); go = sl.splu((sp.diags(hold)+G).tocsc()).solve(hold[:, None]*np.where(hold[:, None] > 1, go, mean)); T_ = layout(X, normals(X, F), go, F[rest], uv, uf[rest], S)[2]; T_ = fill(T_, m.astype(np.float32)); worn = cv2.GaussianBlur(((~skin_(K)) & (P[..., 1] > .5) & m).astype(np.float32), (0, 0), 1.5)[..., None]; out = K*np.exp(T_*(1-worn))
    out = cv2.resize(out.astype(np.float32), (4096, 4096), interpolation=cv2.INTER_CUBIC); m4 = cv2.resize(m.astype(np.uint8), (4096, 4096), interpolation=cv2.INTER_NEAREST) > 0; out = out*(1+pores(4096)[..., None]/255*.9); n, h1 = relief(out, m4, 9, 1.); save(out, O+'body_albedo.png', 4096); save((n*.5+.5)*255, O+'body_normal.png', 4096); save(np.dstack([.13*255+h1*200, np.full(h1.shape, 255.), h1*0]), O+'body_surface.png', 512)
    import mix; mix.look(NAME)


def field(path, rows, cols, i, j, edge=3):
    """One picture of a sheet of rows by columns, BGR, and its corner in the file."""
    a = cv2.imread(path); h, w = a.shape[0]//rows, a.shape[1]//cols; return a[i*h+edge:(i+1)*h-edge, j*w+edge:(j+1)*w-edge], np.array([j*w+edge, i*h+edge], float)


def sheet(NAME, name):
    """The sheet of that name, whatever it is packed as, or nothing."""
    return next((p for p in (ROOT+f'pictures/{NAME}/{name}.{e}' for e in ('png', 'webp', 'jpg')) if os.path.exists(p)), None)


# which field of which sheet shows a view, first come first served: (sheet, rows, columns, row, column), and the first guess how it is turned
SHOWN = {'left': ([('hair', 2, 2, 0, 0), ('angles', 2, 2, 0, 0)], [0, -1.5708, 0]), 'back, turned': ([('hair', 2, 2, 0, 1), ('hairline', 2, 3, 1, 2)], [0, 2.35, 0]),
         'back': ([('hair', 2, 2, 1, 0), ('hairline', 2, 3, 1, 1)], [0, 3.1416, 0]), 'above': ([('hair', 2, 2, 1, 1), ('hairline', 2, 3, 1, 0)], [1.0, 0, 0])}
NAPE = (4.72, .50, .41)          # the close picture of a nape is cropped at the top. Where it stands by the first person's: pixels to a metre and the middle of the head, in widths of the field


def view_of(NAME, name):
    """The picture a known view was solved in: BGR, and its corner in the file."""
    if name in ('front', 'turned', 'right'): a, cut, _ = panels(ROOT+f'pictures/{NAME}/face.png'); i = ('front', 'turned', 'right').index(name); return a[:, cut[i]:cut[i+1]], np.array([cut[i], 0], float)
    key = {'behind': 'back, turned'}.get(name, name); return next((field(sheet(NAME, q[0]), *q[1:]) for q in SHOWN[key][0] if sheet(NAME, q[0])), (None, None))


def seen_from(NAME, how):
    """Every picture that shows the hair: the image, who is in it, the hair, and the camera (turn, middle, pixels to a metre). face.png is solved already. The left side, the back from an angle, the back and the bowed head come from the sheets of SHOWN; their cameras are first guesses."""
    import hairmask, groom
    a, cut, masks = panels(ROOT+f'pictures/{NAME}/face.png'); Z = np.load(ROOT+NAME+'/face_fit.npz'); low = float(np.load(ROOT+NAME+'/wrap.npz', allow_pickle=True)['low']); out = []
    def hair_(q): import hairmask; p = hairmask.hair(q[..., ::-1].astype(np.float32)); m = p > .5; l, n = nd.label(m); m = l == 1+int(np.argmax(nd.sum(m, l, range(1, n+1)))); return nd.binary_fill_holes(m), p
    for i in range(3): h, p = np.zeros(a.shape[:2], bool), np.zeros(a.shape[:2], np.float32); h[:, cut[i]:cut[i+1]], p[:, cut[i]:cut[i+1]] = hair_(a[:, cut[i]:cut[i+1]]); out.append(dict(name=('front', 'three quarters', 'right')[i], img=a, sure=p, mask=masks[i], hair=h, r=Z[f'r{i}'], t=Z[f't{i}'].astype(float), s=float(Z[f's{i}']), solved=True))
    tall = lambda v: np.ptp(np.where(v['hair'])[0])
    for name, (places, turn) in SHOWN.items():
        q = next((q for q in places if sheet(NAME, q[0])), None)
        if q is None: continue
        q, img = q, field(sheet(NAME, q[0]), *q[1:])[0]; h, p = hair_(img); cloth = hairmask.classes(img[..., ::-1])[..., hairmask.CLOTH] > .5; m = (before_wall(img) | h) & ~(cloth & ~h); l, n = nd.label(m); m = l == 1+int(np.argmax(nd.sum(m, l, range(1, n+1)))); y, x = np.where(h); W_ = img.shape[1]; crop = name == 'back' and q[0] == 'hairline'
        s = NAPE[0]*W_ if crop else tall(dict(hair=h))/tall(out[2])*out[2]['s'] if name != 'above' else out[-1]['s']*(1. if out[-1]['img'].shape == img.shape and not out[-1].get('crop') else img.shape[0]/1254*2*.82*out[2]['s']/2055*1.2); s = float(s)
        if name == 'back, turned' and not .55 < s/out[2]['s']*504/img.shape[0] < .95: s = .74*out[2]['s']*img.shape[0]/504          # hair that runs out of the picture says nothing about its scale. On five other people a head stands that large in it
        out.append(dict(name=name, img=img, sure=p, mask=m, hair=h, r=rodrigues(T(turn)).numpy(), turn=turn, t=np.array([NAPE[1]*W_, NAPE[2]*W_]) if crop else np.array([(x.min()+x.max())/2, y.min()+.10*s]), s=s, solved=False, crop=crop))
        if crop:          # ears stand out on both sides of a nape: how far apart and how high they are gives the camera
            P_ = hairmask.classes(img[..., ::-1]); bare = (P_[..., hairmask.FACE]+P_[..., hairmask.BODY] > .5) & ~h; l, n = nd.label(bare); size = np.bincount(l.ravel()); bare = (l > 0) & (size[l] > 150); X_ = np.load(ROOT+NAME+'/wrap.npz', allow_pickle=True)['X']; e_ = groom.ears(); cols = np.where(bare.any(0))[0]
            if len(cols) and cols[0] > 5 and cols[-1] < W_-6:
                span = np.ptp(X_[e_, 0]); far_, top_ = float(Z['far']), Z['top']-[0, low, 0]; tip = X_[e_][np.abs(X_[e_, 0]).argmax()]; k_ = far_/(far_+(tip[2]-top_[2])); y_at = np.mean([np.where(bare[:, max(c-3, 0):c+4].any(1))[0].mean() for c in (cols[0]+4, cols[-1]-4)]); near_ = X_[e_][np.abs(X_[e_, 0]) > np.abs(X_[e_, 0]).max()-.003]; s = np.ptp(cols)/span/k_
                out[-1].update(s=float(s), t=np.array([cols[[0, -1]].mean(), y_at+(near_[:, 1].mean()-top_[1])*k_*s]), solved=True); print('nape: the ears are %.0f mm apart, one metre is %.0f pixels' % (span*1000, s))
    if len(out) > 3 and out[3]['name'] == 'left':          # the left side shows the face: laid over the right profile in a mirror, point on point
        v, w = out[3], out[2]; flipped = cv2.flip(v['img'], 1); W_ = flipped.shape[1]; m = landmarks(np.hstack([flipped]*3), [0, W_, 2*W_, 3*W_])[0]; M = Z['marks'][2]
        mir = np.diag([-1., 1, 1]); c, off_ = None, np.array([99.])
        if m is not None and np.isfinite(M).all(): c, off_ = groom.moved(w, M, m)
        if off_.mean() > 5:          # no face found in one of them, or another one: the skin itself, laid over
            x0, x1 = cut[2], cut[3]; y1 = min(int(M[152, 1]+.04*w['s']), a.shape[0]); y0 = max(int(M[[33, 263], 1].mean()-.075*w['s']), 0); x0 += int(.25*(x1-x0)); known = a[y0:y1, x0:x1]; z_ = .6; big = cv2.resize(flipped, None, fx=z_, fy=z_, interpolation=cv2.INTER_AREA);          # the known one is laid over it shrunk by 1 to 2.6
            H_, like = groom.same_view(big[..., ::-1].astype(np.float32), known[..., ::-1].astype(np.float32)); p_ = np.array([[60., 200], [400, 200], [200, 500], [450, 450]]); c, _ = groom.moved(w, p_+[x0, y0], (np.c_[p_, np.ones(4)]@H_.T)[:, :2]/z_); print('left side: laid over the right one in a mirror, alike by %.2f' % like)
        else: print('left side over the right one: %.1f mm between the points' % off_.mean())
        v.update(r=mir@c['r']@mir, t=np.array([W_-c['t'][0], c['t'][1]]), s=float(c['s']), solved=True)
    return out, Z['top']-[0, low, 0], float(Z['far'])


NAMED = {'front': 'front', 'three quarters': 'turned', 'right': 'right', 'left': 'left', 'back, turned': 'behind', 'back': 'back', 'above': 'above'}


def onto(P, v, top, far):
    q = (P-top)@v['r'].T; k = far/(far-q[..., 2]); return np.stack([v['t'][0]+q[..., 0]*k*v['s'], v['t'][1]-q[..., 1]*k*v['s']], -1)


def shell(NAME, how):
    """A captured head of hair that nobody captured: a shell round the skull, blown up until its outline fills that of the hair in every picture, with the pictures on it. Written like a scan, so that hair.py reads the strands off it and groom.py grows hair up to it."""
    if not os.path.exists(ROOT+NAME+'/out/head_albedo.png'): skin(NAME, how)
    every, top, far = seen_from(NAME, how); V7 = [v for v in every if v['name'] not in how.get('apart', [])]          # `apart`: views in which the hair is worn another way, a nape with the hair pinned up. They only serve the hairline
    W = np.load(ROOT+NAME+'/wrap.npz', allow_pickle=True); X, F, part = W['X'], W['F'], W['part']; hd = part == 'head'
    for v in V7:          # `tight`: hair tied back lies that close to the skull, in metres. What stands out further is a tail, and combed.py makes that
        v['tail'] = np.zeros(v['hair'].shape, bool)
        if how.get('tight'): c_ = np.zeros(v['hair'].shape, np.uint8); q_ = onto(X, v, top, far).round().astype(np.int32); [cv2.fillConvexPoly(c_, t_, 1) for t_ in q_[F[hd[F].all(1)]]]; near_ = nd.distance_transform_edt(c_ == 0) < how['tight']*v['s']; v['tail'] = v['hair'] & ~near_; v['hair'] = v['hair'] & near_; v['mask'] = v['mask'] & ~v['tail']; print(v['name'], 'hair in the tail: %.0f %%' % (100*v['tail'].sum()/max(v['tail'].sum()+v['hair'].sum(), 1)))
    J = np.load(ROOT+NAME+'/rest.npz', allow_pickle=True)['J']; eyes = np.stack([J[NAMES.index(n)] for n in ('RightEye', 'LeftEye')]); mid = np.array([0, eyes[0, 1]+.025, (X[hd][:, 2].max()+X[hd][:, 2].min())/2-.004])
    # `reach`: how far down hair is looked for, 1 is straight under the head. Hair on shoulders needs .88
    na, nl = 91, 180; el = np.linspace(-how.get('reach', .62)*np.pi/2, np.pi/2, na); az = np.linspace(-np.pi, np.pi, nl, endpoint=False); E, A_ = np.meshgrid(el, az, indexing='ij'); D = np.stack([np.sin(A_)*np.cos(E), np.sin(E), np.cos(A_)*np.cos(E)], -1).reshape(-1, 3); g = np.arange(na*nl).reshape(na, nl); G2 = np.roll(g, -1, 1); T_ = np.vstack([np.c_[g[:-1].ravel(), G2[:-1].ravel(), g[1:].ravel()], np.c_[G2[:-1].ravel(), G2[1:].ravel(), g[1:].ravel()]])
    from embreex.rtcore_scene import EmbreeScene; from embreex.mesh_construction import TriangleMesh; from scipy.optimize import least_squares
    sc = EmbreeScene(); bare = F[np.isin(part, ['head', 'neck'])[F].all(1)]; TriangleMesh(sc, X[bare].astype(np.float32)); hit = sc.run((mid+D*.4).astype(np.float32), (-D).astype(np.float32), output=True); R0 = np.where(hit['primID'] >= 0, .4-hit['tfar'], .08).reshape(na, nl); R0 = nd.gaussian_filter(R0, (1.5, 2), mode=('nearest', 'wrap')).ravel()
    lines = []
    for v in V7:          # only that part of the outline which is hair
        l, n = outline(v['mask'] | v['hair'], 1); near = cv2.dilate(v['hair'].astype(np.uint8), np.ones((9, 9)))[l[:, 1].astype(int).clip(0, v['hair'].shape[0]-1), l[:, 0].astype(int).clip(0, v['hair'].shape[1]-1)] > 0; edge_ = max(12, v['hair'].shape[1]//45) if v['hair'].shape[1] < 1000 else 4; near &= ~cv2.dilate(v['tail'].astype(np.uint8), np.ones((9, 9))).astype(bool)[l[:, 1].astype(int).clip(0, v['hair'].shape[0]-1), l[:, 0].astype(int).clip(0, v['hair'].shape[1]-1)]; near &= (l[:, 0] > edge_) & (l[:, 0] < v['hair'].shape[1]-edge_-1) & (l[:, 1] > edge_);          # where hair runs out of the picture is no outline
        sm = np.stack([nd.gaussian_filter1d(l[:, j], 7, mode='wrap') for j in (0, 1)], 1); lines.append((sm[near][::3], n[near][::3]))
    def rim(q, tri, shape):
        c = np.zeros(shape, np.uint8)
        for t_ in q[tri].round().astype(np.int32): cv2.fillConvexPoly(c, t_, 1)
        l, n = outline(c > 0, 1); d, k = cKDTree(q).query(l); u, w = np.unique(k, return_index=True); return u[d[w] < 6], n[w[d[w] < 6]]
    Rt, Dt, mt = T(R0), T(D), T(mid); up = np.clip((D[:, 1]+.35)/.6, 0, 1); start = T(.006+.020*up); off = start.clone()
    long_ = how.get('reach', .62) > .7          # long hair has further to go from the skull, and nothing says that it should stay near it
    def blow(use, steps, off, free):
        steps = int(steps*(2.2 if long_ else 1)); off = off.clone().requires_grad_(True); o = torch.optim.Adam([off], lr=.0016 if long_ else .0008); cam = [(T(v['r']), T(v['t']), v['s']) for v in V7]; tp = T(top)
        def look(p, i): r, t, s_ = cam[i]; q = (p-tp)@r.T; k = far/(far-q[:, 2]); return torch.stack([t[0]+q[:, 0]*k*s_, t[1]-q[:, 1]*k*s_], 1)
        for step in range(steps):
            p = mt+Dt*(Rt+off)[:, None]; q = {i: look(p, i) for i in use}
            if step % 20 == 0: R = {i: rim(q[i].detach().numpy(), T_, V7[i]['hair'].shape) for i in use}
            L = 0
            for i in use: u, n = R[i]; c, cn = lines[i]; v = q[i][torch.as_tensor(u)]; d, j = cKDTree(np.c_[v.detach().numpy(), n*30]).query(np.c_[c, cn*30]); e = ((v[torch.as_tensor(j)]-T(c))*T(cn)).sum(1)/cam[i][2]*1000; L = L+torch.nn.functional.huber_loss(e, torch.zeros_like(e), delta=8.)*3/len(use)
            f = (off*1000).view(na, nl); r_ = ((Rt+off)*1000).view(na, nl); L = L+.05*((r_-r_.mean(1, keepdim=True))**2*T(np.clip((el-1.25)/.3, 0, 1))[:, None]).mean()*na          # all meridians meet at the crown
            L = L+how.get('even_hair', .9)*(((f[1:]-f[:-1])**2).mean()*6+((torch.roll(f, -1, 1)-f)**2*T(np.cos(el))[:, None]).mean()*6)+(.0004 if long_ else .010)*((off-start)*1000).pow(2).mean()+(.012*((f-torch.flip(torch.roll(f, -1, 1), [1]))**2).mean() if not free else 0); o.zero_grad(); L.backward(); o.step(); off.data.clamp_(.003, how.get('off', .09))
        p = (mt+Dt*(Rt+off)[:, None]).detach().numpy().astype(float); print('outline of the hair off by mm:', ', '.join('%s %.1f' % (V7[i]['name'], 1000/V7[i]['s']*np.mean(cKDTree(onto(p, V7[i], top, far)[rim(onto(p, V7[i], top, far), T_, V7[i]['hair'].shape)[0]]).query(lines[i][0])[0])) for i in use), flush=True); return off.detach(), p
    off, p = blow([0, 1, 2], 220, off, False); new = [i for i, v in enumerate(V7) if not v['solved']]
    for turn_ in range(3 if new else 0):          # where the other cameras stood: head and hair laid into their outline, then the hair laid into all of them
        for i in new:
            v = V7[i]; whole_ = np.vstack([p, X]); tri = np.vstack([T_, bare+len(p)]); l, n = outline(v['mask'] | v['hair'], 2); y_max = np.where(v['mask'])[0].max(); keep = (l[:, 1] < y_max-.018*v['s']) & (l[:, 1] > 12) & (l[:, 0] > 12) & (l[:, 0] < v['hair'].shape[1]-13); l, n = l[keep], n[keep]; r0 = np.array(v['turn'], float); state = np.r_[v.get('now', r0), v['t'], np.log(v['s'])]; first = state.copy(); base_s = np.log(v.get('s0', v['s'])); v['s0'] = np.exp(base_s)
            put = lambda z: dict(r=rodrigues(T(z[:3])).numpy().astype(float), t=z[3:5], s=float(np.exp(z[5])))
            for _ in range(10):
                q = onto(whole_, put(state), top, far); u, nn = rim(q, tri, v['hair'].shape); d, j = cKDTree(np.c_[q[u], nn*30]).query(np.c_[l, n*30]); g = d < 60; pts = whole_[u[j[g]]]; f = lambda z: np.r_[((onto(pts, put(z), top, far)-l[g])*n[g]).sum(1)/np.sqrt(g.sum())*1., (z[:3]-r0)*np.array([8, 60, 200] if v.get('crop') else [4, 9, 14] if v['name'] != 'above' else [2, 10, 10])          # a nape close up is nearly round: nothing in its outline says how it leans
                         , (z[5]-base_s)*(60 if v.get('crop') else 25)]; state = least_squares(f, state, loss='soft_l1', f_scale=2.).x
            v.update(put(state)); v['now'] = state[:3]
        off, p = blow(list(range(len(V7))), 160, off, True)
    if not new and len(V7) > 3: off, p = blow(list(range(len(V7))), 160, off, True)          # all cameras known already
    for i in new: v = V7[i]; print('camera', v['name'], 'turned', np.degrees(v['now']).round(), 'guessed', np.degrees(v['turn']).round(), 'one metre is %.0f pixels, guessed %.0f' % (v['s'], v['s0']))
    np.savez(ROOT+NAME+'/views.npz', mid=mid, el=el, az=az, skull=R0.reshape(na, nl), hair=(R0+off.numpy()).reshape(na, nl), top=top, far=far, **{f'{k}_{NAMED[v["name"]]}': np.asarray(v[k], float) for v in every for k in ('r', 't', 's')})          # for groom.py: skull and hair as distances from one middle, and where each camera stood
    # finer, and each point asked: does the camera that looks straight at it see hair there?
    K = 4; fine = lambda f: cv2.resize(np.hstack([f, f[:, :1]]).astype(np.float32), (nl*K+1, (na-1)*K+1), interpolation=cv2.INTER_LINEAR); r = fine((R0+off.numpy()).reshape(na, nl)); ma, ml = r.shape; el2, az2 = np.linspace(el[0], el[-1], ma), np.linspace(-np.pi, np.pi, ml); E2, A2 = np.meshgrid(el2, az2, indexing='ij'); D2 = np.stack([np.sin(A2)*np.cos(E2), np.sin(E2), np.cos(A2)*np.cos(E2)], -1); V = mid+D2*r[..., None]; g = np.arange(ma*ml).reshape(ma, ml); Fh = np.vstack([np.c_[g[:-1, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, :-1].ravel()], np.c_[g[:-1, 1:].ravel(), g[1:, 1:].ravel(), g[1:, :-1].ravel()]]); vv = V.reshape(-1, 3); Nn = normals(vv, Fh); Nn = Nn if (Nn*D2.reshape(-1, 3)).sum(1).mean() > 0 else -Nn
    SZ = 4096; tall_ = SZ//2; im = lambda f: cv2.resize(f.astype(np.float32), (SZ, tall_), interpolation=cv2.INTER_LINEAR)[::-1]; P, N = im(V), im(Nn.reshape(ma, ml, 3)); N = N/(np.linalg.norm(N, axis=2, keepdims=True)+1e-9); got, skinw, hairw = [], np.zeros((tall_, SZ), np.float32), np.zeros((tall_, SZ), np.float32); LUM = np.array([.3, .59, .11], np.float32)
    for i, v in enumerate(V7):
        # `dim`: what shines through between the strands is the ground, not hair
        px = onto(P, v, top, far).astype(np.float32); eye = top+np.array([0, 0, far])@v['r']; to = eye-P; to /= np.linalg.norm(to, axis=2, keepdims=True); face = (to*N).sum(2); w = np.clip((face-.10)/.7, 0, 1)**2; C = cv2.remap(v['img'], px[..., 0], px[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)[..., ::-1]; dim = cv2.erode((v['hair'] & (v['sure'] > .85) & (cv2.erode(v['mask'].astype(np.uint8), np.ones((15, 15))) > 0)).astype(np.uint8), np.ones((3, 3))).astype(np.float32); h = cv2.remap(cv2.GaussianBlur(v['hair'].astype(np.float32), (0, 0), 1.5), px[..., 0], px[..., 1], cv2.INTER_LINEAR); inside = cv2.remap(np.ones(v['hair'].shape, np.float32), px[..., 0], px[..., 1], cv2.INTER_LINEAR) > .99; got.append((C, (w*h*inside*cv2.remap(dim, px[..., 0], px[..., 1], cv2.INTER_LINEAR)).astype(np.float32)))
        if v['name'] != 'above': hairw = np.maximum(hairw, w*inside*(h > .5)); skinw = np.maximum(skinw, w*inside*(h <= .5))
    from bake import fill
    ref = np.median(got[0][0][got[0][1] > .4], 0); got = [(C*((ref/np.maximum(np.median(C[w > .4], 0), 4))**.8).astype(np.float32), w) for C, w in got]; best = np.max([w for C, w in got], 0); share = [cv2.GaussianBlur(((w >= best-1e-6) & (w > .02)).astype(np.float32), (0, 0), 7)*(w > .01) for C, w in got]; full = sum(C*s_[..., None] for (C, w), s_ in zip(got, share))/np.maximum(sum(share), 1e-4)[..., None]; w = best          # one picture at each place: the strands of two do not agree
    back = lambda x: x[:, ::-1]; own = np.clip(w/.10, 0, 1); w2 = back(w); o2 = (1-own)*np.clip(w2/.12, 0, 1); k = own+o2; tone = np.median(full[w > .5], 0); C = (full*own[..., None]+back(full)*o2[..., None])/np.maximum(k, 1e-3)[..., None]; pad = lambda x: np.vstack([x, x]); C = fill(pad(C), pad(np.clip(k, 0, 1)*(k > .3)))[:tall_]; print('hair seen: %.0f %%, with the other half %.0f %% of the shell; its colour %s' % (100*(w > .10).mean(), 100*(k > .5).mean(), tone.round()))
    say = np.where(np.maximum(hairw, skinw) > .06, hairw > skinw, np.where(np.maximum(back(hairw), back(skinw)) > .06, back(hairw) > back(skinw), True)); v = V7[2]; prof = np.where(v['hair'][:, np.where(v['hair'].any(0))[0][0]:int(np.quantile(np.where(v['hair'].any(0))[0], .45))].any(1))[0]; nape = float(top[1])-(np.quantile(prof, .985)-v['t'][1])/v['s']; say &= P[..., 1] > nape-.004; say = cv2.medianBlur(say.astype(np.uint8), 21)
    for on_ in (1, 0):          # no islands of hair on a cheek, no bald specks
        n_, l_, st_, _ = cv2.connectedComponentsWithStats((say == on_).astype(np.uint8)); say[np.isin(l_, [i for i in range(1, n_) if st_[i, 4] < 60000])] = 1-on_
    lab_h = cv2.remap(say[::-1].astype(np.float32), ((A2+np.pi)/(2*np.pi)*(SZ-1)).astype(np.float32), ((E2-el2[0])/(el2[-1]-el2[0])*(tall_-1)).astype(np.float32), cv2.INTER_NEAREST).ravel() > .5
    # one picture for shell and head, as a scan has it
    q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; R = np.load(ROOT+NAME+'/head_raw.npz'); ab, ff = R['ab'], R['ff']; u2 = np.clip((uv-ab[:2])/(ab[2:]-ab[:2]), 0, 1); pic = np.zeros((SZ, SZ, 3), np.float32); pic[:tall_] = C; pic[tall_:, :tall_] = np.asarray(Image.open(ROOT+NAME+'/out/head_albedo.png').convert('RGB').resize((tall_, tall_), Image.LANCZOS)); th = np.c_[((A2+np.pi)/(2*np.pi)).ravel(), .5+.5*((E2-el2[0])/(el2[-1]-el2[0])).ravel()].clip(1e-4, 1-1e-4); tb = u2*.5
    on = lab_h[Fh].any(1); fh = Fh[on]; v = np.vstack([vv, X]); f = np.vstack([fh, F[ff]+len(vv)]); t = np.vstack([th, tb]); g_ = np.vstack([fh, uf[ff]+len(th)]); lab = np.r_[np.where(lab_h, 1, 0), np.zeros(len(X), int)]; use = np.unique(f); again = np.full(len(v), -1); again[use] = np.arange(len(use)); v, f, lab = v[use], again[f], lab[use]
    stem = settings(NAME)['stem']; save(pic, ROOT+f'{NAME}/{stem}_u0_v0_diffuse.png', SZ); Image.open(ROOT+f'{NAME}/{stem}_u0_v0_diffuse.png').save(ROOT+NAME+'/color8k.jpg', quality=95); np.savez(ROOT+NAME+'/scan.npz', v=v.astype(np.float32), t=t.astype(np.float32), f=f.astype(np.int32), g=g_.astype(np.int32)); np.save(ROOT+NAME+'/labels2.npy', lab); np.save(ROOT+NAME+'/labels.npy', lab); m = np.full((478, 3), np.nan); m[468:473], m[473:478] = eyes; np.savez(ROOT+NAME+'/fine.npz', scan=m); print('nape at %.3f, top of the hair %.3f, crown of the skull %.3f' % (nape, v[lab == 1][:, 1].max(), X[:, 1].max()))
    import gl; tx = gl.tex(Image.fromarray(np.clip(pic, 0, 255).astype(np.uint8))); me = gl.mesh(v, f, normals(v, f), t=t, g=g_, tx=tx, lit=.15); gl.sheet([gl.draw([me], y, mid, .17, (560, 640), p) for y, p in ((0, 0), (1.57, 0), (-1.57, 0), (2.35, 0), (3.14, 0), (0, 1.0))], 'picture_hair.png')


if __name__ == '__main__':
    NAME = sys.argv[1]; HOW = settings(NAME)['picture']
    for step in sys.argv[2:] or ['body', 'head', 'whole', 'skin', 'trunk']: print('==', step); globals()[step](NAME, HOW)
