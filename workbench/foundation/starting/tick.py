"""A clock after each statement of a function, to see where a start spends its time: python3 tick.py FILE.gd FUNC...

Changes the file, so work on a copy of the engine. Put clockt.gd beside project.godot and call `load("res://clockt.gd").say()` at the end."""
import sys,re
p=sys.argv[1]; s=open(p).read()
for fn in sys.argv[2:]:
    m=re.search(r'^(static )?func %s\(.*?\).*?:\n'%re.escape(fn),s,re.M); i=m.end()
    j=re.search(r'\n(?=\S)',s[i:]); j=i+(j.start() if j else len(s)-i)
    lines=s[i:j].split('\n'); out=['\tClockT.t("")']; stmt=None
    def flush():
        global stmt
        if stmt: out.append('\tClockT.t("%s: %s")'%(fn,stmt.strip().replace('\\','').replace('"',"'")[:90]))
    k=0
    while k<len(lines):
        l=lines[k]
        top=re.match(r'^\t[^\t#\s]',l)
        cont=l.startswith('\telse') or l.startswith('\telif') or re.match(r'^\t[\]\)\}]',l)
        if top and not cont:
            flush(); stmt=l
            if l.strip().startswith('return'): stmt=None
        out.append(l); k+=1
    flush()
    s=s[:i]+'\n'.join(out)+s[j:]
q=re.search(r'^(const|var|signal|enum) ',s,re.M)
s=s[:q.start()]+'const ClockT := preload("res://clockt.gd")\n'+s[q.start():]
open(p,'w').write(s)
