"""Pairs 'x y' in displayed pixels of the last montage set the mark of the cell they fall in; '- x y' removes it; 'name:' lines rename."""
import json,sys
I=json.load(open('mont_index.json')); M=json.load(open('marks.json'))
K=float(sys.argv[1]) if len(sys.argv)>1 else 1.0
for l in sys.stdin.read().replace(';','\n').split('\n'):
    t=l.split()
    if not t: continue
    rm=t[0]=='-'; x,y=[float(q)*K for q in t[-2:]]; c=int(y//I['size'])*I['per']+int(x//I['size'])
    n,v,x0,y0,k=I['cells'][str(c)]
    if rm: M.get(n,{}).get('seen',{}).pop(v,None); continue
    if n not in M:
        o=n[:-1]+('l' if n[-1]=='r' else 'r'); a=list(M[o]['at']); a[0]=-a[0]; M[n]=dict(at=a,seen={})
    q=[round(x0+(x%I['size'])*k,1),round(y0+(y%I['size'])*k,1)]; old=M[n]['seen'].get(v); M[n]['seen'][v]=q
    print(n,v,q,'moved',[round(a-b,1) for a,b in zip(q,old)] if old else 'new')
json.dump(M,open('marks.json','w'),indent=0)
