"""One command from a pack of pictures to a dressed person in the library: python make.py NAME [PACK] [from STEP] [to STEP]

PACK is what draft.py takes. Without it the sheets and NAME.json are there already. Every step is a tool of this folder and can be run by
hand; this runs them in order, each only when the one before has written what it should, waits until there is memory for the greedy ones, and
measures at the end what came out against the pictures. Nothing in between is asked, and nothing is read off a picture by eye.

  draft     the sheets filed, height, eyes and ear            style    what kind of hair, and its thirty numbers
  worn      glasses off the face                              fit      body, face and figure
  shell strands hairline grow     the hair                    skin     head and body
  supple    joints                                            dress    colours and cut of what is worn, first stand-in clothes
  sew       those clothes on this body                        pack     into the library of a game
  draw      five views in the engine                          tone     the colour of the hair against the pictures, once more grown
  report    NAME/report.png and report.json: the pictures beside the person, every measure, and what to look at

Environment: ATUM_HUMANS; GODOT, a Godot 4 binary, and STAGE, a project with addons/anka_world, for pack and draw; PATTERNS, the Python that
has GarmentCode, and GARMENTCODE for sew. What is missing is said at the start and those steps are left out. 25 minutes on four cores.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(os.environ.get('ATUM_HUMANS') or os.path.expanduser('~/.local/share/atum-world/humans'), '')
STEPS = ('draft', 'style', 'worn', 'fit', 'shell', 'strands', 'hairline', 'grow', 'skin', 'supple', 'dress', 'sew', 'pack', 'draw', 'tone', 'report')
# what is looked at in the end: name -> (how far off is fine, unit)
FINE = {'eyes apart': (1., 'mm'), 'height': (1., 'cm'), 'neck': (.8, 'cm'), 'shoulders': (1.2, 'cm'), 'arms': (.8, 'cm'), 'waist': (1.2, 'cm'), 'seat': (1.5, 'cm'), 'deep at the chest': (1.5, 'cm'), 'deep at the waist': (1.5, 'cm'), 'hips to waist': (.05, ''), 'hair, light': (9., 'of 255')}


class Failed(Exception): pass


def judged(off):
    """name -> how far off -> the lines of a report, worst first: 'fine' or 'LOOK'."""
    rows = [(n, v, abs(v)/FINE[n][0]) for n, v in off.items() if n in FINE and np.isfinite(v)]; return [f"{'fine' if k <= 1 else 'LOOK'}  {n}: {v:+.2f} {FINE[n][1]}".rstrip() for n, v, k in sorted(rows, key=lambda r: -r[2])]


class Person:
    def __init__(s, name, pack=None):
        s.name, s.pack, s.at = name, pack, ROOT+name+'/'; s.env = {**os.environ, 'ATUM_ONLY': name, 'OMP_NUM_THREADS': os.environ.get('OMP_NUM_THREADS', '4')}; s.log = open(ROOT+f'work/make_{name}.log', 'a'); s.notes = []
        s.screen = ['xvfb-run', '-a'] if not os.environ.get('DISPLAY') and shutil.which('xvfb-run') else []
    def run(s, *args, made=(), keep='', need=0, python=sys.executable, say=True):
        """One tool. `made`: files that must be newer than its start. `need`: gigabytes that must be free."""
        while need and free() < need: time.sleep(5)
        t = time.time(); q = subprocess.run([*s.screen, python, '-W', 'ignore', os.path.join(HERE, args[0]), *args[1:]], env=s.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace'); s.log.write(f'== {" ".join(args)}\n{q.stdout}\n'); s.log.flush()
        if q.returncode: raise Failed(f'{" ".join(args)} ended with {q.returncode}: '+' | '.join(l for l in q.stdout.strip().split('\n') if 'Error' in l or 'exit' in l.lower())[-400:])
        old = [m for m in made if not os.path.exists(m) or os.path.getmtime(m) < t-1]
        if old: raise Failed(f'{" ".join(args)} did not write {", ".join(old)}')
        lines = [l for l in q.stdout.split('\n') if keep and any(k in l for k in keep.split('|'))]; [print('   ', l[:170]) for l in lines if say]; return q.stdout
    def godot(s, script, *args, at=None):
        stage = os.environ['STAGE']; q = subprocess.run([*s.screen, os.environ['GODOT'], *(['--headless'] if at is None else ['--audio-driver', 'Dummy']), '--path', stage, '--script', os.path.join(HERE, 'godot', script), '--', *args], env=s.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', timeout=600); s.log.write(q.stdout)
        bad = [l for l in q.stdout.split('\n') if l.startswith(('ERROR', 'SCRIPT ERROR'))]
        if bad: raise Failed(script+': '+bad[0])
    @property
    def look(s): return json.load(open(s.at+'look.json'))

    # --- the steps
    def draft(s):
        if s.pack: s.run('draft.py', s.pack, s.name, made=[os.path.join(HERE, s.name+'.json')], keep=s.name+' ')
        if not os.path.exists(os.path.join(HERE, s.name+'.json')): raise Failed('there is no '+s.name+'.json: give the pack')
    def style(s): s.run('style.py', s.name, keep=s.name+' has')
    def worn(s): s.run('unworn.py', s.name, keep='worn|lay|nothing')
    def fit(s):
        out = s.run('picture.py', s.name, 'fit', made=[s.at+'rest.npz', s.at+'face_fit.npz'], keep='eyes|off the outline', say=False); print('   ', [l for l in out.split('\n') if l.startswith('eyes')][-1]); print('   ', '; '.join(l for l in out.split('\n') if 'off the outline' in l)[:170])
    def shell(s): s.run('picture.py', s.name, 'shell', made=[s.at+'scan.npz', s.at+'views.npz'], keep='outline of the hair', need=8)
    def strands(s): s.run('hair.py', s.name, made=[s.at+'guides.npz'], keep='guides')
    def hairline(s): s.run('groom.py', s.name, 'hairline', made=[s.at+'roots.npz'], keep='grows on')
    def grow(s): s.run('groom.py', s.name, 'grow', made=[s.at+'hair_rest.npz'], keep='triangles')
    def skin(s): s.run('picture.py', s.name, 'skin', 'trunk', made=[s.at+'out/head_albedo.png', s.at+'out/body_albedo.png'], keep='seen')
    def supple(s): s.run('supple.py', s.name, keep='rest points')
    def dress(s):
        if os.path.exists(s.at+'look.json'): print('    look.json is kept')          # clothes of their own
        else: s.run('dress.py', s.name, made=[s.at+'look.json'], keep=s.name+' wears')
    def sew(s):
        """Everything in look.json that is made for a body: cut and hung, knitted, or shod."""
        w = s.look; G = json.load(open(os.path.join(HERE, 'library.json')))['garments']; worn = {g: G[g] for g in (w[k] for k in ('under', 'top', 'over', 'legs', 'feet') if k in w)}; hung = [g for g, q in worn.items() if q['from'] == 'hung']; s.run('fitting.py', s.name)
        if hung: s.run('patterns.py', *hung, python=os.environ['PATTERNS'], made=[ROOT+f'patterns/{g}.npz' for g in hung]); s.run('fabric.py', *hung, made=[ROOT+f'hung/{g}.jpg' for g in hung])
        for g, q in worn.items():
            if q['from'] == 'shod': s.run(*(('shoes.py',) if g == 'plimsoll' else ('cobbler.py', s.name, g)), made=[s.at+f'worn_shod_{g}.npz'])
            if q['from'] == 'sewn':
                folds = q['folds'][s.name]
                if not os.path.exists(s.at+f'worn_{folds}.npz'): s.run('refit.py', folds.replace('_', '/'), made=[s.at+f'worn_{folds}.npz'])
                s.run('sewn.py', g, made=[s.at+f'worn_sewn_{g}.npz'])
        for g in sorted(hung, key=lambda g: worn[g]['slot'] != 'legs'): s.run('drape.py', g, s.name, made=[s.at+f'worn_hung_{g}.npz'], keep='hangs')          # what is tucked in or hangs over trousers comes after them
        for g in w.get('wear', []): s.run('wear.py', g)
    def parts(s): w = s.look; return ['body.'+s.name, f"hair.{w['hair']}.{s.name}", *(f'garment.{w[k]}.{s.name}' for k in ('under', 'top', 'over', 'legs', 'feet') if k in w), *(f'piece.{g}.{s.name}' for g in w.get('wear', []))]
    def pack_(s, what=('bodies', 'garments', 'hair', 'textures')):
        s.run('library.py', 'only', ','.join(p.split('.')[1] for p in s.parts()[1:]), *what); s.godot('pack.gd', ROOT+'library', 'game', *s.parts())
    def draw(s):
        w, tall = s.look, float(json.load(open(os.path.join(HERE, s.name+'.json')))['picture']['stature']); R = np.load(s.at+'rest.npz', allow_pickle=True); eye = float(R['J'][[str(n) for n in R['names']].index('LeftEye'), 1])+.029          # a sole lifts everybody by that much
        both = {'who': w, 'does': 'Idle', 'light': 'studio'}; spec = {'whole': {**both, 'wait': 4, 'turns': [0, -45, -90, 180], 'size': [560, 1040], 'fov': 13.5*tall/1.74, 'at': [0, .90*tall/1.74, 0], 'from': [0, .98*tall/1.74, 8.4]}, 'head': {**both, 'wait': 6, 'turns': [0, -32, -90], 'size': [560, 720], 'fov': 17, 'at': [0, eye-.03, 0], 'from': [0, eye+.01, 1.95]}}
        d = s.at+'drawn/'; os.makedirs(d, exist_ok=True); [os.remove(f) for f in glob.glob(d+'*.png')]
        for k, v in spec.items(): json.dump({k: v}, open(d+k+'.json', 'w')); s.godot('stage.gd', ROOT+'library', 'game', d+k+'.json', d, at=d)
        if len(glob.glob(d+'*.png')) < 2: raise Failed('nothing was drawn')
    def beside(s):
        """The factor for `warm`, and how far apart the hair is to the eye, 0 to 255."""
        o = s.run('beside.py', s.name, s.at+'drawn/head.png', '3', keep='front'); num = lambda l: [[float(v) for v in q.split(']')[0].split()] for q in l.split('[')[1:]]; q = [num(l) for l in o.split('\n') if l.startswith(('front', 'three quarters'))]
        return np.array([float(v) for v in o.split('warm times')[-1].replace('[', ' ').replace(']', ' ').split()[:3]]), max(np.abs(np.subtract(v[0], v[1])).mean() for v in q)
    def tone(s):
        f = os.path.join(HERE, s.name+'.json'); d = json.load(open(f)); k, far = s.beside()
        if 'warm' in d['groom']: print('    the colour of the hair was settled before'); return
        if far < 9: print('    the colour of the hair is right'); return
        for _ in range(2):          # the light of the engine is not a factor: the second time is for what the first left over
            d['groom']['warm'] = [round(float(np.clip(a*b**.85, .45, 1.7)), 3) for a, b in zip(d['groom'].get('warm', [1, 1, 1]), k)]; json.dump(d, open(f, 'w'), indent=1); s.grow(); s.pack_(('hair', 'hair_textures')); s.draw(); k, far = s.beside()
            if far < 9: break
    def report(s): s.run('report.py', s.name, made=[s.at+'report.json', s.at+'report.png'], keep='fine|LOOK')


def free():
    """Gigabytes of memory that can be had."""
    try: return next(int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemAvailable'))/2**20
    except OSError: return 1e9


def lacking(env):
    """Steps that cannot run here, and why."""
    out = {}
    if not (env.get('PATTERNS') and env.get('GARMENTCODE')): out['sew'] = 'PATTERNS and GARMENTCODE are not set'
    if not (env.get('GODOT') and env.get('STAGE')): out.update({k: 'GODOT and STAGE are not set' for k in ('pack', 'draw', 'tone', 'report')})
    return out


def span(args):
    """[PACK] [from STEP] [to STEP] -> pack, the steps to run."""
    a = list(args); lo, hi = STEPS[0], STEPS[-1]
    for w in ('from', 'to'):
        if w in a:
            i = a.index(w)
            if i+1 >= len(a) or a[i+1] not in STEPS: raise SystemExit(f'{w} what? One of '+' '.join(STEPS))
            lo, hi = (a[i+1], hi) if w == 'from' else (lo, a[i+1]); del a[i:i+2]
    if len(a) > 1: raise SystemExit(__doc__.split('\\n')[0])
    return (a[0] if a else None), STEPS[STEPS.index(lo):STEPS.index(hi)+1]


if __name__ == '__main__':
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    pack, steps = span(sys.argv[2:]); os.makedirs(ROOT+'work', exist_ok=True); p = Person(sys.argv[1], pack and os.path.abspath(pack)); no = lacking(os.environ); began = time.time(); os.chdir(ROOT+'work')
    for k in steps:
        if k in no: print('--', k, 'left out:', no[k]); continue
        t = time.time(); print('==', k, flush=True)
        try: getattr(p, k+'_' if k == 'pack' else k)()
        except (Failed, subprocess.TimeoutExpired) as e: raise SystemExit(f'STOPPED at {k}: {e}\nThe whole of what it said: {p.log.name}. Then: make.py {p.name} from {k}')
        print('    %.0f s' % (time.time()-t), flush=True)
    print('done in %.0f minutes' % ((time.time()-began)/60))
