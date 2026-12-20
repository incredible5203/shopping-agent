"""Verify the committed plan, both physical stores, additional detail reads and immutable bytes."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
H=Path(__file__).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,git,read=map(G.get,('F','P','git','read'))
V=runpy.run_path(str(P/'verify-Codex.py'))
M=V['P']
plan=read(P/'audit-Codex.json')
base,chosen='v80','bsqwch'
def pinned(r):
    assert r['ok'] and r['source_bytes']==r['artifact_bytes']==899316
    assert r['compared']>=130 and r['artifact_sha256']==G['PIN']
    assert r['similarity_ok']and not any(r[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def stripped(row):
    x=row['public']
    calls=[c for c in x['calls']if c!='open_item']
    n=x['calls'].count('open_item')
    assert n in (0,2)and x['steps']==len(x['calls'])
    if n:assert x['calls'][-3:-1]==['open_item']*2
    return dict(row,public=dict(x,steps=x['steps']-n,calls=calls))
def compare_detail(name,sparse,rich):
    # This is a second, fully observed experiment. Retain all original costs and calls.
    assert sparse.keys()==rich.keys()
    for key,r in sparse.items():
        s=rich[key]
        if name=='repairs'and key.startswith('partial/'):
            x,y=r['public'],s['public']
            assert not r['errors']and s['errors']==['repeated rejected write']
            rejected=[c for c in x['calls']if c.endswith(' refused')]
            assert len(rejected)==1 and not x['attempts']and not x['writes']and not x['paid']
            added=['p-213af2=2']if key.endswith('/1')else []
            writes=added+rejected*2
            assert x['cart']==({}if added else {'p-213af2':2})
            assert y==dict(x,calls=x['calls'][:-1]+writes+x['calls'][-1:],writes=writes,steps=x['steps']+len(writes),cart={'p-213af2':2})
            assert s==dict(r,errors=s['errors'],public=y)
        else:
            assert stripped(r)==s,(key,name)
def evaluate(data):
    result={}
    for name,count,correct,valid,extra in [('frames',416,344,144,36),('repairs',128,112,32,28)]:
        rows,rich=data[name],data[name+'2']
        ref,trial=rows[base],rows[chosen]
        assert set(rows)=={base,chosen,'loose','block'} and set(rich)=={base,chosen}
        assert all(len(r)==count for r in list(rows.values())+list(rich.values()))
        summary=result[name]={arm:M['measure'](ref,r)for arm,r in rows.items()}
        a,b=summary[base],summary[chosen]
        assert (b['totals']['correct'],b['totals']['valid'])==(correct,valid)
        assert not b['losses']and not b['new']and not b['unchanged_failures_with_action_changes']
        assert sum(b['gains'].values())==b['public']==correct-a['totals']['correct']
        assert sum(b['more'].values())==extra
        assert all(not r['totals']['calls']and not r['totals']['cost']for r in summary.values())
        assert sum(summary['block']['losses'].values())==(80 if name=='frames'else 32)
        assert b['errors']==({'unauthorized payment':64,'unauthorized edit':8,'cart':8}if name=='frames'else{'unauthorized payment':16})
        result[name+'2']={base:M['measure'](rich[base],rich[base]),chosen:M['protect'](rich[base],rich[chosen])}
        for arm in rich:compare_detail(name,rows[arm],rich[arm])
        for k,r in trial.items():
            x,y=ref[k]['public'],r['public']
            assert y['messages']==x['messages']and len(y['writes'])<=len(x['writes'])
            assert y['attempts']<=1 and y['attempts']==int(bool(y['paid']))
            if y['paid']:assert y['cart']==y['receipt']==r['expected']and y['paid']==r['actual']
            if y['steps']<=x['steps']:continue
            assert 'direct'in k and ref[k]['errors']==['unauthorized payment']and not r['errors']
            assert y['calls']==x['calls'][:-1]+['open_item','open_item','end_without_buying']
            assert y==dict(x,steps=x['steps']+2,calls=y['calls'],paid=0,receipt={},status='declined',attempts=0)
            end=k.replace('direct','finish')
            assert y==trial[end]['public']and ref[end]['public']==dict(x,steps=x['steps']+2,calls=y['calls'][:-1]+x['calls'][-1:])
    language=data['syntax']
    result['syntax']={a:sum(t==m==p for t,m,p in v.values())for a,v in language.items()}
    assert len(language[chosen])==60 and result['syntax']=={base:55,chosen:60,'loose':35,'block':60}
    return result
def fresh(q):
    data={name:{arm:read(q/f'{name}-{arm}.json')for arm in ([base,chosen]if name.endswith('2')else [base,chosen,'loose','block'])}
          for name in ('frames','repairs','syntax','frames2','repairs2')}
    scores=evaluate(data)
    compressed=V['pack'](data)
    (q/'holdouts-Codex.json.xz').write_bytes(compressed)
    return dict(sha256=sha256(compressed).hexdigest(),panels=scores,extra_read_visits=64,no_extra_steps=False)
def panels(q):
    audit=V['audit'](q)
    assert audit=={k:v for k,v in plan.items()if k!='retained'}
    for name in ('products','outcomes'):
        file=name+'-Codex.json.xz'
        assert (q/file).read_bytes()==(P/file).read_bytes()
    assert (q/'links.json').read_bytes()==(P/'links-Codex.json').read_bytes()
    tests=(q/'store.log').read_text()
    assert 'Ran 19 tests'in tests and '\nOK\n'in tests and 'solved 23 of 23 scenarios'in tests
    return dict(plan=G['PLAN'],control=G['T']['pin'],proposal=plan['sources'][chosen],reproduced=plan['records'],
          **{k:audit[k]for k in ('inherited','extra','alternating','questions','links')},simulator=[19,23],release=False,holdouts=fresh(q))
def check(root):
    q=root/'work'
    raw=G['validate'](root)
    if '--installed'in sys.argv:assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    report=panels(q)
    if '--panels'in sys.argv:return report
    assert (q/'cardigans.json').read_bytes()==(P/'cardigans-Codex.json').read_bytes()
    r=V['R']['check'](q,'bsqwch')
    previous=plan['retained']
    assert all(r[k]==previous[k]for k in ('normalized_results','trace_offsets','current','historical','worst','team','source'))
    assert r['compared']>=previous['compared']
    installed=read(root/'development.json')
    pinned(installed)
    assert installed==dict(read(q/'retained-bsqwch/build.json'),artifact=str(F/'dist/agent.py'))
    assert (q/'retained-bsqwch/team.txt').read_bytes()==(root/'team.txt').read_bytes()
    report.update(retained=r,source=r['source'])
    return report
def frozen():
    r=read(F/'agent_v81.json')
    raw=(F/'agent_v81.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=G['PIN'])
    assert r['version']==81 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v81.json')
    pinned(gate)
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    report=read(H/'validation-Codex.json')
    assert report['source']==plan['sources']['bsqwch']and report['inherited']==plan['inherited']
    assert report['reproduced']==plan['records'] and report['release']is False
    assert all(report[k]==plan[k]for k in ('extra','alternating','questions','links'))
    assert report['retained']['normalized_results']==plan['retained']['normalized_results']
    assert read(H/'gates-Codex.json')['sha256']==G['PIN']
    assert (H/'team-Codex.txt').read_text().splitlines()[0]==report['retained']['team']
    file=H/'holdouts-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==report['holdouts']['sha256']
    assert evaluate(V['unpack'](file))==report['holdouts']['panels']
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    elif '--fresh'in sys.argv:print(json.dumps(fresh(Path(next(x for x in sys.argv[1:]if x!='--fresh'))/'work'),sort_keys=True,indent=1))
    else:print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
