"""Reproduce the two unwanted call differences of the wider condition reader."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial45 import *
with patch.object(sys,'argv',['log','AGSCRTVN']):
    import legacy45 as r
p=r.live.rel
def run(k):
    def take(s):
        return p.t.clean(p.normalize(p.test(s,k)),k)
    b=take(BASE)
    rows=[]
    for arm in ('AGSCRT','AGSCRTVN'):
        a=take(trial(arm))
        if arm=='AGSCRTVN':assert b==a
        else:assert b!=a
        for label in b:
            l,r=b[label],a[label]
            if l==r:continue
            u,v=l['events'],r['events']
            if isinstance(u,list):
                i=next((i for i,(x,y) in enumerate(itertools.zip_longest(u,v)) if x!=y))
                left,right=str(u[i]),str(v[i])
            else:
                i=next(i for i in sorted(u.keys()|v.keys()) if u.get(i)!=v.get(i))
                left,right=str(u.get(i)),str(v.get(i))
            rest=lambda z:{j:d for j,d in z.items() if j!='events'}
            rows.append(dict(group=k,case=label,arm=arm,first=i,control=left[:180],candidate=right[:180],other_equal=int(rest(l)==rest(r))))
    return rows
if __name__=='__main__':
    d=[x for k in ('shops','witness') for x in run(k)]
    print(Counter(r['group'] for r in d),flush=True)
    write('failed.csv',table(d))
