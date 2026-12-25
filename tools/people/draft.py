"""A pack of pictures becomes the settings that the makers of a person start from: python draft.py PACK [NAME ...]

PACK is a folder or a zip with cast.json (somebody's id, name, measures in centimetres, and which sheet shows what) and the
sheets themselves, see README.md, "A person out of pictures". For everybody in it, or for those named, this files the sheets in
pictures/NAME with their hashes, enters the measures in pictures/cast.json, and writes a first NAME.json: height, eyes and head
from the measures, the ear and the kind of hair from the pictures. So nobody has to lay a grid over a picture.

What it cannot see it says and leaves out. It never changes a value that is there already, and never a sheet that differs from
the one on file. Then: picture.sh NAME.
"""
import hashlib, io, json, os, sys, zipfile
import numpy as np
from dress import built_like
from scipy import ndimage as nd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans'), '')
FACE, HAIR = 3, 1          # of hairmask.classes
SHEETS = {'face': 'face', 'suit': 'suit', 'swim': 'swim', 'body': 'body', 'angles': 'angles', 'hair': 'hairline', 'detail': 'detail', 'fit': 'fit'}          # as a pack calls them, as the makers do
NEEDED = ('face', 'suit', 'swim', 'hair', 'angles')
START = {'uv_mouth': [.425, .335, .575, .445], 'lash': .8, 'stem': 'pictures', 'teeth': {'show': 2.3, 'shade': [77, .8, 14]}, 'drape': {'top': .012}}


class Pack:
    """The files of a folder or a zip by their plain names, wherever in it they lie. Nothing is unpacked."""
    def __init__(s, path):
        if os.path.isdir(path): s.at = {n: os.path.join(d, n) for d, _, ns in os.walk(path) for n in ns}; s.read = lambda n: open(s.at[n], 'rb').read()
        else: z = zipfile.ZipFile(path); s.at = {i.filename.rsplit('/', 1)[-1]: i for i in z.infolist() if not i.is_dir() and i.file_size < 1 << 26}; s.read = lambda n: z.read(s.at[n])
        s.people = [p for p in found(json.loads(s.read('cast.json'))) if any(v in s.at for v in p.get('sheets', {}).values())]


def found(x):
    """Everybody in a cast.json, however deep they lie: what has an id and targets."""
    if isinstance(x, dict) and 'id' in x and 'targets' in x: return [x]
    return [p for v in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else ()) for p in found(v)]


def key(person): n = person['id'].split('-', 1)[-1].lower(); return ''.join(c for c in n if c.isascii() and c.isalnum())


def filed(pack, person, to):
    """Copies the sheets of somebody. A sheet on file that is another picture stays, and is an error. Returns lines of `hash  NAME/sheet.png`."""
    name, out = key(person), []; missing = [k for k in NEEDED if person['sheets'].get(k) not in pack.at]
    if missing: raise SystemExit(f"{name}: no sheet for {', '.join(missing)}")
    os.makedirs(os.path.join(to, name), exist_ok=True)
    for k, n in SHEETS.items():
        if person['sheets'].get(k) not in pack.at: continue
        b = pack.read(person['sheets'][k]); p = os.path.join(to, name, n+'.png'); h = hashlib.sha256(b).hexdigest()
        if b[:8] != bytes([137, 80, 78, 71, 13, 10, 26, 10]): raise SystemExit(f'{name}: {n} is no PNG')
        if os.path.exists(p) and hashlib.sha256(open(p, 'rb').read()).hexdigest() != h: raise SystemExit(f'{name}: another {n}.png is on file. Move it away first, or keep it')
        open(p, 'wb').write(b); out.append(f'{h}  {name}/{n}.png')
    return out


def start(person, seen):
    """A first NAME.json: what the measures say, and what was `seen` in the pictures."""
    t = person['targets']; d = json.loads(json.dumps(START)); d['picture'] = {'sheet': person['id'], 'stature': t['height_cm']/100, 'like': person.get('like') or built_like(t), 'hair': .035, 'head': 1.1, 'views': [3, 5, 3], 'sheet_weight': 1.5, 'pupils': round(t['ipd_mm']/1000, 4)}
    if seen.get('eyes') and abs(seen['eyes']/t['ipd_mm']-1) > .04: k = seen['eyes']/t['ipd_mm']; d['picture'].update(instead={'ipd_mm': round(seen['eyes'], 1), 'head_cm': round(t['head_cm']*k, 1)}, pupils=round(seen['eyes']/1000, 4))
    if seen.get('ear'): d['picture']['ear'] = [round(v) for v in seen['ear']]
    return d


def kept(old, new):
    """The old settings with what they lack out of the new."""
    return {**new, **{k: kept(v, new[k]) if isinstance(v, dict) and isinstance(new.get(k), dict) else v for k, v in old.items()}}



def ear_box(c):
    """Classes of a profile that looks to the right -> (x0, y0, x1, y1) of the ear in its pixels, or None where hair covers it.
    To the model an ear is part of the face: it is what stands back behind the cheek."""
    h = c.shape[0]; face = nd.binary_closing(c.argmax(-1) == FACE, iterations=max(3, h//130)); l, n = nd.label(face)
    if not n: return None
    size = np.bincount(l.ravel()); size[0] = 0; face = size[l] > .012*size.max()          # a loose strand cuts a face in pieces
    rows = np.flatnonzero(face.any(1)); top, low = rows[0], rows[-1]; tall = low-top; back = nd.median_filter(np.where(face.any(1), face.argmax(1), 10*h).astype(float), 5); a, b = int(top+.25*tall), int(top+.72*tall); y = a+int(np.argmin(back[a:b])); x = back[y]
    front = np.array([face[r].nonzero()[0].max() if face[r].any() else 0 for r in range(h)]); deep = float(np.median(front[a:b])-x); y0 = y1 = y
    while y0 > top and back[y0-1] < x+.20*deep: y0 -= 1
    while y1 < low and back[y1+1] < x+.15*deep: y1 += 1
    high = min(y1-y0, .40*deep)*1.08; behind = c[y0:y1+1, max(int(x)-12, 0):int(x)].argmax(-1); return None if deep < .60*tall and high/tall > .3 and (behind == HAIR).mean() > .9 and not _lobe(face, back, x, y0, y1) else tuple(float(v) for v in (x, y0, x+.70*high, y0+high))


def _lobe(face, back, x, y0, y1):
    """Whether the edge comes forward again above and below, as it does round an ear and not along hair that hangs over a cheek."""
    up, down = back[max(y0-6, 0)]-x, back[min(y1+6, len(back)-1)]-x; return up > .25*(y1-y0) and down > .25*(y1-y0)


def head_size(marks, tall_px, tall_cm):
    """From the points of a face in a picture of the whole body: how far the pupils are apart in millimetres, when somebody `tall_cm` tall is `tall_px` high."""
    return float(np.linalg.norm(marks[468]-marks[473])/tall_px*tall_cm*10)


def pictured_eyes(name, stature, hair=.035):
    """Millimetres between the pupils in the pictures of the whole body, or None. Sheets and pictures often disagree on how big a head is, and it is the pictures one knows somebody by: a head a tenth too big makes shoulders look narrow."""
    import cv2, mediapipe as mp; from PIL import Image; from mediapipe.tasks.python import vision, BaseOptions
    D = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=ROOT+'work/data/face.task'), min_face_detection_confidence=.2, min_face_presence_confidence=.2)); got = []
    for k in ('suit', 'swim'):
        a = np.asarray(Image.open(ROOT+f'pictures/{name}/{k}.png').convert('RGB')); a = a[:, :a.shape[1]//3]; m = np.abs(a.astype(float)-np.median(a[:40, :40].reshape(-1, 3), 0)).sum(2) > 40; y = np.flatnonzero(m.sum(1) > 8); high = y[-1]-y[0]; x = np.flatnonzero(m[y[0]:y[0]+high//11].any(0)); at = max(x[0]-20, 0), max(y[0]-10, 0); q = cv2.resize(a[at[1]:y[0]+high//6, at[0]:x[-1]+20], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC); r = D.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=q.copy())).face_landmarks
        if r: got.append(head_size(np.array([[l.x*q.shape[1], l.y*q.shape[0]] for l in r[0]])/4, high, (stature+hair)*100))
    return float(np.mean(got)) if got else None


def look(name, stature):
    """What the pictures of somebody say, and what they do not."""
    from PIL import Image; import hairmask; a = np.asarray(Image.open(ROOT+f'pictures/{name}/face.png').convert('RGB')).astype(np.float32); w = a.shape[1]; x = w*2//3; os.chdir(ROOT+'work'); box = ear_box(hairmask.classes(a[:, x:])); return {'ear': box and (box[0]+x, box[1], box[2]+x, box[3]), 'eyes': pictured_eyes(name, stature)}


if __name__ == '__main__':
    pack = Pack(sys.argv[1]); who = [p for p in pack.people if not sys.argv[2:] or key(p) in sys.argv[2:]]; at = ROOT+'pictures/'; os.makedirs(at, exist_ok=True); sheet = json.load(open(at+'cast.json')) if os.path.exists(at+'cast.json') else {'characters': []}; known = {p['id']: p for p in found(sheet)}; lines = []
    if not who: raise SystemExit('Nobody of that name in '+sys.argv[1]+': '+', '.join(key(p) for p in pack.people))
    for p in who:
        name = key(p); lines += filed(pack, p, at)
        if p['id'] in known and known[p['id']]['targets'] != p['targets']: raise SystemExit(name+': other measures are on file for '+p['id'])
        if p['id'] not in known: next(v for v in sheet.values() if isinstance(v, list) and (not v or isinstance(v[0], dict) and 'id' in v[0])).append(p)
        seen = look(name, p['targets']['height_cm']/100); f = os.path.join(HERE, name+'.json'); new = start(p, seen); new = kept(json.load(open(f)), new) if os.path.exists(f) else new; json.dump(new, open(f, 'w'), indent=1)
        print(name, '%.2f m,' % new['picture']['stature'], 'ear at', new['picture'].get('ear', 'NOT SEEN: set picture.ear by hand if one shows'), '; eyes %s mm apart in the pictures, %s on the sheet; still by hand:' % (seen['eyes'] and round(seen['eyes'], 1), p['targets']['ipd_mm']), ', '.join(k for k in ('parting', 'hair', 'groom') if k not in new) or 'nothing')
    json.dump(sheet, open(at+'cast.json', 'w'), indent=1); print('\n'.join(lines))
