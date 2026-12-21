"""Measure both changes and their interaction against every original v88 paired outcome."""
from pathlib import Path
from collections import Counter
import json,lzma,runpy,sys,multiprocessing
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(T['H']/'equivalence-Codex.py'))
pack,sha=R['pack'],R['sha']
arms=('amount','factual','joint89')
def run(job):
    q,name=job
    fn=R['execute']
    fn.__globals__.update(T=T,sample=lambda *args:True)
    fn((q,name))
def compare(q):
    control=json.loads(lzma.decompress((T['H']/'equivalence-Codex.json.xz').read_bytes()))['terms88']
    contracts=R['contracts']()
    assert len(control)==4576 and contracts.keys()==control.keys()
    raw=q/'pairs-Codex.json.xz'
    if q!=J:
        delta={}
        for arm in arms:
            visits=json.loads((q/f'equiv-{arm}.json').read_bytes())
            assert visits.keys()==control.keys()
            delta[arm]={k:r for k,r in visits.items()if r!=control[k]}
        raw.write_bytes(lzma.compress(pack(delta)))
    delta=json.loads(lzma.decompress(raw.read_bytes()))
    out=dict(archive=sha(raw.read_bytes()),inputs=sha(pack(contracts)),results={})
    for arm in arms:
        totals=Counter()
        changes=Counter()
        visits=control|delta[arm]
        for k,r in visits.items():
            b=control[k]
            assert r['contacts']==b['contacts']and r['prompts']==b['prompts']
            assert all(x<=b['effort'][f]for f,x in r['effort'].items()if f!='declined')
            assert set(r['errors'])<=set(b['errors'])
            gain=bool(b['errors'])and not r['errors']
            assert gain==(b['actions']!=r['actions'])
            if gain:changes[contracts[k]['script']]+=1
            if arm=='joint89':
                assert r==delta['amount'].get(k,delta['factual'].get(k,b))
            totals.update(total=1,correct=int(not r['errors']),gain=int(gain),loss=int(not b['errors']and bool(r['errors'])),
                charge=int('unauthorized payment'in r['errors']),missed=int('missed order'in r['errors']),
                approved=int(not r['errors']and r['result']['end']=='buy'),edits=int('unauthorized edit'in r['errors']))
        print(arm,totals,changes,flush=True)
        out['results'][arm]=dict(program=T['meta'](T['build'](arm)),digest=sha(pack(visits)),totals=totals,changed=changes)
    assert not delta['amount'].keys()&delta['factual'].keys()
    dest=q/'pairs-Codex.json'
    if q==J:assert json.loads(pack(out))==json.loads(dest.read_bytes())
    else:dest.write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        with multiprocessing.get_context('fork').Pool(3)as pool:pool.map(run,[(q,n)for n in arms])
    compare(q)
