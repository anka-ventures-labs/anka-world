"""Bring checkout A to commit N without touching what its workers changed: python3 syncA.py A N. Files changed on both sides are merged, or listed."""
import subprocess as sp, sys, os, tempfile
A,N=sys.argv[1:3]
def git(*a,**k): return sp.run(['git','-C',A,*a],capture_output=True,**k)
O=git('rev-parse','HEAD').stdout.decode().strip()
def blob(c,f):
    r=git('show',f'{c}:{f}'); return r.stdout if r.returncode==0 else None
rows=[l.split('\t') for l in git('diff','--name-status','--no-renames',O,N).stdout.decode().splitlines()]
same=wrote=merged=0; left=[]
for s,f in rows:
    p=os.path.join(A,f); mine=open(p,'rb').read() if os.path.isfile(p) else None; new,old=blob(N,f),blob(O,f)
    if mine==new: same+=1; continue
    if mine==old:
        if new is None: os.remove(p)
        else: os.makedirs(os.path.dirname(p) or '.',exist_ok=True); open(p,'wb').write(new)
        wrote+=1; continue
    ok=False
    if None not in (mine,new,old) and b'\0' not in mine[:8000]:
        with tempfile.TemporaryDirectory() as d:
            for n,b in (('m',mine),('o',old),('n',new)): open(f'{d}/{n}','wb').write(b)
            r=sp.run(['git','merge-file','-p',f'{d}/m',f'{d}/o',f'{d}/n'],capture_output=True)
            if r.returncode==0: open(p,'wb').write(r.stdout); merged+=1; ok=True
    if not ok: left.append(f)
print('same',same,'wrote',wrote,'merged',merged,'LEFT AS THEY ARE:',left)
if git('diff','--cached','--quiet').returncode: print('index not clean')
else: print(git('reset','-q',N).stderr.decode(), git('log','--oneline','-1').stdout.decode())
