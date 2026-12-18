"""Verify the frozen baseline, approved bytes and independent physical v16 comparisons."""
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
    assert __debug__ and plan.ARM=='PAVE'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v16-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['evidence'].items():
        assert digest(v.HERE/name)==key,name
    check(approved['baseline'],commit=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['retained'][plan.ARM],**v.c.info(v.variant(plan.ARM)))
    assert json.loads(json.dumps(plan.graph(),default=sorted))==expected('anatomy16')
    gate=out('build')
    check(gate,ok=True,artifact_sha256=plan.PIN,source_bytes=863741,artifact_bytes=863741,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=expected('gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate==dict(trial,artifact=gate['artifact'],compared=415)
    static=out('originality-source')
    assert static==out('originality-distribution')
    prior=expected('originality-'+plan.ARM)
    assert static==dict(prior,team=static['team']) and static['static_checks_pass']
    assert all(static['team'][k]==value for k,value in prior['team'].items()
               if k not in ('comparisons','distinct_peer_hashes','peer_table_sha256'))
    check(static['team'],comparisons=105,distinct_peer_hashes=89,unique_unexplained_matches=0)
    assert static['delta']['reach']['candidate']==[1370,1370]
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
                ref=physical.project(op,expected(op))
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
    reach=expected('paths16')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    return dict(times_ms=times,history=reach['summary'],totals=suites['panels']['totals'],
                checks=list(physical.CHECKS),traces=suites['trace']['cases'])


def fresh():
    market=out('fresh')['arms']
    transport=out('transport')
    assert market['source']==market['distribution']
    assert transport['source']==transport['distribution']
    for label in ('base',*FILES):
        previous=label=='base'
        x=market[label]
        t=transport[label]
        assert x['sha256']==t['sha256']==(v.PIN if previous else plan.PIN)
        check(x['groups']['show'],n=52,supported=12,unsupported=9 if previous else 0,
              completed=52,changed=0 if previous else 9,saved=0 if previous else 3)
        check(x['groups']['stock'],n=30,completed=30,changed=0,unsupported=3,supported=5)
        for g in x['groups'].values():
            check(g,protected_changes=0,lost=0,new_open=0,unauthorized_new=0,withdrawn_paid=0,extra=0)
        if not previous:
            ran=Counter(x['trace'])+Counter(t['single']['trace'])
            for method in expected('anatomy16')['changed']+expected('anatomy16')['added']:
                assert ran[method.split('.')[-1]]>0,method
        for mode,data in (('grouped',t['grouped']),('single',t['single'])):
            blocked=mode=='single' and not previous
            check(data['totals'],n=10,completed=10,repeats=7 if blocked else 10,
                  unsupported=0 if blocked else 3,requests=106 if blocked else 100)
            for k,entry in data['rows'].items():
                row=entry['decisions']
                before=transport['base'][mode]['rows'][k]['decisions']
                expected_change=blocked and k in ('stale','twice','alternate')
                assert (row['wire']!=before['wire'])==expected_change
                assert row['requests']==before['requests']+2*expected_change
        charge=t['grouped']['rows']['stale']['steps'][2]
        check(charge,tool='checkout',ordinal=6,calls=5,rows=6,groups=1,held=False)
    return dict(groups=market['source']['groups'],trace=ran,
                transport={k:transport['source'][k]['totals'] for k in ('single','grouped')})


def ordering():
    first=out('first-interactions')
    check(first,sha256=plan.PIN,file='source',error='AssertionError',row_details_available=False,
          scores=['v6 20 51','TQ 22 51','TAKLBNR 20 51','TAKLBNRQ 22 51'])
    observed=out('ordering')
    assert set(observed)=={'v6','v15',*FILES}
    reference=read('../v7-plan/interactions')['v6']
    for label,data in observed.items():
        assert data==observed['v6']
        for k,r in data.items():
            check(r,standard=reference[k]['digest'],n=reference[k]['n'],passed=reference[k]['passed'],
                  sent_changes=0,cost_changes=0,outcome_changes=0)
            assert r['standard']!=r['reverse']
    return observed['source']


def verify():
    result=dict(identity=identity(),retained=retained(),fresh=fresh(),ordering=ordering())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
