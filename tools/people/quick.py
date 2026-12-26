"""A person's head with their hair in ten seconds, without packing and without the engine: python quick.py NAME [out.png] [half]

Six views in a row: front, three quarters, right side, left side, back from an angle, bowed from above, with the pictures from face.png
over the first three. Skin, closed layer and locks as groom.py and picture.py have just written them, in one plain light. Good for shape: where
locks lie, what shows through, ears, seams in the skin. Not for colour and gloss: those are judged in the engine (stage.gd, beside.py).
`half`: metres from the middle to the edge, .20 unless said. Writes work/quick.png.
"""
import os
import sys
import numpy as np
from PIL import Image

SHADE = '''#version 330
uniform sampler2D s; uniform float tex; uniform float lit; uniform vec3 L; in vec3 N, C; in vec2 T; out vec4 o;
void main(){ vec4 q = texture(s, T); if(q.a < .4) discard; float d = max(dot(normalize(N), L), 0.); o = vec4(q.rgb*(.45+.75*d+.25*pow(d, 30.))*C.r*1.15, 1); }'''
VIEWS = ((0, .03), (-.56, .03), (-1.57, .03), (1.57, .03), (-2.53, .03), (0, .95))


def main(NAME, out, half=.20, size=(400, 533)):
    from scan import ROOT, normals
    import gl
    R = ROOT+NAME+'/'; H = np.load(R+'hair_rest.npz'); Z = np.load(R+'rest.npz', allow_pickle=True); X = Z['X_true'] if 'X_true' in Z else Z['X']; F = Z['F'].astype(int); eye = Z['J'][[str(n) for n in Z['names']].index('LeftEye')][1]; c = gl.ctx; P = c.program(vertex_shader=gl.VS, fragment_shader=SHADE)

    def locks(k, path):
        a = np.asarray(Image.open(R+'out/'+path).convert('RGBA')); t = c.texture((a.shape[1], a.shape[0]), 4, a[::-1].tobytes(), alignment=1); t.build_mipmaps(max_level=2); t.anisotropy = 8; t.repeat_y = False
        f = H[k+'/F'].astype(int); b = np.concatenate([H[k+'/V'][f], H[k+'/N'][f], np.repeat(H[k+'/C'][f][..., :1], 3, -1), H[k+'/uv'][f]], 2).astype('f4'); return c.vertex_array(P, [(c.buffer(b.tobytes()), '3f 3f 3f 2f', 'p', 'n', 'c', 't')]), t
    hair = [locks('hairbase', 'hairbase_albedo.png'), locks('hair', 'hair_albedo.png')]; q = np.load('mhr/assets/lod1.npz'); uv, uf = q['texcoords'].astype(float), q['texcoord_faces']; A = np.load(R+'head_raw.npz'); ab, ff = A['ab'], A['ff']; N = normals(X, F); rest = np.ones(len(F), bool); rest[ff] = False
    pic = lambda n: gl.tex((Image.open(R+'out/'+n) if os.path.exists(R+'out/'+n) else Image.new('RGB', (8, 8), (190, 150, 130))).convert('RGB').resize((2048, 2048))); skin = [gl.mesh(X, F[ff], N, t=np.clip((uv-ab[:2])/(ab[2:]-ab[:2]), 0, 1), g=uf[ff], tx=pic('head_albedo.png'), lit=.5), gl.mesh(X, F[rest], N, t=uv, g=uf[rest], tx=pic('body_albedo.png'), lit=.5)]

    def draw(yaw, pitch):
        w, h = size; k = 3; fb = c.framebuffer(c.renderbuffer((w*k, h*k)), c.depth_renderbuffer((w*k, h*k))); fb.use(); fb.clear(.66, .67, .67, 1); cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch); r, fw = np.array([cy, 0, -sy]), np.array([sy*cp, sp, cy*cp]); u = np.cross(fw, r)
        M = np.eye(4); M[:3, :3] = np.diag([h/w/half, 1/half, -1/3.])@np.stack([r, u, fw]); M[:3, 3] = -M[:3, :3]@np.array([0, eye-.035*half/.2, .02]); L = r*-.3+u*.6+fw*.75
        for p in (gl.P, P): p['m'].write(M.T.astype('f4').tobytes()); p['L'].value = tuple(L/np.linalg.norm(L))
        for va, tx, lit in skin: gl.P['tex'].value = 1.; gl.P['lit'].value = lit; tx.use(); va.render()
        for va, tx in hair: tx.use(); va.render()
        im = Image.frombytes('RGB', (w*k, h*k), fb.read(components=3)).transpose(Image.FLIP_TOP_BOTTOM).resize((w, h), Image.LANCZOS); fb.release(); return im
    rows = [draw(*v) for v in VIEWS]; face = ROOT+f'pictures/{NAME}/face.png'
    if os.path.exists(face): f = Image.open(face).convert('RGB'); w = f.width//3; rows = [f.crop((i*w, 0, i*w+w, f.height)).resize((size[0], int(size[0]*f.height/w))) for i in range(3)]+[Image.new('RGB', (size[0], 1))]*3+rows
    gl.sheet(rows, out, 6)


if __name__ == '__main__':
    here = os.environ.get('PWD', '.'); out = os.path.join(here, sys.argv[2]) if len(sys.argv) > 2 else None; from scan import ROOT
    main(sys.argv[1], out or ROOT+'work/quick.png', *map(float, sys.argv[3:4]))
