"""Replay the published hardware and orchard quantity studies against the pinned source."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,runpy,json,lzma
J=Path(__file__).parent
Z=runpy.run_path(str(J/'words-Codex.py'))
A=Z['A']
P=A/'v87-plan'
source=Z['control']()
spelling=runpy.run_path(str(P/'spelling-Codex.py'))
R=spelling['R']
trial=runpy.run_path(str(A/'v86-plan/arrival-Codex.py'))
raw=Z['raw']
digest=Z['digest']
def load(name):
    b=(P/(name+'-Codex.json.xz')).read_bytes()
    info=json.loads((P/(name+'-Codex.json')).read_bytes())
    assert digest(b)==info.get('archive',info.get('sha256'))
    return json.loads(lzma.decompress(b))
def inputs():
    shop=runpy.run_path(str(P/'delivery-shop-Codex.py'))['make'](trial)
    numbers={}
    for k,s in shop.items():
        if '/mixed/' not in k:continue
        numbers['words/'+k]=s
        numbers['digits/'+k]=dict(s,request=s['request'].replace('six rivets','6 rivets'))
    a=load('numbers')
    b=load('spelling')
    c=load('revised-payment')
    d=json.loads((P/'revised-payment-Codex.json').read_bytes())
    assert d['programs']['verified']==Z['PIN']
    cases={'numbers':numbers,'spelling':spelling['contracts']()}
    assert json.loads(raw(cases['numbers']))==a['specs']and json.loads(raw(cases['spelling']))==b['cases']
    prior={'numbers':a['rows']['joint']|c.get('numbers-verified',{}),'spelling':b['rows']['together']}
    assert digest(json.dumps(prior['spelling'],sort_keys=True).encode())==json.loads((P/'revised-stores-Codex.json').read_bytes())['verified']['quantities']['sha256']
    return cases,prior
def assess(old,new):
    delta=Counter()
    for k,r in new.items():
        p=old[k]
        effort='effort'if 'effort'in r else 'resources'
        delta.update(correct=int(not r['errors']),cases=1,ordered=int(bool(r['actual'].get('checkout',r.get('end')=='buy'))and not r['errors']),
            gained=int(bool(p['errors'])and not r['errors']),lost=int(not p['errors']and bool(r['errors'])),new_error=int(bool(set(r['errors'])-set(p['errors']))),
            higher=int(any(v>p[effort][f]for f,v in r[effort].items())),effects=int(r['actual']!=p['actual']),
            changed=int(r!=p),changed_pass=int(not p['errors']and r['actual']!=p['actual']))
        delta.update(r['errors'])
    return delta
def main(q,src,extra,check):
    cases,prior=inputs()
    programs=Z['configured'](src,extra)
    report=dict(programs={k:Z['signature'](s)for k,s in programs.items()},stats={})
    f=q/'words-transfer-Codex.json.xz'
    g=q/'words-transfer-Codex.json'
    if not check:
        q.mkdir(exist_ok=True,parents=True)
        changed={}
        with TemporaryDirectory(dir=q)as folder:
            for name,s in programs.items():
                tmp=Path(folder)/(name+'.py')
                tmp.write_text(s)
                changed[name]={}
                for group,specs in cases.items():
                    if group=='numbers':rows=trial['run_arm']((name,tmp,specs))
                    else:
                        pair=R['FIX']['load'](str(tmp))
                        rows={k:R['visit'](pair,c)for k,c in specs.items()}
                        for k in list(rows)[::-23]:assert R['visit'](pair,specs[k])==rows[k]
                    rows=json.loads(raw(rows))
                    assert rows.keys()==prior[group].keys()
                    changes={k:r for k,r in rows.items()if r!=prior[group][k]}
                    if name=='v87':assert not changes,(group,len(changes))
                    changed[name][group]=changes
                    print(name,group,dict(assess(prior[group],rows)),flush=True)
        f.write_bytes(lzma.compress(raw(changed),preset=5))
    data=json.loads(lzma.decompress(f.read_bytes()))
    assert set(programs)==set(data)
    for name in programs:
        stats=report['stats'][name]={}
        for group,initial in prior.items():
            altered=data[name][group]
            assert altered.keys()<=initial.keys()and all(r!=initial[k]for k,r in altered.items())
            if name=='v87':assert not altered
            latest=initial|altered
            stats[group]=dict(assess(initial,latest),sha256=digest(raw(latest)))
            if name in ('expanded','priced'):assert all(k.startswith('word')for k in altered),name
            assert not any(stats[group][k]for k in ('lost','new_error','higher','changed_pass'))
    report['archive']=digest(f.read_bytes())
    if check:assert json.loads(g.read_bytes())==report
    else:g.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':
    check=sys.argv[1]=='--archive'
    main(J if check else Path(sys.argv[1]),Path(sys.argv[2])if len(sys.argv)>2 else source,sys.argv[3:],check)
