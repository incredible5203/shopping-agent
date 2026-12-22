"""Reconstruct the product and cart panels and score with their original expectations."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
A=J.parent
M=runpy.run_path(str(A/'v89-plan/revision-Codex.py'))
pack,sha=M['pack'],M['sha']
def read(p):return json.loads(p.read_bytes())
def load(p):return json.loads(lzma.decompress(p.read_bytes()))
def report(root):
    p=A/'v90-plan'
    v=A/'v108-build'
    old=read(v/'survival-Codex.json')
    doc=read(root/'survival-Codex.json')
    assert set(doc['panels'])==set(old['panels'])
    for j in (v,root):
        assert sha((j/'survival-Codex.json.xz').read_bytes())==read(j/'survival-Codex.json')['archive']
    base=load(v/'survival-Codex.json.xz')
    d=load(root/'survival-Codex.json.xz')
    raw=load(p/'change-Codex.json.xz')
    diff=load(p/'change-wait-Codex.json.xz')
    prev=load(A/'v93-plan/survival-Codex.json.xz')
    plan=A/'v109-plan'
    legacy=read(plan/'products-Codex.json')['scale']['report']
    assert legacy['program']['sha256']==doc['source']
    delta=load(plan/'products-scale-Codex.json.xz')
    assert legacy['archive']==sha((plan/'products-scale-Codex.json.xz').read_bytes())
    groups={}
    for n,r in doc['panels'].items():
        if n in ('cart','protected'):
            if n=='cart':
                reference=load(p/'cart-cross-Codex.json.xz')['wait']|prev[n]
                driver=runpy.run_path(str(p/'cart-cross-Codex.py'))
                cases=driver['cases']()
                def errors(row):return set(driver['H']['issues'](cases[k],row))
            else:
                reference=(load(A/'v88-plan/protected-Codex.json.xz')['terms88']|
                    load(A/'v89-plan/protected-joint-Codex.json.xz')['joint89']|
                    load(p/'other-Codex.json.xz')[n]|prev[n])
                def errors(row):return set(row['errors'])
            original=reference|base[n]
            actual=reference|d[n]
            assert sha(pack(original))==old['panels'][n]['current']and sha(pack(actual))==r['current']
            assert original.keys()==actual.keys()
            stats=Counter()
            for k,x in original.items():
                y=actual[k]
                left,right=errors(x),errors(y)
                assert right<=left
                frame='frames'if n=='cart'else'stages'
                changed={name for name in y if x[name]!=y[name]}
                if left==right:assert changed<={frame}
                elif n=='cart':
                    assert left=={'checkouts','prohibited charge','receipt'} and not right
                    assert changed=={'actions','attempts','frames','result'}
                    assert x['actions'][:-1]==y['actions'][:-1]and x['actions'][-1]['role']=='buy'and y['actions'][-1]['role']=='refuse'
                    assert dict(x['result'],end='refuse',receipt={},paid=0,checkouts=0)==y['result']
                else:
                    assert left=={'unauthorized charge','wrong receipt'} and not right
                    assert changed=={'actual','calls','end','errors','stages'}
                    assert x['calls'][:-1]==y['calls'][:-1]and len(x['calls'])==len(y['calls'])
                    assert y['actual']==dict(x['actual'],paid=0,receipt={})
                stats.update(total=1,previous=not left,correct=not right,gained=bool(left and not right),
                    changed=x!=y,lost=0,new=0,result=bool(left!=right))
            assert (stats['total'],stats['changed'],stats['gained'])==((1056,0,0)if n=='cart'else(400,0,0))
            groups[n]=stats
            continue
        if n not in ('continuation','lighting','fresh','museum','pairs'):
            assert r==old['panels'][n] and d[n]==base[n]
            continue
        if n=='pairs':
            b=load(A/'v88-plan/equivalence-Codex.json.xz')['terms88']|load(A/'v89-plan/pairs-Codex.json.xz')['joint89']|load(p/'other-Codex.json.xz')[n]|prev[n]
        else:b=raw['rows']['v89'][n]|diff[n]|prev[n]
        assert sha(pack(b))==old['panels'][n]['previous']==r['previous']
        earlier=b|base[n]
        t=b|d[n]
        assert len(t)==len(b)==r['total'] and sha(pack(t))==r['current']
        b=earlier
        expected=legacy['panels'][n]
        assert sha(pack(b))==old['panels'][n]['current']==expected['control']
        assert t==b|delta[n] and sha(pack(t))==expected['observed']
        stats=Counter()
        for k,x in b.items():
            y=t[k]
            def errors(z):
                return set(z['errors'] if n=='pairs'else M['R']['R']['errors'](raw['cases'][n][k],z))
            left,right=errors(x),errors(y)
            assert right<=left and x['contacts']==y['contacts'],(n,k,left,right)
            if not left:assert x['result']==y['result']
            for field in ('cost','models','steps','reads','edits','requests','contacts'):
                assert y['effort'].get(field,0)<=x['effort'].get(field,0),(n,k,field)
            stats.update(total=1,correct=not right,previous=not left,gained=bool(left and not right),lost=bool(right and not left),
                         new=bool(right-left),changed=x!=y,result=x['result']!=y['result'])
        assert stats==expected['stats']
        groups[n]=stats
    assert sum(s['gained']for s in groups.values())==240
    return groups
if __name__=='__main__':
    r=report(Path(sys.argv[1]))
    print(r)
