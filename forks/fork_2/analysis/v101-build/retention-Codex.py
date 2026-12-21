"""Reconstruct the five changed auxiliary panels and score with their original expectations."""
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
    v=A/'v100-build'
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
    groups={}
    for n,r in doc['panels'].items():
        if n not in ('continuation','lighting','fresh','museum','pairs'):
            assert r==old['panels'][n] and d[n]==base[n]
            continue
        if n=='pairs':
            b=load(A/'v88-plan/equivalence-Codex.json.xz')['terms88']|load(A/'v89-plan/pairs-Codex.json.xz')['joint89']|load(p/'other-Codex.json.xz')[n]|prev[n]
        else:b=raw['rows']['v89'][n]|diff[n]|prev[n]
        assert not base[n]and sha(pack(b))==old['panels'][n]['current']==r['previous']
        t=b|d[n]
        assert len(t)==len(b)==r['total'] and sha(pack(t))==r['current']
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
        groups[n]=stats
    assert sum(s['gained']for s in groups.values())==640
    return groups
if __name__=='__main__':
    r=report(Path(sys.argv[1]))
    print(r)
