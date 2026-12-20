"""Audit the controls, trial programs, actions, independent labels, replay and resource effects."""
import ast,sys,runpy,json,lzma,inspect
from pathlib import Path
from hashlib import sha256
from collections import Counter
M=Path(__file__).parent
A=M.parent
T=A/'v74-build'
F=A.parent
G=runpy.run_path(str(M/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def digest(v):return sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
prior=read(T/'validation-Codex.json')
def programs(q):
    expected=G['base'].encode()
    assert expected==(F/'agent_v74.py').read_bytes() and len(expected)==899450
    if '--working'in sys.argv:
        assert expected==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    result={}
    for arm in 'v74 i q iq is qs iqs s a d g iqsg t'.split():
        source=G['build'](arm)
        raw=source.encode()
        assert len(raw)<900000 and raw==(q/'arms'/(arm+'.py')).read_bytes()
        result[arm]=dict(bytes=len(raw),sha256=G['H'](source),room=899999-len(raw))
    assert result['t']['sha256']=='e4ecf358e4eaa5e694a5e122602ff5bbb29f65395786af097a949600f47e5bd4'
    ref=ast.parse(expected)
    def turns(t):
        cl=next(x for x in t.body if getattr(x,'name','')=='Loom')
        return next(x for x in cl.body if getattr(x,'name','')=='turns')
    trial=ast.parse(G['build']('t'))
    x,y=turns(ref),turns(trial)
    assert len(x.body)==len(y.body)
    delta=[(i,j)for i,j in zip(x.body[-1].body,y.body[-1].body) if ast.dump(i)!=ast.dump(j)]
    assert len(delta)==1
    old,new=delta[0]
    assert isinstance(new,ast.If)and new.lineno==15908
    new.test=old.test
    assert ast.dump(ref)==ast.dump(trial)
    return result
def trials(q):
    panels={
        'pack':'v74 t s a iqs','stress':'v74 t s a i q iq is qs iqs',
        'baskets':'v74 t s i q iq is qs iqs d','expiry':'v74 t s iqs',
        'permission':'v74 t s iqs d','new':'v74 t s iqs','duties':'v74 t s iqs',
        'fresh':'v74 t s iqs','conflict':'v74 t s iqs','meaning':'v74 t s g iqs iqsg',
        'limits':'v74 t s iqsg','late':'v74 t a'}
    rows={}
    report={}
    for name,arms in panels.items():
        stats={}
        rows[name]={}
        for arm in arms.split():
            data=read(q/f'{name}-{arm}.json')
            if name=='pack':data={r['scenario']+'/'+r['stub']:r for r in data}
            if arm=='v74':
                original=data
                if name in prior['paired']:assert digest(data)==prior['paired'][name]['digest']
                assert len(data)==dict(pack=138,stress=74,baskets=76,expiry=42,permission=50,new=24,duties=8,
                    fresh=46,conflict=20,meaning=208,limits=120,late=24)[name]
            assert data.keys()==original.keys()
            diff={k:r for k,r in data.items()if r!=original[k]}
            rows[name][arm]=data if arm=='v74'else diff
            r=stats[arm]=dict(cases=len(data),changed=len(diff),digest=digest(data))
            if name=='expiry':
                assert not diff and sum(v['blocked']for v in data.values())==38
                continue
            if name=='late':
                for mode in ('0','1'):
                    group=[v for k,v in data.items()if k.startswith(mode+'/')]
                    assert len(group)==12 and all(v['messages']<=v['limit']for v in group)
                    r[mode]=dict(correct=sum(v['correct']for v in group),turns=sum(v['turns']for v in group))
                r['lost']=[k for k,v in diff.items()if original[k]['correct']and not v['correct']]
                if arm=='t':
                    skipped={}
                    for key,v in diff.items():
                        old=original[key]
                        assert all(v[k]==old[k]for k in ('limit','messages','paid','correct'))
                        assert v['turns']<=old['turns']
                        first,last=old['calls'],v['calls']
                        if first!=last:
                            assert key.startswith('0/3/')and first[-1]==last[-1]=='end_without_buying'
                            assert first[:len(last)-1]==last[:-1]
                            tail=first[len(last)-1:-1]
                            assert tail in (['None','open_item','open_item'],['open_item']*3)
                            skipped[key]=tail
                    assert len(skipped)==6
                    r['skipped_before_decline']=skipped
                    assert r['1']['correct']==12 and r['0']['correct']==8
                if arm=='a':assert len(r['lost'])==4
                continue
            if name in ('baskets','meaning','limits'):
                r['errors']=dict(Counter(e for v in data.values()for e in v['errors']))
                r['lost']=[k for k,v in diff.items()if not original[k]['errors']and v['errors']]
                r['gained']=[k for k,v in diff.items()if original[k]['errors']and not v['errors']]
                if arm in ('s','t'):assert not diff
                continue
            r.update(passed=sum(v['grade']for v in data.values()),
                wrong=sum(v['final']['decision']=='order'and not v['grade']for v in data.values()),
                attempts=sum(v['model_calls']for v in data.values()),steps=sum(v['steps']for v in data.values()),
                messages=sum(v['messages']for v in data.values()),cost=round(sum(v['cost']for v in data.values()),6),
                blocks=sum(sum(v['holds'].values())for v in data.values())if name=='stress'else None,
                gained=[k for k,v in diff.items()if v['grade']>original[k]['grade']],
                lost=[k for k,v in diff.items()if v['grade']<original[k]['grade']])
            if arm in ('t','s'):
                for k,v in diff.items():
                    a=original[k]
                    assert a.keys()==v.keys()
                    assert {key for key in v if v[key]!=a[key]}<={'cost','clock_s','kinds','holds','model_calls'},(name,k)
                    assert v['cost']<=a['cost'] and v['model_calls']<=a['model_calls']
                    assert v.get('clock_s',0)<=a.get('clock_s',0)
            if arm=='s':assert diff==rows[name]['t']
        report[name]=stats
    assert len(report['meaning']['iqs']['lost'])==32
    assert len(report['limits']['iqsg']['lost'])==16
    assert (report['stress']['t']['blocks'],report['stress']['t']['attempts'])==(83,1191)
    assert (report['pack']['t']['passed'],report['pack']['t']['wrong'])==(20,5)
    branches=read(q/'branch.json')
    assert set(branches)=={'s','a','v74','t'} and all('rejected'in branches[x] for x in ('s','a'))
    assert len(branches['t'])==len(branches['v74'])==14 and not any(branches['v74'].values())
    assert [k for k,v in branches['t'].items()if v]==['eligible']
    report['branch']=branches
    return rows,report
def budgets(q,rows):
    data=read(q/'expanded.json')
    pairs=read(q/'coupled.json')
    assert len(data)==64 and len(pairs)==50
    def metrics(values):
        return dict(n=len(values),passed=sum(v['grade']for v in values),
            wrong=sum(v['final']['decision']=='order'and not v['grade']for v in values),
            messages=sum(v['messages']for v in values),steps=sum(v['steps']for v in values),
            calls=sum(v['model_calls']for v in values))
    results={}
    for case in ('control','entry','both','floor'):
        for steps in (9,12,16,24):
            prefix=case+'/'+str(steps)
            values=[v for k,v in data.items()if k.startswith(prefix+'/')]
            assert len(values)==4 and all(v['steps']<=steps for v in values)
            results[prefix]=metrics(values)
    for arm in ('v74','t'):
        pack=rows['pack']['v74']|rows['pack'][arm]
        variant={r['scenario']+'/'+r['stub']:r for r in pairs[arm+'/pack']}
        assert pack.keys()==variant.keys()
        r=results[arm+'/pack']=metrics(list(variant.values()))
        r.update(gained=[k for k,v in variant.items()if v['grade']>pack[k]['grade']],
            lost=[k for k,v in variant.items()if v['grade']<pack[k]['grade']],
            new_wrong=[k for k,v in variant.items()if not v['grade']and v['final']['decision']=='order'and v['final']!=pack[k]['final']],
            more_contacts=[k for k,v in variant.items()if v['messages']>pack[k]['messages']])
        for on in (0,1):
            for rule in ('direct','other'):
                for steps in (9,12):
                    prefix=f'{arm}/{on}/{steps}/{rule}'
                    values=[v for k,v in pairs.items()if k.startswith(prefix+'/')]
                    assert len(values)==3
                    results[prefix]=metrics(values)
                    assert all(not v['approved'] for v in values)
                    prices=sorted(v['final']['total']for v in values)
                    assert prices==([0]*3 if rule=='direct'else [1290 if on else 990]*3)
                    results[prefix]['totals']=prices
    rows.update(expanded=data,coupled=pairs)
    return results
def controls(q):
    lib=runpy.run_path(str(A/'v74-plan/retain-audit-Codex.py'))
    src=inspect.getsource(lib['check'])
    needle="before=ln-(2 if 'u' in arm else 0)"
    assert src.count(needle)==1
    src=src.replace(needle,'before=ln-(2 if ln>=8718 else 0)')
    # Four independent subprocesses may finish in a different order.
    tag="(k/'history.log').read_text().splitlines()==['Completed '+n for n in ('matrix','preserve','replay','controls')]"
    assert src.count(tag)==1
    src=src.replace(tag,"sorted((k/'history.log').read_text().splitlines())==sorted('Completed '+n for n in ('matrix','preserve','replay','controls'))")
    exec(compile(src,'<checked trace offsets>','exec'),lib)
    result=lib['check'](q/'checked','t')
    assert result['normalized_results']==prior['retained']['normalized_results']
    return result
def main(q):
    assert __debug__
    source=programs(q)
    rows,summary=trials(q)
    extra=budgets(q,rows)
    raw=lzma.compress(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
    (q/'outcomes.json.xz').write_bytes(raw)
    result=dict(source=source,trials=summary,budget=extra,records=sha256(raw).hexdigest(),live_release=False)
    if '--short'not in sys.argv:result['retained']=controls(q)
    return result
if __name__=='__main__':print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,indent=1))
