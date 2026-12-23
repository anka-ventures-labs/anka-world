"""Break the walking part one line at a time: do its two tests notice?"""
import shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R=Path(__file__).resolve().parents[2]; A='addons/anka_world/walking/'
g,w,b,p=A+'ground.gd',A+'wayfinder.gd',A+'walker.gd','tools/walking/grid.py'
M=dict(
 sweep=(g,'if absf(p[axis]) >= half: return false','if absf(p[axis]) >= half * 0.5: return false'),
 cross=(g,'if low >= high: return false','if low >= high - 0.2: return false'),
 hairfloor=(g,'p.x >= f.min_x - HAIR','p.x > f.min_x + HAIR'),
 room=(w,'if clear(at, cells[far], radius + MARGIN) or (far - i < 6 and clear(at, cells[far])):','if true:'),
 redraw=(w,'if now == stamp: return false','if stamp != null: return false'),
 kinds=(w,'b.get("kind", "wall") in SOLID and','true and'),
 lim=(w,'if expansions > limit: return -1','if false: return -1'),
 arrive=(w,'finished.emit("arrived")','pass'),
 held=(w,'if stuck > 0.3:','if false:'),
 slowturn=(w,'clampf(error * (1.0 - exp(-5.0 * dt)), -TURN * dt, TURN * dt)','error'),
 frame=(b,'dt = clampf(dt, 0.0, FRAME)','pass'),
 wishstop=(b,'if wish != Vector2.ZERO: stop()','pass'),
 overshoot=(b,'change = change.limit_length','change.limit_length'),
 rise=(b,'		body.y = y','		pass'),
 axis=(b,'if part != Vector3.ZERO and opens(at, at + part): at += part','if part != Vector3.ZERO: at += part'),
 slide=(b,'			if slide.distance_to(from) >','			if false and slide.distance_to(from) >'),
 bobq=(b,'if reduced_motion: return at','pass'),
 radius=(b,'	radius = way.radius if way.ready else RADIUS\n',''),
 stepr=(b,'	step_height = way.step if way.ready else STEP\n',''),
 place=(b,'	stride.reset()\n',''),
 pyturn=(p,'x - b["at"][0], z - b["at"][2], b.get("rotation", 0.0)','x - b["at"][0], z - b["at"][2], 0.0'),
 pysign=(p,'math.cos(turn) * dx - math.sin(turn) * dz','math.cos(turn) * dx + math.sin(turn) * dz'),
 pymoving=(p,'[b for b in blocks if b["id"] not in set(moving)]','blocks'),
 pyclear=(p,'np.maximum(1, np.floor(best))','np.maximum(1, np.floor(best) - 1)'),
 drawwide=(w,'var turn := Vector2.from_angle(b.get("rotation", 0.0)).abs()','var turn := Vector2(1, 0)'),
 turnout=(g,'''	if inside(b, to, radius) >= inside(b, from, radius): return false
	var turn: float = -b.get("rotation", 0.0)''','''	if inside(b, to, radius) >= inside(b, from, radius): return false
	var turn := 0.0'''),
 turn=(g,'''	# The whole way against the grown box, not samples along it.
	var turn: float = -b.get("rotation", 0.0)''','	var turn := 0.0'),
 reachy=(w,'var reach := 0.4','var reach := 0.8'),
 needless=(w,'if moved and not still_clear(body)','if moved'),
 nogrid=(w,'	if grid.is_empty(): return\n','	if grid.is_empty():\n		ready = true\n		return\n'),
 pyseed=(p,' and straight(floors, still, start, (x[c], z[c]), radius, step)',''),
 nearflip=(g,'return p[thin] * q[thin] >= 0.0 and p[near] * q[near] >= 0.0','return p[thin] * q[thin] >= 0.0'),
 endlook=(g,'if i + 1 < cuts.size() else to)','if i + 1 < cuts.size() else from.lerp(to, (cuts[i] + cuts[i - 1]) * 0.5))'),
 under=(g,'maxf(from.x, to.x) < f.min_x - HAIR or','maxf(from.x, to.x) < f.min_x + 0.05 or'),
 doorgone=(w,'if id not in gone and b.get','if b.get'),
 entergone=(w,'return ground.opens(from, to, radius, step, gone) and','return ground.opens(from, to, radius, step) and'),
 entergone2=(w,'move_toward(to, 0.01), radius, step, gone)','move_toward(to, 0.01), radius, step)'),
 enterfirst=(w,' and ground.opens(from, from.move_toward(to, 0.01), radius, step, gone)',''),
 enter=(w,'return ground.opens(from, to, radius, step, gone) and ground.opens(from, from.move_toward(to, 0.01), radius, step, gone)','return true'),
 firstcm=(w,' and ground.opens(from, from.move_toward(to, 0.01), radius, step, gone)',''),
 firstleg=(w,'(clear(at, path[i]) or (i == index and ground.opens(at, path[i], radius, step)))','clear(at, path[i])'),
 levels=(w,'	return ground.level(from, to, step)\n\n\nfunc trail','	return ground.level(from, to, 0.2)\n\n\nfunc trail'),
 levels2=(w,'	return ground.level(from, to, step)\n\n\nfunc refresh','	return ground.level(from, to, 0.2)\n\n\nfunc refresh'),
 turn2=(g,'var q: Vector3 = (p - b.at).rotated(Vector3.UP, -b.get("rotation", 0.0))','var q: Vector3 = (p - b.at)'),
 edge=(g,'or absf(y - last) > step + HAIR',''),
 gap=(g,'if is_nan(y) or is_nan(last) or','if'),
 cutx=(g,'[0, f.min_x - HAIR], [0, f.max_x + HAIR], ',''),
 cutz=(g,', [2, f.min_z - HAIR], [2, f.max_z + HAIR]',''),
 flip=(g,'return p[thin] * q[thin] >= 0.0 and p[near] * q[near] >= 0.0','return true'),
 deeper=(g,'if inside(b, to, radius) >= inside(b, from, radius): return false','pass'),
 outaxis=(g,'return p[thin] * q[thin] >= 0.0 and p[near] * q[near] >= 0.0','return p[near] * q[near] >= 0.0'),
 trapped=(g,'if inside(blocks[id], from, radius) <= 0.0 or not leaves(blocks[id], from, to, radius): return false','return false'),
 level=(g,'if not level(from, to, step): return false','pass'),
 rise1=(b,'rise = (rise + y - body.y) * exp(-16.0 * dt)','pass'),
 rise2=(b,'	stride.reset()\n	rise = 0.0\n','	stride.reset()\n'),
 phase=(b,'phase = fmod(phase + did / step_length, 2.0)','pass'),
 leafin=(w,'draw(b, open, 0.0, 0)','pass'),
 tipfixed=(w,'draw(ground.blocks[id], fixed_care, cell * 1.5, 1)','pass'),
 tiplive=(w,'draw(b, care, cell * 1.5, 1)','pass'),
 outline=(w,'for f in ground.floors: outline(f)','pass'),
 outline2=(w,'fixed_care[z * width + x] = 1','if whole: fixed_care[z * width + x] = 1'),
 outline3=(w,'var whole: bool = at - f.min_z < far or f.max_z - at < far','var whole := false'),
 ontolevel=(w,'	return ground.level(from, to, step)\n\n\nfunc trail','	return true\n\n\nfunc trail'),
 ontoturn=(w,'for list in [turned, turned_leaves]:','for list in []:'),
 clearlevel=(w,'	return ground.level(from, to, step)\n\n\nfunc refresh','	return true\n\n\nfunc refresh'),
 samefloor=(w,'	if absf(floor_y[i] - ground.floor_height_at(from)) > 0.005: return false\n',''),
 sorted=(w,'	near.sort()\n',''),
 seen=(w,'if seen_from.call(flat, spot[1]): return','return'),
 corner=(w,'not open[j] or not side[0 if k < 6 else 1] or not side[2 if k % 2 == 0 else 3] or','not open[j] or'),
 budget=(w,'if budget <= 0: return 0','if false: return 0'),
 clock=(w,'if expansions % 8 == 0 and Time.get_ticks_usec() >= until: budget = 0','pass'),
 wanted=(w,'	wanted = to\n',''),
 research=(w,"""			if moved:
				# What was""","""			if false:
				# What was"""),
 replan=(w,'if moved and not still_clear(body)','if false and not still_clear(body)'),
 wait=(w,'	if calm < 2:','	if false:'),
 once=(w,'if replans > 1 or not plan(body, wanted): fail(body)','if not plan(body, wanted): fail(body)'),
 why=(w,'if b == null or id in gone: continue','if b == null: continue'),
 allgone=(w,'gone = leaves.keys().filter(shut_now)','gone = leaves.keys()'),
 back=(w,'	if gone.size(): stamp = null\n	gone = []\n','	gone = []\n'),
 foot=(w,'and (d.length() < 1e-4 or absf(ground.floor_height_at(at) - goal.y) < 0.005)',''),
 stale=(w,'	ready = false\n	if grid','	if grid'),
 pyfirst=(p,"""    for i, f in reversed(list(enumerate(floors))):
        which""","""    for i, f in enumerate(floors):
        which"""),
 pyground=(p,'for f in reversed(floors)','for f in floors'),
 pyrim=(p,'for f in floors) / cell) - 1 for','for f in floors) / cell) - 0 for'),
 pystep=(p,'<= step + HAIR','<= 9'),
 pythin=(p,'*(c for c in cuts if a < c < b), ',''),
 pytip=(p,'right &= ~crosses(b, x[:, :-1], z[:, :-1], cell, 0, radius)','pass'),
 pytip2=(p,'down &= ~crosses(b, x[:-1], z[:-1], 0, cell, radius)','pass'),
 pystart=(p,'    if not free(np.array(start[0]), np.array(start[1]), floors, still, radius):','    if False:'),
 pynarrow=(p,'away[c] <= 2 * cell and',''),
 pyfar=(p,'abs(v) > FAR','abs(v) > 1e9'),
)
def one(k):
    with tempfile.TemporaryDirectory() as t:
        t=Path(t); shutil.copytree(R/A,t/A); shutil.copytree(R/'tools/walking',t/'tools/walking'); (t/'tests').mkdir(); (t/'w').mkdir()
        for n in ('walking.py','anka_walking.gd'): shutil.copy(R/'tests'/n,t/'tests')
        (t/'project.godot').write_text('config_version=5\n')
        if k:
            f,a,c=M[k]; q=t/f; s=q.read_text(); assert s.count(a)>=1,(k,s.count(a)); q.write_text(s.replace(a,c,1))
        r=subprocess.run([sys.executable,'tests/walking.py','w'],cwd=t,capture_output=True,text=True)
        if r.returncode: return k,'noticed (grid): '+r.stderr.strip().splitlines()[-1][:100]
        try: r=subprocess.run(['godot','--headless','--path',str(t),'--quit-after','600','--script','tests/anka_walking.gd','--',str(t/'w')],capture_output=True,text=True,timeout=60)
        except subprocess.TimeoutExpired: return k,"noticed: no end"
        bad=[l for l in (r.stdout+r.stderr).splitlines() if 'ERROR' in l]
        return k,'noticed: '+bad[0][:120] if bad else ('SURVIVED' if 'WALKING OK' in r.stdout else 'noticed: no end')
print('unbroken:',one(None)[1],flush=True)
with ThreadPoolExecutor(3) as pool:
    for k,v in pool.map(one, sys.argv[1:] or M): print(k,v,flush=True)
