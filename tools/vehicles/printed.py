"""Small print as a picture on a patch of the surface instead of letters cut out as meshes. Thin strokes break up from 2 m on; a picture with mipmaps only gets softer.

    patch(place, (wide, high))         a mesh with its picture's coordinates: `place(q, h)` puts metres from the middle, right and up as one reads it, onto the body
    picture(file, shapes, (wide, high), ink, ground)          the shapes, in the same metres, as a WebP

The finish is of kind "print", with `picture` the file's name in the asset's folder. Call it NAME.webp.bin, which no importer touches. A picture is opaque: give it the colour of what it lies on as `ground`, and in the sheet the same `rough`.
"""
import io
from pathlib import Path

import numpy as np

from .shapes import grid


def patch(place, size, cells=(16, 4)):
    """(vertices, normals, triangles, uv). Its front looks where `place` puts greater heights."""
    s, t = np.meshgrid(np.linspace(0, 1, cells[0] + 1), np.linspace(0, 1, cells[1] + 1), indexing="ij")
    q = np.c_[(s.ravel() - 0.5) * size[0], (0.5 - t.ravel()) * size[1]]
    at = lambda h: np.asarray(place(q, np.full(len(q), h)), float)
    v, up = at(0.0), at(0.001) - at(0.0)
    _, n, f = grid(v.reshape(cells[0] + 1, cells[1] + 1, 3))
    if (n * up).sum() < 0: n = -n
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f = np.where(((g * n[f].sum(1)).sum(1) < 0)[:, None], f[:, ::-1], f)
    return v, n, f, np.c_[s.ravel(), t.ravel()].astype(np.float32)


def picture(file, shapes, size, ink, ground, fine=8, over=4):
    """`shapes`: polygons, or (polygon, colour). `fine`: pixels a millimetre."""
    from PIL import Image, ImageDraw
    k = fine * 1000 * over
    img = Image.new("RGB", (round(size[0] * k), round(size[1] * k)), ground)
    pen = ImageDraw.Draw(img)
    px = lambda ring: [((x + size[0] / 2) * k, (size[1] / 2 - y) * k) for x, y in np.asarray(ring.coords)]
    for one in shapes:
        shape, colour = one if isinstance(one, tuple) else (one, ink)
        for p in getattr(shape, "geoms", [shape]):
            pen.polygon(px(p.exterior), fill=colour)
            for hole in p.interiors: pen.polygon(px(hole), fill=ground)
    img = img.resize((img.width // over, img.height // over), Image.LANCZOS)
    out = io.BytesIO()
    img.save(out, "WEBP", quality=92, method=6)
    Path(file).write_bytes(out.getvalue())
