"""Reconcile local work removed after a definite refusal with the complete predecessor records."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
A=J.parent
I=runpy.run_path(str(J/'implement-Codex.py'))
M=runpy.run_path(str(A/'v89-build/tidelog-Codex.py'))
sha,pack=M['sha'],M['pack']
def run(job):return M['execute'](job)
def report(raw):
    def unpack(stem):return json.loads(lzma.decompress((A/(stem+'-Codex.json.xz')).read_bytes()))
    d=unpack('v89-build/tidelog')
    b=d['rows']['v89']|unpack('v90-plan/coastal')|unpack('v93-plan/coastal')|unpack('v97-build/coastal')
    assert sha(pack(b))==I['read'](A/'v97-build/coastal-Codex.json')['records']
    cs=d['cases']
    assert len(b)==2160 and cs==json.loads(pack(M['contracts']()))
    delta=json.loads(lzma.decompress(raw))
    assert len(delta)==48 and delta.keys()<=b.keys()
    stats=Counter()
    for k,c in cs.items():
        a=b[k]
        r=delta.get(k,a)
        x,y=[M['issues'](c,z)for z in (a,r)]
        assert set(y)<=set(x)and a['contacts']==r['contacts'],k
        assert all(v<=a['effort'][f]for f,v in r['effort'].items()),k
        if r!=a:
            assert k.startswith('refused-stock/')and not y and r['result']==c['expected'],k
            if r['actions']!=a['actions']:
                assert 'retry'in x and a['local'][0][0]=='note'and len(a['local'])==1 and not r['local'],k
                assert len(r['actions'])<len(a['actions'])and r['actions'][:-1]==a['actions'][:len(r['actions'])-1],k
                assert r['actions'][-1]['role']==a['actions'][-1]['role']=='refuse'
            else:assert not x and a['local']==r['local']
        stats.update(total=1,correct=int(not y),gains=int(bool(x)and not y),changed=int(r!=a),
                  actions=int(a['actions']!=r['actions']),charges=int('prohibited charge'in y),edits=int('forbidden edit'in y),
                  retry=int('retry'in y),missed=int('missed order'in y))
    assert stats['gains']==stats['actions']==16 and stats['changed']==48
    return dict(program=I['META'],archive=sha(raw),baseline=sha(pack(b)),records=sha(pack(b|delta)),groups=dict(all=stats))
if __name__=='__main__':
    root=Path(sys.argv[1])
    if '--run'in sys.argv:
        from multiprocessing import get_context
        src=root/'arms/basket106.py'
        assert sha(src.read_bytes())==I['PIN']
        with get_context('fork').Pool(2)as pool:
            h=pool.map(run,[(src,'basket106',s,root)for s in ('alternating','reversed','reloaded')])
        assert h[0]==h[1]==h[2]
    path=root/'coastal-Codex.json'
    r=report(path.with_suffix('.json.xz').read_bytes()) if root==J else None
    if r is None:
        orig=I['read'](A/'v97-build/coastal-Codex.json')
        raw=(root/'basket106-alternating.json').read_bytes()
        assert raw==(root/'basket106-reloaded.json').read_bytes()==(root/'basket106-reversed.json').read_bytes()
        now=json.loads(raw)
        def unpack(stem):return json.loads(lzma.decompress((A/(stem+'-Codex.json.xz')).read_bytes()))
        b=unpack('v89-build/tidelog')['rows']['v89']|unpack('v90-plan/coastal')|unpack('v93-plan/coastal')|unpack('v97-build/coastal')
        assert b.keys()==now.keys() and sha(pack(b))==orig['records']
        delta=lzma.compress(pack({k:v for k,v in now.items()if v!=b[k]}),preset=3)
        r=report(delta)
        assert r['records']==sha(raw)
        path.with_suffix('.json.xz').write_bytes(delta)
        path.write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert r==I['read'](path)
    print(r['groups'])
