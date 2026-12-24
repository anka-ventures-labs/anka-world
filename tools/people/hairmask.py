"""Where hair is in a picture, whatever its colour: hair(img) -> 0 to 1 for every pixel.

MediaPipe's segmenter for selfies knows hair from skin, cloth and ground, but sees 256 pixels across. It says roughly
where; the colours it finds there say exactly where, within a 64th of the height of the picture (`s` below). Both together also hold for fair hair before a pale wall, where
"dark" finds nothing. Needs data/parts.tflite (selfie_multiclass_256x256, float 32, Apache 2.0, see SOURCES.md).
"""
import numpy as np, cv2
from scipy import ndimage as nd

GROUND, HAIR, BODY, FACE, CLOTH, OTHER = range(6)
_model = None


def classes(img):
    """What each pixel belongs to, 6 numbers that add up to 1. The picture as a whole and in four overlapping quarters, averaged. img: RGB, 0 to 255."""
    global _model
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    if _model is None: _model = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions('data/parts.tflite'), output_confidence_masks=True, output_category_mask=False))
    img = np.clip(img, 0, 255).astype(np.uint8); h, w = img.shape[:2]; total = np.zeros((h, w, 6), np.float32); weight = np.zeros((h, w, 1), np.float32)
    for y0, x0, hh, ww, much in [(0, 0, h, w, 1.)]+[(int(y*h*.4), int(x*w*.4), int(h*.6), int(w*.6), .6) for y in (0, 1) for x in (0, 1)]:
        r = _model.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=img[y0:y0+hh, x0:x0+ww].copy())); c = np.dstack([np.squeeze(m.numpy_view()) for m in r.confidence_masks]); c = cv2.resize(c, (ww, hh), interpolation=cv2.INTER_LINEAR)
        k = np.minimum.outer(np.minimum(np.arange(hh)+1, hh-np.arange(hh)), np.full(ww, 1e9)); k = np.minimum(k, np.minimum(np.arange(ww)+1, ww-np.arange(ww))[None]); k = np.clip(k/(.12*min(hh, ww)), .05, 1)[..., None] if much < 1 else 1.; total[y0:y0+hh, x0:x0+ww] += c*k*much; weight[y0:y0+hh, x0:x0+ww] += k*much
    return total/weight


def often(C, where, bins=24):
    """For each pixel, how often its colour occurs in that part of the picture."""
    q = np.clip(C/256*bins, 0, bins-1).astype(int); i = q[..., 0]*bins*bins+q[..., 1]*bins+q[..., 2]; v = nd.gaussian_filter(np.bincount(i[where], minlength=bins**3).reshape(bins, bins, bins).astype(np.float32), 1.); return (v/max(v.sum(), 1)).reshape(-1)[i]


def hair(img, parts=None):
    """Hair, 0 to 1. The model decides away from the border, colour within reach of it."""
    P = classes(img) if parts is None else parts; h = P[..., HAIR]; s = max(img.shape[0]/256*4, 6); lab = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32); size = 2*int(s)+1; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
    sure = cv2.erode((h > .6).astype(np.uint8), k) > 0; far = cv2.dilate((h > .3).astype(np.uint8), k) == 0
    if sure.sum() < 200 or far.sum() < 200: return h
    out = np.zeros_like(h); near = ~sure & ~far; kinds = P.argmax(2); other = np.zeros_like(h); weight = np.zeros_like(h)+1e-6
    for kind in (GROUND, BODY, FACE, CLOTH):          # what else the pixel could be: what lies beside it counts most, but nothing is ruled out
        m = (kinds == kind) & far
        if m.sum() < 150: continue
        close = cv2.GaussianBlur((kinds == kind).astype(np.float32), (0, 0), s)+.08; other += close*often(lab, m); weight += close
    a = often(lab, sure)+1e-6; beside = cv2.GaussianBlur(a/(a+other/weight+1e-6), (0, 0), .8)
    out[sure] = 1; mixed = np.clip(beside*.65+h*.35, 0, 1); out[near] = mixed[near]
    m = out > .5; l, n = nd.label(m)          # crumbs are no hair and pinholes no skin
    if n: size = np.bincount(l.ravel()); out = np.where(m & (size[l] < .02*max(size[1:].max(), 1)), 0, out)
    l, n = nd.label(~m); size = np.bincount(l.ravel()); out = np.where(~m & (size[l] < .0015*m.size), 1, out).astype(np.float32)
    return cv2.GaussianBlur(out, (0, 0), .7)


def ear(skin, eye, metre, tall=.056, wide=.037):
    """The box round an ear in a picture of the right side of a head: left, top, right, bottom, or nothing where hair covers it. `skin`: which pixels are skin, `eye`: the row of the eyes,
    `metre`: pixels to one. Down from the temple the skin suddenly begins much further back: there is the top of the ear. How far down and forward it goes is what ears measure, not seen."""
    first = np.array([w[0] if len(w := np.flatnonzero(r)) else skin.shape[1] for r in cv2.morphologyEx(skin.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))]); step = max(int(.003*metre), 2); rows = np.arange(max(int(eye-.020*metre), 0), min(int(eye+.022*metre), len(first)-step))
    if not len(rows): return None
    jump = first[rows]-np.array([first[y+1:y+1+step].min() for y in rows]); top = int(rows[jump.argmax()])
    if jump.max() < .030*metre: return None
    back = int(np.quantile(first[top+int(.008*metre):top+int(.035*metre)], .1)); return [back, top+1, int(back+wide*metre), int(top+1+tall*metre)]
