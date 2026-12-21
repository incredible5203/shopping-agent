"""Reconcile per-visit effects and preserve adverse alternatives."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
from hashlib import sha256
J=Path(__file__).parent
B=Path('forks/fork_2/analysis/v86-plan')
T=runpy.run_path(str(J/'edit-Codex.py'))
unpack=lambda p:json.loads(lzma.decompress(p.read_bytes()))
read=lambda p:json.loads(p.read_bytes())
panels=('stop','more','blind','envelope','wax','prior','fan')
arms=('current','keep','again','patch')
def check(before,after,strict):
    c=Counter()
    assert before.keys()==after.keys()
    for k,b in before.items():
        r=after[k]
        if k.startswith(('novel/8/','novel/9/')):
            assert b==r
            continue
        x,y=b['public'],r['public']
        gains=bool(b['errors'])and not r['errors']
        losses=not b['errors']and bool(r['errors'])
        assert all(x[n]==y[n]for n in ('cost','models','receipt','attempts','messages','paid','status')),(k,b,r)
        assert not y['cost']and not y['models']
        if strict:
            assert set(r['errors'])<=set(b['errors']),k
            assert y['steps']<=x['steps'],k
            if x!=y:assert gains and r['goal']=='stop' and not y['writes'],k
            if not gains:assert x==y
        c.update(cases=1,correct=int(not r['errors']),gains=int(gains),losses=int(losses),changed=int(x!=y),
                 states=int(b['states']!=r['states']),edits=len(y['writes']),prohibited=len(y['writes'])if r.get('goal')=='stop'else 0,
                 steps=y['steps'],contacts=len(y['messages']),attempts=y['attempts'],charged=int(bool(y['paid'])),
                 new_errors=int(bool(set(r['errors'])-set(b['errors']))))
    return c
def archive(q):
    data={}
    for p in panels:
        group=data[p]={}
        for a in ((*arms,'greedy','prefix')if p=='fan'else arms):
            rows=read(q/f'{p}-{a}.json')
            group[a]={k:v for k,v in rows.items()if a=='current'or v!=group['current'][k]}
    return lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode())
def score(data):
    old=unpack(B/'cases-Codex.json.xz')['cancellation']
    wax=unpack(B/'after-freeze-Codex.json.xz')
    groups={}
    totals={a:Counter()for a in arms}
    for p in panels:
        group=groups[p]={}
        before=data[p]['current']
        if p!='fan':assert before==(wax if p=='wax'else old[p])['attributed']
        for a,delta in data[p].items():
            comp=group[a]=check(before,before|delta,a in arms)
            if p in ('stop','more','blind','envelope'):totals[a].update(comp)
            if p=='prior':assert comp['changed']==0
    return dict(panels=groups,previous=totals)
if __name__=='__main__':
    assert __debug__ and sys.flags.isolated
    if sys.argv[1]=='--archive':
        q=J
        blob=(q/'edits-Codex.json.xz').read_bytes()
    else:
        q=Path(sys.argv[1])
        blob=archive(q)
    result=score(json.loads(lzma.decompress(blob)))
    result['archive_sha256']=sha256(blob).hexdigest()
    result['arms']={}
    for arm in (*arms,'greedy','prefix'):
        if sys.argv[1]=='--archive':
            raw=(B.parent.parent/'agent_v86.py').read_bytes()
        else:raw=(q/'arms/current.py').read_bytes()
        assert sha256(raw).hexdigest()==T['PIN']
        candidate=T['build'](raw.decode(),arm).encode()
        if sys.argv[1]!='--archive':assert candidate==(q/f'arms/{arm}.py').read_bytes()
        result['arms'][arm]=dict(bytes=len(candidate),sha256=sha256(candidate).hexdigest())
    if sys.argv[1]=='--archive':assert result==read(q/'edits-Codex.json')
    else:
        (q/'edits-Codex.json.xz').write_bytes(blob)
        (q/'edits-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    for n,r in [('previous',result['previous']),('wax',result['panels']['wax']),('fan',result['panels']['fan'])]:
        for a,v in r.items():print(n,a,*[v[k]for k in ('cases','correct','gains','losses','edits','prohibited','steps','contacts','attempts','charged','states')])
