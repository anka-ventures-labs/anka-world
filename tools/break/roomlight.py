"""Break the light part one line at a time: does tests/roomlight.py notice? Three at once."""
import shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R=Path(__file__).resolve().parents[2]
M=dict(
 far=('atlas','if np.linalg.norm(self.p, axis=1).max() > FARTHEST:','if abs(self.p).max() > FARTHEST:'),
 far2=('atlas','if np.linalg.norm(self.p, axis=1).max() > FARTHEST:','if False:'),
 grid=('atlas','if not any(same_faces(i, j + o)','if False and any(same_faces(i, j + o)'),
 fan=('atlas','if not any(same_faces(i, np.stack','if False and any(same_faces(i, np.stack'),
 roll=('atlas','i.argmin(1)[:, None]','0 * i.argmin(1)[:, None]'),
 sorting=('atlas','return i[np.lexsort(i.T)]','return i'),
 beams=('bake','busy |= beams(','busy &= beams('),
 beamstep=('bake','slack = step + LENS + PULL + LIFT','slack = 0.0'),
 prefilter=('bake','(beside < 4 * slack)','(beside < -1)'),
 lid=('bake','if not q.w and not good.any():','if False:'),
 lidcover=('bake','if sure[0]:','if True:'),
 skyonly=('atlas','out[:, [SKY, LAMP]] /=','out[:, [SKY]] /='),
 backward=('atlas','slice(None) if run[-1] > run[0] else slice(None, None, -1)','slice(None)'),
 angle=('bake','NARROWEST = 5.0','NARROWEST = 1.0'),
 power=('bake','0 <= item["power"] < np.inf','not item["power"] < 0'),
 rangeinf=('bake','0 < spot["range"] < np.inf','0 < spot["range"]'),
 peak=('atlas','peak = brightest(light)','peak = light'),
 knots=('atlas','if not (straight(a, k) and straight(b, l)):','if False:'),
 scope_name=('atlas','("moving", group) if moving','group if moving'),
 adaptive=('bake','half = adaptive and','half = False and'),
 openness=('bake','out[:, 5] = np.clip(1 - out[:, 5], 0, 1)','out[:, 5] = 1'),
 bent=('atlas',' or abs((p - p[0]) @ n[0]).max() > 1e-5',''),
 gutter=('bake','spec["size"] % 2 or spec["gutter"] < 1','spec["size"] % 2'),
 lambert=('bake','c, s = np.cos(a), np.sin(a)','c, s = np.cos(a), np.cos(a)'),
 cosine=('bake','r, up = np.sqrt(r2), np.sqrt(1 - r2)','r, up = np.sqrt(1 - r2**2), r2'),
 sky=('bake','(1 + 2 * up) / 3','(1 + up) / 2'),
 ask_sky=('bake','shade = room.sky(d)','shade = overcast(d)'),
 passes=('bake','PASSES = 5','PASSES = 1'),
 shadow=('bake','clear &= scene.run(start, d, reach, query="OCCLUDED") < 0','pass'),
 cone=('bake','spot_falloff(far, way[:, 1] / far, room.spot)','spot_falloff(far, way[:, 1] / far)'),
 fall=('bake','np.maximum(distance, 0.05) ** 2','np.maximum(distance, 0.05)'),
 strip=('bake','np.maximum(-(way @ axis), 0)','np.maximum((way @ axis), 0)'),
 scope=('bake','return [fixed] if scope == "static" else','return list(self.scopes.values()) if scope == "static" else'),
 part=('bake','[fixed, self.scopes[scope]]','[fixed]'),
 rho=('bake','send = np.r_[energy * np.tile(rho, 2)','send = np.r_[energy * 1'),
 tint=('bake','value[:, :3] += shade','pass'),
 half=('bake','full[1::2, ::2] = (full[:-1:2, ::2] + full[2::2, ::2]) / 2','full[1::2, ::2] = full[:-1:2, ::2] * 0'),
 void=('bake','void = back |','void = (back & False) |'),
 still=('bake','if "static" not in spans:','if False:'),
 seam=('atlas','    light[edge] = kept\n','    pass\n'),
 place=('atlas','fresh.append((sx + over, sy, sw - over))','fresh.append((sx + over, 0, sw - over))'),
 uv=('atlas','np.array([x, y]) + 0.5 + k','np.array([x, y]) + 3.5 + k'),
 root=('atlas','np.sqrt(np.minimum(raw, 1)) * 255','np.minimum(raw, 1) * 255'),
 refuse=('atlas','raw.max() > 1.0001 or raw.min() < 0','False'),
 web=('atlas','0.5 * a[2:-2:2]','0.3 * a[2:-2:2]'),
 pad=('atlas','mode="edge")\n\n\ndef scales','mode="constant")\n\n\ndef scales'),
 buried=('atlas','return bool((cover[:, :, None] & above[:, None, :]).any(0).all())','return True'),
 behind=('atlas','return bool((corners @ n[0] <= (p @ n[0]).max() + 1e-6).all())','return True'),
)
RUN="""
import importlib.util,sys,pathlib
sys.argv=['x','w']; s=importlib.util.spec_from_file_location('t','tests/roomlight.py'); t=importlib.util.module_from_spec(s); s.loader.exec_module(t)
for n in 'atlas_rules refused roof lids openness open_ground moving coloured_lamp lamp uneven beam bounce joints readme white_in_fog window round_tower'.split():
    try: getattr(t,n)()
    except Exception as e: sys.exit(f'{n}: {type(e).__name__} {str(e)[:90]}')
"""
def one(k):
    with tempfile.TemporaryDirectory() as t:
        t=Path(t); shutil.copytree(R/'tools',t/'tools'); (t/'tests').mkdir(); shutil.copy(R/'tests/roomlight.py',t/'tests')
        if k:
            f,a,b=M[k]; p=t/'tools/roomlight'/f'{f}.py'; s=p.read_text(); assert s.count(a)==1,(k,s.count(a)); p.write_text(s.replace(a,b))
        r=subprocess.run([sys.executable,'-c',RUN],cwd=t,capture_output=True,text=True)
        return k,'SURVIVED' if r.returncode==0 else 'noticed: '+r.stderr.strip().splitlines()[-1][:130]
base=one(None)[1]; print('unbroken:',base,flush=True); assert base=='SURVIVED'
with ThreadPoolExecutor(2) as pool:
    for k,v in pool.map(one, sys.argv[1:] or M): print(k,v,flush=True)
