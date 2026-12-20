"""Replay physical actions, probes, first offers, cart vetoes and terminal decisions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from new48 import *
from routes47 import ev,view
def run(a):
    mod=driver.fresh(trial(a))
    rows={}
    def one(g,k,v):
        x,events=ev.inspect_case(mod,g,k)
        assert v==x,(a,g,k)
        rows[g+'/'+k]=dict(outcome=x,trace=ev.comparable(events),row=view(g,k,a,x,events))
    changes=packed('old.json.xz')['HKF']
    for g,tags in dict(limits38='active activeHidden pending pendingHidden scarce scarceHidden prefer supplier supplierHidden previous conditional cheap hidden partial stale lowOther wrongLine',names38='alternate folded only').items():
        for k,x in controls()[g].items():
            t,mode,f,n,sh,p=k.split('/')
            if t not in tags.split() or f!='0' or (mode,n,sh) not in [('open','4','one'),('yes','10','pair')]:continue
            assert k not in changes[g]
            one(g,k,x)
    tasks=packed('new.json.xz')
    for c in designs():
        t,mode,f,n,sh,p,l=c
        if f or p!='revise' or (mode,n,sh,l) not in [('open',4,'one','flat'),('yes',10,'pair','reverse'),('open',10,'pair','double')]:continue
        k=case(c)
        with patch.object(ev.testbed,'one',lambda mod,g,k:play(mod,c)):
            one('new',k,tasks[k][a])
    for c in fresh.designs():
        t,mode,f,n,sh,p,l=c
        if t not in ('bool','unknown','positive','fraction','rival','aliasHidden') or f or mode!='open':continue
        k=fresh.case(c)
        with patch.object(ev.testbed,'one',lambda mod,g,k:fresh.play(mod,c)):
            one('fresh',k,changes['fresh'][k]['record'] if a==FINAL and k in changes['fresh'] else controls()['fresh'][k])
    return rows
if __name__=='__main__':
    d={a:run(a) for a in ('B',FINAL)}
    assert d['B'].keys()==d[FINAL].keys()
    write('routes.json.xz',d)
    write('routes.csv',table([d[a][k]['row'] for k in sorted(d['B']) for a in ('B',FINAL)]))
