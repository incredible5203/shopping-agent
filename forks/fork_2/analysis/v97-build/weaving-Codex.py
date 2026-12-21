"""Reconcile protected baskets and interruptions against frozen v96 with unchanged contracts."""
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
import sys,runpy,json,lzma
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
    paths=[I['F']/'agent_v96.py',q/'arms/pair97.py']
    assert [sha(p.read_bytes())for p in paths]==[I['BASE'],I['PIN']]
    with get_context('fork').Pool(3)as pool:
        rows=json.loads(pack(pool.map(job,[(n,p) for n in cases for p in paths])))
    changes={}
    results={}
    for i,(tag,cs)in enumerate(cases.items()):
        b,t=rows[2*i:2*i+2]
        group='edits' if tag=='interruptions'else tag
        ref=read(A/f'v94-plan/retention-{group}.json')[tag]
        assert sha(pack(b))==ref['sha256']
        assert cs.keys()==b.keys()==t.keys()
        diff=changes[tag]={k:[b[k],r]for k,r in t.items()if r!=b[k]}
        print(tag,len(diff),list(diff)[:10],flush=True)
        (q/(tag+'-raw.xz')).write_bytes(lzma.compress(pack(diff)))
        delta=Counter()
        for k,(old,new) in diff.items():
            assert old['errors']and not new['errors'],(k,old['errors'],new['errors'])
            for field in ('contacts','local_inference','prompts','messages','questions','unavailable'):
                if field in new:assert old[field]==new[field]
            effort='effort'if 'effort'in new else'resources'
            assert all(v<=old[effort][f]for f,v in new[effort].items())
            if tag!='interruptions':
                assert new['actual']==cs[k]['expected'],k
                assert not new['actual']['writes'] and not new['actual']['paid']
                delta.update(writes_removed=len(old['actual']['writes']),charges_removed=int(bool(old['actual']['paid'])))
        correct=sum(not r['errors']for r in t.values())
        assert correct==ref['correct']+len(diff)
        results[tag]=dict(baseline=ref['sha256'],observed=sha(pack(t)),visits=len(cs),gains=len(diff),correct=correct,changes=delta)
    rejected=unpack(J/'unpaired-Codex.json.xz')
    assert set(rejected)==set(changes['weaving'])
    assert all(v[0]==changes['weaving'][k][0]for k,v in rejected.items())
    risk={k:r['actual']['paid']for k,(b,r)in rejected.items()if not b['actual']['paid'] and r['actual']['paid']}
    assert sorted(risk.values())==[845,845]
    raw=lzma.compress(pack(changes),preset=3)
    (q/'weaving-Codex.json.xz').write_bytes(raw)
    result=dict(source=I['PIN'],archive=sha(raw),groups=results,unpaired=dict(source=I['UNPAIRED'],risk=risk,archive=sha((J/'unpaired-Codex.json.xz').read_bytes())))
    (q/'weaving-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
def edits(q):
    scorer=runpy.run_path(str(E/'score-edits-Codex.py'))
    ref=unpack(E/'edits-Codex.json.xz')
    retained=read(A/'v94-plan/retention-edits.json')
    assert set(retained)-{'interruptions'}==set(scorer['panels'])
    for n in scorer['panels']:
        r=read(q/f'{n}-pair97.json')
        stats=scorer['check'](ref[n]['current']|ref[n]['patch'],r,True)
        assert dict(n=len(r),stats=stats,sha256=sha(pack(r)))==retained[n],n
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
