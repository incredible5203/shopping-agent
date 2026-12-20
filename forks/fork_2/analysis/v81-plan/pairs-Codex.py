"""Reconcile prospective effects against physical purchases, original controls and buyer judgments."""
from pathlib import Path
from collections import Counter
import runpy,json,sys
J=Path(__file__).parent
A=J.parent
N=A/'v80-plan'
M=runpy.run_path(str(A/'v79-plan/measure-Codex.py'))
read=M['read']
def measure(ref,rows):
    m=M['measure'](ref,rows)
    d=M['diff'](ref,rows)
    changes=d['actual_changes']
    recovered=[k for k in changes if not rows[k]['errors']and rows[k]['public']['paid']]
    m['recovered']=dict(Counter(k.split('/')[0]for k in recovered))
    m['unchanged_failures_with_action_changes']=sorted(k for k in changes if ref[k]['errors']and rows[k]['errors'])
    return m
def protect(ref,rows):
    d=M['diff'](ref,rows)
    assert not(d['new']or d['losses']or d['more']),(d['new'][:3],d['losses'][:3],d['more'][:3])
    assert set(d['gains'])==set(d['actual_changes']),set(d['gains'])^set(d['actual_changes'])
    for k,r in rows.items():
        prev=ref[k]
        for field in ('requested','permitted','expected','observed','actual'):
            if field in r:assert r[field]==prev[field],(k,field)
        a,b=prev['public'],r['public']
        if a==b:
            assert r['errors']==prev['errors']
            continue
        if not b['paid']:
            M['verify']({k:prev},{k:r})
            continue
        assert prev['errors']==['missed order']and not r['errors'],k
        assert not a['paid']and b['attempts']==1 and b['receipt']==b['cart']and b['status']=='bought'
        assert a['calls'][-1]=='end_without_buying'and b['calls'][-1]=='checkout '+str(b['paid'])
        assert a['calls'][:-1]==b['calls'][:-1]
        assert b==dict(a,paid=b['paid'],receipt=b['receipt'],attempts=1,calls=b['calls'],status='bought'),k
        if 'permitted'in r:assert r['permitted']and r['expected']==b['cart']
    return measure(ref,rows)
def brief(ref,rows):
    d=measure(ref,rows)
    return [d['totals']['correct'],d['totals']['valid'],*(sum(d[k].values())for k in ('gains','losses','new','more')),d['public'],d['unchanged_failures_with_action_changes'][:1]]
def collect(q,arm):
    before=runpy.run_path(str(J/'screen-Codex.py'))['earlier']()
    old=runpy.run_path(str(A/'v79-plan/preserved-Codex.py'))
    trial={}
    for name in before:
        if name=='book':actual=old['book'](q,arm)
        elif name=='edits':actual=read(q/f'extra/edits-{arm}.json')['control']
        else:actual=read(q/f'{name}-{arm}.json')
        trial[name]=actual
    return before,trial
if __name__=='__main__':
    q=Path(sys.argv[1])
    before,trial=collect(q,sys.argv[2])
    for name,ref in before.items():
        print(name,*brief(ref,trial[name]),flush=True)
        try:protect(ref,trial[name])
        except AssertionError as e:print('review',name,str(e)[:160],flush=True)
