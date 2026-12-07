import sys,re
sys.path.insert(0,'.')
import tr
from collections import Counter
PAT=re.compile(r'^(M[01]) (.*?) \| (\S+)\s+(.*?)\s+\| compile=')
def rows(side,inv):
    d={}; seen=Counter()
    for l in tr.console(side,inv).splitlines()[1:]:
        m=PAT.match(l)
        if m:
            k=(m.group(1),m.group(2).strip()); seen[k]+=1
            d[k+(seen[k],)]=(m.group(3),m.group(4).strip())
    return d
for inv in map(int,sys.argv[1:]):
    a,b=rows('control',inv),rows('current',inv)
    t=Counter(); ex={}
    for k in sorted(set(a)|set(b)):
        x=a.get(k,('MISSING','')); y=b.get(k,('MISSING',''))
        t[(k[0],x[0],y[0])]+=1
        if x!=y: ex.setdefault((k[0],x[0],y[0],x[1],y[1]),[]).append(k[1])
    print('==',inv, len(a), len(b))
    for k,v in sorted(t.items()): print('  ',k,v)
    for k,v in ex.items():
        if k[1]!=k[2] or True: print('    ',k, len(v), v[:3])
