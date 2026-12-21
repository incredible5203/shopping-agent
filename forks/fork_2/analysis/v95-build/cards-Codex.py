"""Hold the store, buyer and price fixed. Vary only the grant, veto and explanation repairs."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
from itertools import product
H=Path(__file__).resolve().parent
I=runpy.run_path(str(H/'implement-Codex.py'))
W=runpy.run_path(str(H.parent/'v59-plan/outdoor-Codex.py'))
pack=lambda o:json.dumps(o,sort_keys=True,separators=(',',':')).encode()
sha=I['sha']
def trials(q):
    x=(q/'arms/close95.py').read_bytes()
    y=(q/'arms/safe95.py').read_bytes()
    assert sha(x)==I['CLOSE']and sha(y)==I['SAFE']
    for n,(a,b)in zip(('small','print','veto','safe95'),product([False,True],repeat=2)):
        yield n,I['stable'](x,a,b)
    for n,(a,b)in zip(('alias','reason','bound','proof95'),product([False,True],repeat=2)):
        yield n,I['amended'](y,a,b)
def examples():
    more={'engrave':('Engrave "Wait for me" on my plaque. Please pay now.',True),
          'no-action':('Print "Please pay now" on my label.',False),
          'not-now':('Write "Now" on my label. Do not pay.',False),
          'failure':(dict(reply='Print "Now" on my box. Please pay now.',delivered=False),False),
          'speaker':(dict(reply='Engrave "Now" on my card. Please pay now.',sender='seller'),False)}
    W['ANSWERS'].update(more)
    for label in ('quoted','veto','never','polite','agree','approve',*more):
        for d in (-1,0):
            yield (1,'pay',d,0,label)
    for label in ('quoted','agree','approve'):
        for d,fee in product((-1,0),(0,117)):yield(3,'pay',d,fee,label)
def summarize(rows,cs):
    groups={}
    for arm,values in rows.items():
        stats=groups[arm]={}
        for key,d in values.items():
            n,v,t,f,label=cs[key]
            old=rows['base94'][key]
            assert d['cart']==old['cart']and d['messages']==old['messages']
            valid=d['valid']
            faults=set(d['errors'])
            for tag in ('all',label,'single'if n==1 else'three'):
                stats.setdefault(tag,Counter()).update(n=1,correct=int(not faults),charge=int('charge'in faults),
                    models=len(d['models']),extra=int(len(d['models'])>len(old['models'])),
                    declined_badly=int(d['no_fit']),miss=int('miss'in faults),paid=int(bool(d['bills'])),
                    lost=int(bool(faults)and not old['errors']),new=int(bool(faults-set(old['errors']))))
            assert not d['bills']or valid or 'charge'in faults
    assert rows['close95']==rows['small']and rows['safe95']==rows['alias']
    return groups
if __name__=='__main__':
    q=Path(sys.argv[1])
    cs={'/'.join(map(str,v)):v for v in examples()}
    programs={'base94':(q/'arms/base94.py').read_bytes(),'close95':(q/'arms/close95.py').read_bytes(),**dict(trials(q))}
    assert sha(programs['base94'])==I['BASE']and sha(programs['proof95'])==I['PIN']
    rows={}
    for arm,code in programs.items():
        p=q/'arms'/('card-'+arm+'.py')
        p.write_bytes(code)
        pair=W['F']['load'](str(p))
        rows[arm]={k:W['play'](pair,*v)for k,v in cs.items()}
        print(arm,Counter(t for r in rows[arm].values()for t in r['errors']),flush=True)
    data=summarize(rows,cs)
    f=q/'cards.json.xz'
    f.write_bytes(lzma.compress(pack(rows),preset=3))
    (q/'cards.json').write_text(json.dumps(dict(programs={a:sha(b)for a,b in programs.items()},cases=sha(pack(cs)),archive=sha(f.read_bytes()),results=data),sort_keys=True,indent=1)+'\n')
