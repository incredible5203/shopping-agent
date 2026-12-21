"""Measure distinct payment controls across the previously frozen field catalog."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,multiprocessing
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J.parent/'v89-plan/field-Codex.py'))
M,sha,pack=R['M'],R['sha'],R['pack']
arms=('slim','scope','waiver','wait90','paired','label','wide','stretch')
def control():
    data=json.loads(lzma.decompress((J.parent/'v88-build/meridian-Codex.json.xz').read_bytes()))
    baseline=data['rows']['v88']|json.loads(lzma.decompress((J.parent/'v89-plan/field-Codex.json.xz').read_bytes()))
    assert sha(pack(baseline))==json.loads((J.parent/'v89-plan/field-Codex.json').read_bytes())['records']
    assert json.loads(pack(M['contracts']()))==data['cases']
    return baseline,data['cases']
def run(job):
    q,a=job
    src=q/f'arms/{a}.py'
    assert src.read_text()==T['build'](a)
    pair=M['FIX']['load'](str(src))
    b,cs=control()
    rows={}
    for i,(k,c)in enumerate(M['contracts']().items(),1):
        v=json.loads(pack(M['visit'](pair,c)))
        if v!=b[k]:rows[k]=v
        if i%1024==0:print(a,i,len(rows),flush=True)
    for k in list(cs)[::-53]:
        assert json.loads(pack(M['visit'](pair,cs[k])))==rows.get(k,b[k])
    (q/f'field-{a}.json').write_bytes(pack(rows))
def score(q):
    b,cs=control()
    f=q/'field-Codex.json.xz'
    if q!=J:f.write_bytes(lzma.compress(pack({a:json.loads((q/f'field-{a}.json').read_bytes())for a in arms}),preset=4))
    delta=json.loads(lzma.decompress(f.read_bytes()))
    result=dict(sha256=sha(f.read_bytes()),cases=sha(pack(cs)),arms={})
    assert not delta['slim'] and not delta['scope'].keys()&delta['waiver'].keys()
    assert delta['wait90']==delta['scope']|delta['waiver']
    for a in ('base89',*arms):
        rows=b|delta.get(a,{})
        groups={}
        for k,r in rows.items():
            first=b[k]
            spec=cs[k]
            x,y=[M['issues'](spec,w)for w in (first,r)]
            gain=bool(x)and not y
            adverse=any(v!=first['result'][key]and v!=spec['expected'][key]for key,v in r['result'].items())
            extra=any(v>first['effort'][f]for f,v in r['effort'].items())
            if a in ('scope','waiver','wait90','slim'):
                assert not(set(y)-set(x)or adverse or extra),k
                assert r['contacts']==first['contacts']and r['local']==first['local'],k
                assert (first['actions']!=r['actions'])==gain,k
            for key in ('all',spec['script'],spec['shape'],spec['style'],spec['route']):
                groups.setdefault(key,Counter()).update(total=1,correct=int(not y),gains=int(gain),loss=int(not x and bool(y)),
                    new=int(bool(set(y)-set(x))),adverse=int(adverse),higher=int(extra),actions=int(first['actions']!=r['actions']),
                    paid=int('unapproved charge'in y),edits=int('forbidden edits'in y),missed=int('missed order'in y))
        print(a,groups['all'],flush=True)
        result['arms'][a]=dict(groups=groups,program=T['meta'](T['build'](a)),records=sha(pack(rows)))
    dest=q/'field-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==json.loads(pack(result))
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        with multiprocessing.get_context('fork').Pool(3)as workers:workers.map(run,[(q,a)for a in arms])
    score(q)
