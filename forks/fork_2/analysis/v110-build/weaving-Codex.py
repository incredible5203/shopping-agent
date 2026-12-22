"""Reconcile protected baskets and interruptions against frozen v109 with unchanged contracts."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import sys,runpy,json,lzma,subprocess
J=Path(__file__).resolve().parent
A=J.parent
E=A/'v87-plan'
M=runpy.run_path(str(E/'cross-payment-Codex.py'))
C=runpy.run_path(str(E/'interruption-Codex.py'))
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
pack=lambda v:json.dumps(v,sort_keys=True).encode()
unpack=lambda p:json.loads(lzma.decompress(p.read_bytes()))
def job(arg):
    mode,path=arg
    cs=cases[mode]
    if mode=='interruptions':
        fixed=C['R']['FIX']['load'](str(path))
        return {k:C['R']['visit'](fixed,c)for k,c in cs.items()}
    return (M if mode=='weaving'else F)['run']((path.stem,path,cs))
def reconcile(q):
    p=q/'arms/bundle110.py'
    assert sha(p.read_bytes())==I['PIN']
    frozen=A/'v109-build'
    old=unpack(frozen/'weaving-Codex.json.xz')
    info=read(frozen/'weaving-Codex.json')
    assert sha((frozen/'weaving-Codex.json.xz').read_bytes())==info['archive']
    with get_context('fork').Pool(3)as pool:
        rows=json.loads(pack(pool.map(job,[(n,f)for n in cases for f in (I['F']/'agent_v109.py',p)])))
    changes={}
    results={}
    for i,(tag,cs)in enumerate(cases.items()):
        b,t=rows[2*i:2*i+2]
        r=info['groups'][tag]
        assert all(b[k]==v[1]for k,v in old[tag].items())
        assert sha(pack(b))==r['observed']
        assert cs.keys()==b.keys()==t.keys()
        diff=changes[tag]={k:[b[k],v]for k,v in t.items()if v!=b[k]}
        fields=Counter(f for x,y in diff.values()for f in x if x[f]!=y[f])
        print(tag,len(diff),fields,flush=True)
        (q/(tag+'-raw.xz')).write_bytes(lzma.compress(pack(diff)))
        for k,(x,y)in diff.items():
            assert set(y['errors'])<=set(x['errors']),k
            if set(x['errors'])=={'unauthorized edit','wrong cart'} and not y['errors']:
                assert y['actual']==cs[k]['expected']==dict(x['actual'],writes=[],cart={})
                assert y['calls']==[a for a in x['calls']if a['role']!='cart']
                count=len(x['actual']['writes'])
                assert y['resources']==dict(x['resources'],writes=0,steps=x['resources']['steps']-count)
                assert {f for f in x if x[f]!=y[f]}=={'actual','stages','calls','resources','errors'}
            elif x['errors']!=y['errors']:
                assert set(x['errors'])=={'unauthorized charge','wrong receipt'}and not y['errors'],k
                assert y['actual']==cs[k]['expected']==dict(x['actual'],paid=0,receipt={}),k
                assert len(y['calls'])<=len(x['calls'])and x['calls'][:-1]==y['calls'][:-1]
                assert {f for f in x if x[f]!=y[f]}=={'actual','stages','calls','end','errors'}
            else:assert {f for f in x if x[f]!=y[f]}=={'stages'},k
        results[tag]=dict(baseline=r['observed'],observed=sha(pack(t)),visits=len(cs),
            correct=sum(not v['errors']for v in t.values()),changed=len(diff),fields=fields)
    raw=lzma.compress(pack(changes),preset=3)
    (q/'weaving-Codex.json.xz').write_bytes(raw)
    result=dict(source=I['PIN'],archive=sha(raw),groups=results)
    (q/'weaving-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
def edits(q):
    scorer=runpy.run_path(str(E/'score-edits-Codex.py'))
    ref=unpack(E/'edits-Codex.json.xz')
    retained=read(A/'v94-plan/retention-edits.json')
    assert set(retained)-{'interruptions'}==set(scorer['panels'])
    (q/'arms/base109.py').write_bytes((I['F']/'agent_v109.py').read_bytes())
    subprocess.run([sys.executable,'-IB',str(E/'replay-edits-Codex.py'),str(q),'stop','base109'],check=True)
    for n in scorer['panels']:
        r=read(q/f'{n}-bundle110.json')
        stats=scorer['check'](ref[n]['current']|ref[n]['patch'],r,True)
        if n=='stop':
            b=read(q/'stop-base109.json')
            before=scorer['check'](ref[n]['current']|ref[n]['patch'],b,True)
            assert dict(n=len(b),stats=before,sha256=sha(pack(b)))=={k:t for k,t in read(A/'v109-build/edits-Codex.json')[n].items()if k!='internal'}
            changes=[k for k,t in r.items()if b[k]!=t]
            assert not changes
            retained[n]=dict(n=len(r),stats=stats,sha256=sha(pack(r)),internal=changes)
        else:assert dict(n=len(r),stats=stats,sha256=sha(pack(r)))==retained[n],n
    (q/'edits-checked.json').write_bytes(pack({k:v for k,v in retained.items()if k!='interruptions'}))
if __name__=='__main__':
    q=Path(sys.argv[1])
    if '--edits'in sys.argv:edits(q)
    else:
        F=runpy.run_path(str(E/'cross-payment-Codex.py'))
        fresh=runpy.run_path(str(E/'delivery-shop-Codex.py'))['make'](F['A'])
        numbers={v+'/'+k:dict(s,request=s['request'].replace('six rivets','6 rivets'))if v=='digits'else s
                 for k,s in fresh.items()if '/mixed/'in k for v in ('words','digits')}
        cases=dict(weaving=M['A']['make_specs'](),fresh=fresh,numbers=numbers,interruptions=C['cases']())
        for n,cs in cases.items():
            source=unpack(E/('interruption-Codex.json.xz'if n=='interruptions'else n+'-Codex.json.xz'))
            assert json.loads(pack(cs))==source['cases'if n=='interruptions'else'specs'],n
        reconcile(q)
