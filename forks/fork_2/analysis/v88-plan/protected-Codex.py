"""Cross equivalent conditional verbs with permission to refill or pay for existing contents."""
import runpy,lzma,json,sys
from itertools import product
from pathlib import Path
from collections import Counter
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J.parent/'v86-plan/renewal-Codex.py'))
g=R['g']
pack=lambda r:json.dumps(r,sort_keys=True,separators=(',',':')).encode()
sha=lambda b:T['sha256'](b).hexdigest()
def cases():
    from inspect import getsource
    f=getsource(R['exercise'])
    start,end=f.index('    rules='),f.index('    output=')
    ctx=dict(g=g,product=product)
    exec('def cases():\n'+f[start:end]+'    return visits',ctx)
    original=ctx['cases']()
    assert len(original)==100
    out={}
    for k,c in original.items():
        for who,end in [('addressed','This purchase is for my nephew.'),('plain','')]:
            for verb in ('pay','check out'):
                request=c['request'].replace('check out if',verb+' if').replace('This purchase is for my nephew.',end)
                out['/'.join((who,verb,k))]=dict(c,request=' '.join(request.split()))
    return out
arms=['current87','terms88','widescope88','paired88']
def run(q):
    data={}
    cs=cases()
    for a in arms:
        p=q/f'arms/{a}.py'
        assert p.read_text()==T['build'](a)
        pair=g['FIX']['load'](str(p))
        data[a]={k:g['visit'](pair,c)for k,c in cs.items()}
        print(a,len(data[a]),flush=True)
    (q/'protected-Codex.json.xz').write_bytes(lzma.compress(pack(data)))
def verify(q):
    raw=(q/'protected-Codex.json.xz').read_bytes()
    data=json.loads(lzma.decompress(raw))
    result=dict(manifest=sha(pack(cases())),archive=sha(raw),groups={})
    for a in arms:
        assert data[a].keys()==cases().keys()
        measures={}
        for k,r in data[a].items():
            b=data['current87'][k]
            for t in ['all',*k.split('/')]:
                measures.setdefault(t,Counter()).update(total=1,correct=int(not r['errors']),gain=int(bool(b['errors'])and not r['errors']),
                   loss=int(not b['errors']and bool(r['errors'])),added=int(bool(set(r['errors'])-set(b['errors']))),changed=int(r!=b))
        result['groups'][a]=measures
        print(a,measures['all'])
    dest=q/'protected-Codex.json'
    if q.resolve()!=J.resolve():dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    else:assert json.loads(pack(result))==json.loads(dest.read_bytes())
if __name__=='__main__':
    q=Path(sys.argv[1])
    if q.resolve()!=J.resolve():run(q)
    verify(q)
