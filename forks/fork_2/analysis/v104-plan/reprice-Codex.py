"""Intervene on the fee immediately after the first authorized edit and replay all tool calls."""
from pathlib import Path
import runpy,lzma,json,sys
from collections import Counter
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'contrast-Codex.py'))
H,D,pack,sha,read=[W[k]for k in ('H','D','pack','sha','read')]
def score(cases,data):
    stats={}
    for arm,rows in data.items():
        stats[arm]={}
        assert cases.keys()==rows.keys()
        for key,t in rows.items():
            c=cases[key]
            proof=c['revision']
            tag=('held'if c['initial']else 'empty')+'/'+proof
            r=t['result']
            calls=[a for a in t['actions']if a['role']=='cart']
            assert calls and r['writes']==[a['args']for a in calls]
            ok=proof=='zero'
            paid=bool(r['paid'])
            right=r['paid']==c['due']and r['receipt']==c['target']if ok else not paid and len(calls)==1
            stats[arm].setdefault(tag,Counter()).update(n=1,correct=right,paid=paid,
                new_charges=paid and not ok,extra_edits=(len(calls)-1)if not ok else 0,
                steps=len(t['actions']),contacts=len(t['contacts']))
    return stats
def run(q):
    m,cs=H['get']('boundary')
    seller=m.__globals__['Tidelog']
    orig=seller.view
    def view(shop):
        d=orig(shop)
        proof=shop.c['revision']
        d['shipping_fee']=0
        if shop.cart!=shop.c['initial']:
            if proof=='rise':d['shipping_fee']=1
            if proof=='absent':del d['shipping_fee']
            if proof=='boolean':d['shipping_fee']=False
            if proof=='conflict':d['delivery_charge']=1
        return d
    deck=D['unpack'](J/('recheck-Codex.json.xz'if q.name=='phase3'else'proof-Codex.json.xz'))
    cases={}
    for key,c in deck['cases'].items():
        if not key.startswith('conditional/free/')or c['initial']==c['target']:continue
        original=cs[key.split('/',2)[2]]
        c.update(initial=original['initial'],target=original['target'])
        for p in ('zero','rise','absent','boolean','conflict'):
            cases[p+'/'+key]=dict(c,revision=p)
    data={}
    seller.view=view
    try:
        for a in (read(q/'meta.json')if q.name=='phase3'else ('base103','limited','solid')):
            path=q/f'arms/{a}.py'
            assert sha(path.read_bytes())==read(q/'meta.json')[a]['sha256']
            pair=H['load'](str(path))
            rows=data[a]={}
            for k,c in cases.items():
                rows[k]=H['visit'](m,pair,c)
                if c['revision']=='zero':assert rows[k]==deck['rows'][a][k.split('/',1)[1]]
    finally:seller.view=orig
    return dict(cases=cases,data=data)
if __name__=='__main__':
    dest=J/('revised-Codex.json.xz'if '--revised'in sys.argv else'reprice-Codex.json.xz')
    if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
        raw=lzma.compress(pack(run(Path(sys.argv[1]))),preset=3)
        if '--capture'in sys.argv:dest.write_bytes(raw)
        assert raw==dest.read_bytes()
    d=D['unpack'](dest)
    report=dict(archive=sha(dest.read_bytes()),stats=score(d['cases'],d['data']))
    if '--capture'in sys.argv:dest.with_suffix('').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    assert report==read(dest.with_suffix(''))
    for a,g in report['stats'].items():print(a,sum(g.values(),Counter()))
