import sys; sys.path.insert(0,'lab')
from scan import *; import gl
KEY=sys.argv[1]; mk=json.load(open(f'lab/{KEY}.json')); v,f,t,g=load(KEY,mk['stem']); o=[gl.mesh(v,f,t=t,g=g,tx=gl.tex(Image.open(ROOT+KEY+'/color8k.jpg')),lit=0)]
ms=[]
for n in('top','legs','shoe'):
    d=np.load(ROOT+KEY+f'/{n}.npz'); M=np.load(ROOT+KEY+f'/{n}_maps.npz'); ms.append(gl.mesh(d['V'],d['F'],d['N'],t=d['uv'],tx=gl.tex(Image.fromarray(M['C'])),lit=0))
gl.sheet([gl.draw(m,float(y),eval(at),float(h),(700,600)) for y,at,h in (a.split(';') for a in sys.argv[2:]) for m in (o,ms)],'o1.png')
