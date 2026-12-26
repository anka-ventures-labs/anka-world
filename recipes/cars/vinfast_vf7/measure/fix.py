"""fix.py: name view x y ; ... on stdin sets marks; x = - removes."""
import json,sys
M=json.load(open('marks.json'))
for l in sys.stdin:
    t=l.split()
    if len(t)<3: continue
    n,v=t[:2]
    if t[2]=='-': M.get(n,{}).get('seen',{}).pop(v,None); continue
    if n not in M:
        o=n[:-1]+('l' if n[-1]=='r' else 'r'); a=list(M[o]['at']) if o in M else [float(q) for q in t[4:7]]
        if o in M: a[0]=-a[0]
        M[n]=dict(at=a,seen={})
    M[n]['seen'][v]=[float(t[2]),float(t[3])]
json.dump(M,open('marks.json','w'),indent=0)
