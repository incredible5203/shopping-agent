"""Verify the frozen baseline, approved bytes and independent physical v17 comparisons."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, PLANNED, SOURCE, plan, v
import physical


def read(name,root=HERE):
    return json.loads((root/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def expected(name):
    return read('out/'+name,v.HERE)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(row,**expected):
    for k,item in expected.items():
        assert row[k]==item,(k,row[k],item)


def identity():
    assert __debug__ and plan.ARM=='BDNQU'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v13.py','agent_v13.json','dist/gate-v13.json','agent_v16.py','agent_v16.json','dist/gate-v16.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v17-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['evidence'].items():
        assert digest(v.HERE/name)==key,name
    check(approved['baseline'],commit=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['retained'][plan.ARM],**v.c.info(v.variant(plan.ARM)))
    assert json.loads(json.dumps(plan.graph(),default=sorted))==expected('anatomy17')
    gate=out('build')
    check(gate,ok=True,artifact_sha256=plan.PIN,source_bytes=866561,artifact_bytes=866561,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=expected('gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate==dict(trial,artifact=gate['artifact'],compared=416)
    static=out('originality-source')
    assert static==out('originality-distribution')
    prior=expected('originality-'+plan.ARM)
    assert static==dict(prior,team=static['team']) and static['static_checks_pass']
    assert all(static['team'][k]==value for k,value in prior['team'].items()
               if k not in ('comparisons','distinct_peer_hashes','peer_table_sha256'))
    check(static['team'],comparisons=106,distinct_peer_hashes=91,unique_unexplained_matches=0)
    assert static['delta']['reach']['candidate']==[1371,1371]
    assert v.c.info(FILES['source'].read_text())==dict(sha256=plan.PIN,bytes=866561,usable=33438)
    return dict(**v.c.info(FILES['source'].read_text()),source_commit=SOURCE,plan_commit=PLANNED,
                control=v.PIN,shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'])


def retained():
    reference=expected(plan.ARM)
    times={}
    for label,path in FILES.items():
        row=out(label)
        limits=row['checks']['limits']
        assert not limits['needs_review'] and limits['median_ms']<=20
        assert median(limits['paired_mean_delta_ms_per_case'])==limits['median_ms']
        assert limits['results']==reference['checks']['limits']['results']
        row['checks']['limits']=reference['checks']['limits']
        assert row==dict(reference,label=label)
        assert out('history-'+label)==expected('history-'+plan.ARM)
        for op in physical.CHECKS:
            record=out(op+'-'+label)
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=plan.PIN,panel=op)
            assert record['selected_lookups']>0
            if op!='timing':
                ref=expected(op)
                assert record['result_sha256']==sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest(),op
        timing=out('timing-'+label)['result']
        check(timing,baseline=v.PIN,sha256=plan.PIN,needs_review=False,cases=21,digests=expected('timing')['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],limits=limits['median_ms'])
    suites=reference['checks']
    check(suites['panels']['totals'],observations=523,graded=511,correct=504,valid_orders=211,
          prohibited_orders=0,requests=2367)
    assert len(suites['panels']['unchanged_suites'])==9
    check(suites['matrix'],variants=37)
    check(suites['interactions'],variants=4)
    check(suites['trace'],cases=27,post_attempt=16,equivalent=True)
    reach=expected('paths17')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    return dict(times_ms=times,history=reach['summary'],totals=suites['panels']['totals'],
                checks=list(physical.CHECKS),traces=suites['trace']['cases'])


def pair(panel):
    arms=out(panel)['arms']
    check(arms['base'],sha256=v.PIN)
    check(arms['source'],sha256=plan.PIN)
    assert arms['source']==arms['distribution']
    before,after=arms['base'],arms['source']
    assert set(before['rows'])==set(after['rows'])
    for arm in (before,after):
        assert len(arm['rows'])==arm['totals']['n']
        tallies=Counter()
        for row in arm['groups'].values():
            tallies.update(row)
        assert tallies==arm['totals']
    return before,after


def dialogue():
    b,a=pair('dialogue')
    check(b['totals'],unsupported=34,supported=20,bad_edit=34,completed=76,requests=564)
    check(a['totals'],n=80,changed=24,unsupported=10,bad_edit=10,supported=20,lost=0,new_order=0,
          new_open=0,text=0,contacts=124,completed=76,notified=4,requests=594,extra=30,saved=0)
    check(a['groups']['no_stock'],n=4,completed=4,notified=4)
    check(a['groups']['notify'],n=4,completed=0,notified=0,changed=0)
    for k in ('positive_after_wait','positive_after_other'):
        check(a['groups'][k],n=6,supported=6,changed=0)
    for k,n in [('unmatched',6),('unknown',2),('conditional',2)]:
        check(a['groups'][k],unsupported=n,changed=0)
    affected={'later','different','leave','asked_to_wait','changed_preference','changed_twice'}
    for k,x in a['rows'].items():
        name,cap,_=k.split('/')
        y=b['rows'][k]
        assert x['questions']==y['questions'] and x['cost']==150*x['requests']
        if name=='notify':
            end=x['end_checks']
            assert end['cancel']==end['called']>0 and end['model_check']==end['stopped_after_cancel']>0
            assert bool(end['room'])==(cap!='9')
        if k not in a['changes']:
            assert x==y,k
            continue
        assert name in affected and not x['allowed'] and y['bought'] and not x['bought'] and not x['edit']
        assert x['actions'][:-1]==y['actions'][:-2] and x['actions'][-1]=='decline'
        assert y['actions'][-2:]==['set_quantity','checkout'] and 0<=x['requests']-y['requests']<=3
    return dict(before=b['totals'],after=a['totals'])


def inventory():
    b,a=pair('inventory')
    check(b['totals'],n=68,prohibited=8,permitted=20,complete=64)
    check(a['totals'],n=68,prohibited=0,permitted=20,complete=56,changed=8,added=0,lost=0,outside=0,
          open_added=8,requests=68)
    assert set(a['changes'])=={f'{name}/{width}/{rev}' for name in ('required','alternate_rule')
                              for width in (3,4) for rev in (0,1)}
    for k,x in a['rows'].items():
        y=b['rows'][k]
        name,width,_=k.split('/')
        for attr in ('steps','groups','requests','discarded','reads'):
            assert x[attr]==y[attr]
        if name=='discard':
            assert x['discarded']==int(width)-1
        if name in ('compare','discard','retry','reject_group','prior_exemption','prior_replay'):
            assert not x['held']
        if name=='compare':
            assert len(set(x['groups'][0]['names']))==2
        if name=='retry':
            assert x['groups'][0]==x['groups'][1]
        if k in a['changes']:
            assert x['actions']==y['actions'][:-1] and y['actions'][-1]['name']=='checkout'
            assert x['held'] and x['blocked'] and not x['order'] and y['order']
        else:
            assert x['actions']==y['actions']
    return dict(before=b['totals'],after=a['totals'])


def endings():
    b,a=pair('endings')
    first=out('initial-endings')
    initial=out('endings')['initial_grade_by_scenario']
    check(initial['source'],lost=1,outside=2)
    for label,arm in out('endings')['arms'].items():
        prior=first[label]
        raw={k:{field:value for field,value in r.items() if field!='delivered'} for k,r in arm['rows'].items()}
        assert sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest()==prior['row_digest']
        check(prior,sha256=arm['sha256'],changes=arm['changes'])
        check(prior['totals'],**initial[label])
        rows=arm['rows']
        assert rows['after/10']==rows['price/10']==rows['mandatory/10']
        check(rows['after/10'],delivered=[],batches=1)
        check(rows['before/10'],delivered=['reservation_before'],bought=True)
        for limit in (14,24):
            check(rows[f'after/{limit}'],delivered=['reservation_after'],batches=2,bought=True)
            check(rows[f'price/{limit}'],delivered=['quote_after'],batches=2)
    check(b['totals'],n=44,complete=44,prohibited=8,supported=14,requests=393)
    check(a['totals'],n=44,complete=44,prohibited=0,supported=14,changed=8,outside=0,added=0,
          new_open=0,lost=0,contacts=0,requests=409,extra=16,saved=0)
    for k,x in a['rows'].items():
        y=b['rows'][k]
        assert x['questions']==y['questions'] and x['delivered']==y['delivered']
        if k in a['changes']:
            assert not x['delivered'] and x['actions'][:-1]==y['actions'][:-1]
            assert y['actions'][-1]=='checkout' and x['actions'][-1]=='decline'
            assert x['requests']==y['requests']+2 and x['actions'].count('checkout')==1
        else:
            assert x['wire']==y['wire'] and x['requests']==y['requests'] and x['finished']==y['finished']
    return dict(before=b['totals'],after=a['totals'],initial=initial)


def verify():
    result=dict(identity=identity(),retained=retained(),dialogue=dialogue(),inventory=inventory(),endings=endings())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
