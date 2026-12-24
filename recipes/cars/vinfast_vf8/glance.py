"""A quick look without a graphics program: meshes or sheets through a photograph's camera, shaded by what they would mirror.
glance.py WHAT.pkl OUT.jpg VIEW[:x0,y0,x1,y1] ..."""
from kit import *
import pickle, sys, cv2
import sheets

COL = {"paint": (0.62, 0.45, 0.20), "black": (0.05,) * 3, "trim": (0.16,) * 3, "chrome": (0.75,) * 3, "silver": (0.7,) * 3, "rubber": (0.10,) * 3, "rim": (0.7,) * 3, "tail": (0.12, 0.10, 0.7), "brake": (0.12, 0.10, 0.8), "reflector": (0.1, 0.08, 0.6), "drl": (0.95, 0.95, 0.9), "beam": (0.8, 0.8, 0.8)}
GLASS = ("windscreen", "rearscreen", "roof", "tint", "pane-l", "pane-r")


def view(name):
    if name in K:
        return K[name]
    a, b = dict(front=((0, 1.1, -9), (0, 0.8, 0)), rear=((0, 1.1, 9), (0, 0.8, 0)), side=((9, 1.0, 0), (0, 0.8, 0)), fq=((4.6, 1.6, -5.6), (0, 0.72, 0)), rq=((4.6, 1.6, 5.6), (0, 0.72, 0)), up=((3, 5.5, -4), (0, 0.6, 0)), low=((3.2, 0.5, -4.4), (0.2, 0.6, -0.8)))[name]
    return Cam(Camera.rough(a, b, 1500, (1280, 720)).c, (1280, 720))


def draw(H, cam, scale=1.0, edges=False):
    w, h = int(cam.size[0] * scale), int(cam.size[1] * scale)
    im = np.full((h, w, 3), 235, np.uint8)
    V, Z, C = [], [], []
    for (part, fin), M in H.items():
        for v, n, f in M:
            q, z = cam.project(v)
            c = v[f].mean(1)
            to = cam.place - c
            to /= np.linalg.norm(to, axis=1)[:, None]
            g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            k = ((g * to).sum(1) > 0) & (z[f].min(1) > 0.1)
            m = n[f].mean(1)
            m /= np.linalg.norm(m, axis=1)[:, None] + 1e-9
            nv = (m * to).sum(1)
            r = 2 * nv[:, None] * m - to
            sky = np.where(r[:, 1] > 0.02, 0.55 + 0.45 * np.clip(r[:, 1], 0, 1), 0.18 + 0.1 * np.clip(-r[:, 1], 0, 1))
            sky = sky * (0.85 + 0.15 * np.sin(r[:, 1] * 22))
            sh = 0.35 + 0.65 * np.clip(m @ A([0.25, 0.9, -0.3]), 0, 1)
            base = A(COL.get(fin, (0.05,) * 3 if fin in GLASS else (0.4,) * 3))
            mir = 0.7 if fin in ("chrome",) else 0.05 if fin in ("trim", "rubber") else 0.10 + 0.6 * (1 - np.clip(nv, 0, 1)) ** 4 + (0.22 if fin in GLASS or fin in ("paint", "black") else 0)
            col = base * sh[:, None] + (sky * mir)[:, None]
            V.append(q[f][k] * scale), Z.append(z[f][k].mean(1)), C.append((np.clip(col[k], 0, 1) ** 0.6 * 255).astype(int))
    V, Z, C = np.concatenate(V), np.concatenate(Z), np.concatenate(C)
    lim = (np.abs(V) < 8000).all((1, 2))
    for i in np.argsort(-Z):
        if lim[i]:
            cv2.fillConvexPoly(im, np.int32(V[i] * 16), C[i].tolist(), cv2.LINE_8, 4)
    return im


def plain(D):
    H = {}
    for n, S in D.items():
        a, b = S.shape
        i = np.arange(a * b).reshape(a, b)
        f = np.r_[np.c_[i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel()], np.c_[i[:-1, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()]]
        if (np.cross(S.P[f[:, 1]] - S.P[f[:, 0]], S.P[f[:, 2]] - S.P[f[:, 0]]) * S.N[f[:, 0]]).sum() < 0:
            f = f[:, ::-1]
        fin = "black" if n in ("screen", "window") else "paint"
        H["body", fin] = H.get(("body", fin), []) + [(S.P, S.N, f), (S.P * [-1, 1, 1], S.N * [-1, 1, 1], f[:, ::-1])]
    return H


if __name__ == "__main__":
    D = pickle.load(open(sys.argv[1], "rb"))
    H = D if isinstance(next(iter(D)), tuple) else plain(D)
    out = []
    pics = Path(os.environ.get("PICS", WORK / "img"))
    for a in sys.argv[3:]:
        n, _, box = a.partition(":")
        c = view(n)
        s = min(1, 1000 / c.size[0])
        im = draw(H, c, s)
        if n in K:
            ph = cv2.resize(cv2.imread(str(pics / (n + ".png"))), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_AREA)
            g = cv2.Canny(im, 60, 140)
            ov = ph.copy()
            ov[g > 0] = (40, 40, 255)
            if box:
                x0, y0, x1, y1 = [int(float(q) * s) for q in box.split(",")]
                ph, im, ov = ph[y0:y1, x0:x1], im[y0:y1, x0:x1], ov[y0:y1, x0:x1]
            im = np.hstack([im, ov])
        out.append(im)
    w = max(i.shape[1] for i in out)
    cv2.imwrite(sys.argv[2], np.vstack([cv2.copyMakeBorder(i, 0, 4, 0, w - i.shape[1], cv2.BORDER_CONSTANT) for i in out]), [1, 88])
