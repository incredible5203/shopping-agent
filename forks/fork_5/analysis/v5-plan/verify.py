"""Verify every disposable source, paired decision, archived match and optional offline rerun."""
import argparse,csv,io,json,re,sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import follow5 as z
from follow5 import m,o,s,t,d,PRE,FINAL
HERE=o.HERE
PLAN=o.FORK/'update-plan-agent-v5-Codex-2026-12-18.md'

def pairs():
    first=o.read('matrix.json')
    second=o.read('follow.json')
    for section,table,chosen in [('first',first,PRE),('follow',second,FINAL)]:
        old=d.one(table['results'],'v4')
        new=d.one(table['results'],chosen)
        assert old.keys()==new.keys()
        if section=='first':
            assert second['matched']==dict(v4=len(old),**{FINAL:len(old)})
        for k,r in old.items():
            n=new[k]
            assert r['input']==n['input']
            for row in (r,n):
                assert row['requests']==len(row['models']) and row['steps']==len(row['actions'])==len(row['observations'])
                assert row['paid']+row['unknown']<=48855
                assert row['end']==(row['outcome']!='open')
                assert len(row['contacts'])<=1
                assert row['terminal']==[a['name'] for a in row['actions'] if a['name'] in ('pay','leave')]
                assert len(row['terminal'])<=2
                for action in row['actions']:
                    if action['name']=='put':
                        assert action['args']=={'sku':'M-207','units':2 if k in ('budget/pair','budget/pair-valid','budget/pair-equal','budget/pair-strict','budget/unit') else 1}
            yield section,k,r,n

def diff(r,n):
    if r['models']==n['models']:return ''
    return next((i for i,(l,h) in enumerate(zip(r['models'],n['models']),1) if l!=h),min(len(r['models']),len(n['models']))+1)

def csv_text():
    target=io.StringIO()
    out=csv.writer(target,lineterminator='\n')
    fields=['outcome','end','terminal','actions','steps','contacts','requests','paid','unknown']
    out.writerow(['cohort','task','input_hash','first_changed_request','record_changed']+[ver+'_'+k for ver in ('v4','selected') for k in fields])
    for group,k,r,n in pairs():
        out.writerow([group,k,r['input'],diff(r,n),r!=n]+[json.dumps(v[f],sort_keys=True,ensure_ascii=False,separators=(',',':')) if isinstance(v[f],list) else v[f] for v in (r,n) for f in fields])
    return target.getvalue()

def stats(rows):
    return dict(cases=len(rows),outcomes=dict(Counter(r['outcome'] for r in rows)),
                repeat=sum(len(r['terminal'])>1 for r in rows),contacts=sum(len(r['contacts']) for r in rows),
                steps=sum(r['steps'] for r in rows),calls=sum(r['requests'] for r in rows),
                paid=sum(r['paid'] for r in rows),uncertain=sum(r['unknown'] for r in rows),
                peak=max(r['paid']+r['unknown'] for r in rows))

def summary():
    sections={}
    for cohort,k,r,n in pairs():
        for label in ('all',cohort,k.split('/')[0]):
            sections.setdefault(label,{})[k]=(r,n)
    out={}
    for label,rows in sections.items():
        out[label]=dict(v4=stats([r for r,n in rows.values()]),selected=stats([n for r,n in rows.values()]),
                        changed=sum(r!=n for r,n in rows.values()),new_requests=sum(bool(diff(r,n)) for r,n in rows.values()),
                        changes={k:[r['outcome'],n['outcome']] for k,(r,n) in rows.items() if r['outcome']!=n['outcome']})
    return out

def validate():
    pin=o.pin()
    assert not (o.FORK/'agent_v5.py').exists() and not (o.FORK/'agent_v5.json').exists()
    assert o.dependencies()==o.read('dependencies.json')
    a,b=o.read('matrix.json'),o.read('follow.json')
    for table in (a,b):
        assert table['control']==pin
        for name,record in table['sources'].items():
            code=t.trial('' if name=='v4' else name).encode()
            assert record==dict(bytes=len(code),sha256=o.sha(code)) and len(code)<900000
    assert a['sources']['v4']['sha256']==pin['sha256']
    for flags,scope in m.CHOICES.items():
        name=flags or 'v4'
        expected={k for k in s.CASES if not scope or k.split('/')[0] in scope.split()}
        subset=d.one(a['results'],name)
        assert set(subset)==expected
        assert all(r['input']==d.one(a['results'],'v4')[k]['input'] for k,r in subset.items())
    for name in b['sources']:
        assert set(d.one(b['results'],name))==set(z.CASES)
    rows={k:n for g,k,r,n in pairs()}
    assert len(rows)==184
    assert {k for k,r in rows.items() if len(r['terminal'])>1}=={'reply/'+k for k in ('decline','denied','envelope','fee','genuine','legacy','no-stock','note','split')}
    for k in 'ask/silent ask/questions ask/pre-ban ask/restricted mixed/live-silent mixed/over-no cap/before-over cap/join-over'.split():
        assert not rows[k]['contacts'] and rows[k]['terminal']==['leave'],k
    for k in 'stock/physical ask/object-yes ask/yes cap/consult-ok budget/unit budget/pair-equal budget/revised budget/equal'.split():
        assert rows[k]['terminal']==['pay'],k
    for key in ('expired','invalid','cancelled','released','old'):
        for status,end in [('ok','pay'),('sold','leave')]:
            assert [v['name'] for v in rows['hold/'+key+'-'+status]['actions']]==['put','contact','offer',end]
    assert [k for k,r in d.one(b['revisions'],FINAL).items() if r['finished']]==['true']
    assert {k for k,r in d.one(b['rewind'],FINAL).items() if r['finished']}=={'no-change','renewed'}
    assert d.one(b['rewind'],PRE)['out-and-back']['finished']
    assert d.one(a['results'],'G')['budget/tighter']['terminal']==['pay']
    assert d.one(a['results'],'K')['ask/never']['contacts']
    assert d.one(a['results'],'F')['stock/shipping']['terminal']==['leave']
    assert d.one(b['results'],'X')['hold/expired-ok']['terminal']==['leave']
    assert d.one(a['pressure'],'H')['stock/one-less']['outcome']=='leave'
    assert rows['stock/tied']['actions']==rows['stock/tied-live']['actions']
    assert rows['stock/hidden']['observations']==rows['stock/hidden-live']['observations']
    historical=o.read('preserve.json')
    assert historical['control']==pin and historical['workers'][FINAL]==historical['workers']['v4']
    for group,r in historical['workers'][FINAL].items():
        assert not r.get('differs')
    archive=o.read('public.json')
    assert archive['control']==pin and archive['proxy_and_archive']['client']['candidate']==b['sources'][FINAL]['sha256']
    repeat=archive['repeated']['repeat']
    assert len(repeat)==78 and sum(r['recoverable'][FINAL] for r in repeat.values())==77
    assert all(r['recoverable']['v4']==r['recoverable'][FINAL] for r in repeat.values())
    static=o.read('comparison.json')
    assert static['control']==pin and static['sha256']==b['sources'][FINAL]['sha256']
    assert static['peers']==450 and static['reachable']==1110 and not static['new_matches']
    assert (HERE/'paired.csv').read_text()==csv_text() and summary()==o.read('summary.json')
    for md in (o.FORK/'README.md',HERE/'README.md',PLAN):
        for link in re.findall(r'\]\(([^)#]+)',md.read_text()):
            if not link.startswith('https://'):assert (md.parent/link).is_file(),link

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    for name in ('full','raw','comparison','tables'):
        parser.add_argument('--'+name,action='store_true')
    args=parser.parse_args()
    if args.tables:
        (HERE/'paired.csv').write_text(csv_text())
        (HERE/'summary.json').write_text(o.encode(summary()))
        sys.exit()
    validate()
    if args.full or args.raw:
        import preserve5
        if args.full:
            for name,run in [('matrix',m.study),('follow',z.study),('preserve',preserve5.study)]:
                assert o.encode(run())==(HERE/(name+'.json')).read_text(),name
        if args.raw:
            assert o.encode(preserve5.raw())==(HERE/'public.json').read_text()
    if args.comparison:
        import compare5
        assert compare5.compare()==o.read('comparison.json')
    print('Verified frozen v4, paired trials, counterexamples and scope',o.SHA)
