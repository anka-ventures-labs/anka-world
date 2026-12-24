"""Plain trainers on everybody's feet: python shoes.py

The shoe is Shopify's "Materials Variants Shoe" out of the Khronos glTF samples
(CC BY 4.0, logos excluded from the licence). Its side stripes, heel patch with
the mark, and pull loops are left off, and its colours are turned into
light greys that take a dye. It is scaled to the length and breadth of each foot
and stood so that the bare sole lies on its insole.

Writes $ATUM_HUMANS/shod/plimsoll.*, and NAME/worn_shod_plimsoll.npz for everybody.
"""
import hashlib, io, struct, sys, urllib.request
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scan import *
from rig import *
from fit import transfer
import cv2
FROM = 'https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/MaterialsVariantsShoe/glTF-Binary/MaterialsVariantsShoe.glb'; HASH = 'e1d7cb190382111e5a5b37b51e9a7f007f7eb2ab1b6185e0188e8d0a0d1265a7'
METRES = .14893949; INSOLE = -.046          # of the file's own units, and the height of the insole in the shoe
OUT = ROOT+'shod/'


def read():
    p = OUT+'shoe.glb'; os.makedirs(OUT, exist_ok=True)
    if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(FROM, timeout=120).read())
    b = open(p, 'rb').read(); assert hashlib.sha256(b).hexdigest() == HASH, 'not the file this was made for'; n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); body = b[28+n:]
    def get(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a['componentType']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; at, size = v.get('byteOffset', 0)+a.get('byteOffset', 0), c*np.dtype(t).itemsize; step = v.get('byteStride') or size
        return np.frombuffer(np.frombuffer(body, np.uint8, (a['count']-1)*step+size, at)[np.arange(a['count'])[:, None]*step+np.arange(size)].tobytes(), t).reshape(-1, c)
    p = j['meshes'][0]['primitives'][0]; q = p['attributes']; pics = {i['name']: np.asarray(Image.open(io.BytesIO(body[j['bufferViews'][i['bufferView']]['byteOffset']:][:j['bufferViews'][i['bufferView']]['byteLength']])).convert('RGB')).astype(np.float32) for i in j['images']}
    return get(q['POSITION']).astype(float)*METRES, get(q['TEXCOORD_0']).astype(float), get(p['indices']).reshape(-1, 3).astype(int), pics


def pieces(V, F):
    """Which loose part of the shoe each triangle belongs to."""
    u, b = np.unique(np.round(V, 6), axis=0, return_inverse=True); T = b.ravel()[F]; return connected_components(sp.csr_matrix((np.ones(2*len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(u),)*2), False)[1][T[:, 0]]


def plain(V, uv, F, pics):
    """The parts that stay, and the colours without anybody's mark."""
    c = pieces(V, F); keep, lace = np.zeros(len(F), bool), np.zeros(len(F), bool)
    for i in range(c.max()+1):
        k = c == i; q = V[F[k]].reshape(-1, 3); size = np.ptp(q, axis=0); mid = q.mean(0); stripe = size[2] < .025 and size[1] > .025 and abs(mid[2]) > .03 and k.sum() < 700; loop = k.sum() in (920, 2760); patch = q[:, 0].max() < -.09 and k.sum() < 1000; keep[k] = not (stripe or loop or patch); lace[k] = keep[k][0] and k.sum() < 1000
    C = pics['diffuseBeach.jpg']; L = C@np.array([.2126, .7152, .0722], np.float32)/255; h = L.shape[0]; mask = lambda f: (lambda m: [cv2.fillConvexPoly(m, np.round(uv[t]*h*16).astype(np.int32), 1, cv2.LINE_8, 4) for t in f] and m)(np.zeros((h, h), np.uint8)) > 0
    knit = (np.ptp(C, axis=2) > 18); G = np.where(knit, .80*L/np.median(L[knit]), np.where(L > .6, .86*L/np.median(L[L > .6]), L*1.6)); G = np.where(cv2.dilate(mask(F[lace]).astype(np.uint8), np.ones((9, 9))) > 0, .84*(1+(L-cv2.GaussianBlur(L, (0, 0), 6))), G); return keep, (np.repeat(G[..., None], 3, 2)*[250, 249, 246]).clip(0, 255)


def unmarked(n):
    """The relief of the sole without the raised word on its side: the same foam from beside it."""
    n = n.copy(); n[745:995, 1730:1840] = n[745:995, 1615:1725]; n[950:1020, 1730:1800] = n[870:940, 1730:1800]; return n


def shod(b, V, keep_points):
    """The right shoe of this body, metres, in the rest pose: x of the shoe runs from heel to toe."""
    X, part, J = b['X'], b['part'], b['J']; f = X[(part == 'foot') & (X[:, 0] < 0) & (X[:, 1] < .09)]; flat = f[f[:, 1] < .035]; heel, toe = flat[flat[:, 2] < np.quantile(flat[:, 2], .12)].mean(0), flat[flat[:, 2] > np.quantile(flat[:, 2], .80)].mean(0); way = toe-heel; way[1] = 0; way /= np.linalg.norm(way); side = np.cross([0, 1., 0], way)
    s = f@way; w = f@side; long, wide = np.ptp(s), np.ptp(w); k = (long+.012)/.280; kw = np.clip((wide+.006)/(.094*k), .92, 1.12); mid = (V[keep_points].max(0)+V[keep_points].min(0))/2; x, y, z = V[:, 0]-mid[0], V[:, 1]-INSOLE, V[:, 2]-mid[2]
    return np.outer(x*k+(s.max()+s.min())/2, way)+np.outer(-z*k*kw+(w.max()+w.min())/2, side)+np.outer(y*k, [0, 1., 0]), k, kw


if __name__ == '__main__':
    V, uv, F, pics = read(); keep, C = plain(V, uv, F, pics); relief = unmarked(pics['normal.jpg']); F = F[keep]; use = np.unique(F); print('%d of %d triangles stay' % (keep.sum(), len(keep))); again = np.zeros(len(V), int); again[use] = np.arange(len(use)); V, uv, F = V[use], uv[use], again[F]; uv = np.c_[uv[:, 0], 1-uv[:, 1]]
    Image.fromarray(C.round().astype(np.uint8)).save(OUT+'plimsoll.jpg', quality=95); Image.fromarray((C*.62/.80).round().clip(0, 255).astype(np.uint8)).save(OUT+'plimsoll_plain.jpg', quality=95); n = relief; Image.fromarray(np.dstack([n[..., 0], n[..., 1], np.full(n.shape[:2], 255.)]).round().astype(np.uint8)).save(OUT+'plimsoll_relief.png')
    for name in whom(json.load(open(os.path.join(HERE, 'library.json')))['bodies']).values():
        r = np.load(ROOT+name+'/rest.npz', allow_pickle=True); b = {k: r[k] for k in ('X', 'F', 'part', 'B', 'J')}; R, k, kw = shod(b, V, np.arange(len(V))); flip = np.array([-1, 1, 1.]); T = np.vstack([F, F[:, ::-1]+len(V)]); P = np.vstack([R, R*flip]); a = P[T]; vol = np.einsum('ij,ij->i', a[:, 0], np.cross(a[:, 1], a[:, 2])).sum(); T = T if vol > 0 else T[:, ::-1]
        first, back = np.unique(np.round(P, 6), axis=0, return_index=True, return_inverse=True)[1:]; back = back.ravel(); N = normals(P[first], back[T])[back]; W = transfer(P[first], back[T], b['X'], b['F'], b['B'], np.isin(b['part'], ['foot', 'leg']), far=.2)[0][back]; hide = b['part'] == 'foot'
        np.savez_compressed(ROOT+name+'/worn_shod_plimsoll.npz', V=P, N=N, W=W, F=T, uv=np.vstack([uv, uv]), cover=hide, rim=np.where(hide, .05, 0.)); print(name, 'scale %.3f, breadth %.3f, sole %.0f mm thick under the foot' % (k, kw, -1000*P[:, 1].min()))
