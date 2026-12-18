"""Verify the frozen baseline, approved bytes and independent physical v15 comparisons."""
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
    assert __debug__ and plan.ARM=='KOTUCL'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v15-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['evidence'].items():
        assert digest(v.HERE/name)==key,name
    check(approved['baseline'],commit=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['retained'][plan.ARM],**v.c.info(v.variant(plan.ARM)))
    assert json.loads(json.dumps(plan.graph(),default=sorted))==expected('anatomy15')
    gate=out('build')
    check(gate,ok=True,compared=412,artifact_sha256=plan.PIN,source_bytes=857674,artifact_bytes=857674,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=expected('gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate==dict(trial,artifact=gate['artifact'])
    static=out('originality-source')
    assert static==out('originality-distribution')
    prior=expected('originality-'+plan.ARM)
    assert static==prior and static['static_checks_pass']
    check(static['team'],comparisons=102,distinct_peer_hashes=87,unique_unexplained_matches=0)
    assert static['delta']['reach']['candidate']==[1365,1365]
    return dict(**v.c.info(FILES['source'].read_text()),source_commit=SOURCE,plan_commit=PLANNED,
                control=v.PIN,shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'])


def retained():
    reference=expected(plan.ARM)
    legacy=out('legacy-source')
    assert legacy['base']==read('../v14-build/out/legacy-source')['source']
    times={}
    for label,path in FILES.items():
        row=out(label)
        limits=row['checks']['limits']
        assert not limits['needs_review'] and limits['median_ms']<=20
        assert median(limits['paired_mean_delta_ms_per_case'])==limits['median_ms']
        assert limits['results']==reference['checks']['limits']['results']
        row['checks']['limits']=reference['checks']['limits']
        assert row==dict(reference,label=label)
        assert legacy[label]==dict(legacy['base'],sha256=plan.PIN)
        assert out('history-'+label)==expected('history-'+plan.ARM)
        check(out('receipts-source')[label],counts=dict(accepted=9,excluded=73),sha256=plan.PIN)
        for op in physical.CHECKS:
            record=out(op+'-'+label)
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=plan.PIN,panel=op)
            assert record['selected_lookups']=={'replay':5,'scope15':2}.get(op,1)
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
    reach=expected('paths15')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    verified=expected('verified')['safeguards']
    primary=verified['closure'][plan.ARM]
    second=verified['reserve'][plan.ARM]
    check(primary,n=578,forbidden_after_stop=0,protected=470,protected_changed=0,correct_close=18,newly_open=30)
    check(second,n=226,protected=184,protected_changed=0,forbidden_terminal=0,correct_close=12,newly_open=8)
    return dict(times_ms=times,history=reach['summary'],totals=suites['panels']['totals'],
                approval_controls=legacy['source']['episodes'],physical_panels=list(physical.CHECKS),
                closure=primary,reserve=second)


def fresh():
    totals={}
    for test in ('challenge','choices','shortages'):
        record=out(test)
        arms=record['arms']
        assert arms['source']==arms['distribution']
        assert arms['base']['sha256']==v.PIN and arms['source']['sha256']==plan.PIN
        if test!='challenge':
            assert arms['source']==dict(arms['base'],sha256=plan.PIN)
        totals[test]={}
        for label in ('base','source'):
            combined=Counter()
            for group in arms[label]['groups'].values():
                combined.update(group)
            totals[test][label]=dict(combined)
    for label,old in [('base',True),('source',False)]:
        check(totals['challenge'][label],n=153,protected=117,protected_changes=0,first_payment=144,
              prohibited_terminal=14 if old else 0,negative_remaining=4 if old else 0,
              correct_exit=4 if old else 12,required_exit=12,status_or_retry=30,withdrawn=9,
              finished=85 if old else 77,newly_open=0 if old else 8,cart_edits=177,
              currency_changed=4,calls=1254,microdollars=213180,changed=0 if old else 22)
        check(totals['choices'][label],n=42,valid_orders=9,unsupported_orders=12,missed=9,requests=357)
        check(totals['shortages'][label],n=16,supported_recovery=8,unsupported_repeat=8,detail_calls=48)
    return totals


def ordering():
    first=out('first-interactions')
    check(first,sha256=plan.PIN,file='source',error='AssertionError',row_details_available=False,
          scores=['v6 20 51','TQ 22 51','TAKLBNR 20 51','TAKLBNRQ 22 51'])
    observed=out('ordering')
    assert set(observed)=={'v6','v14',*FILES}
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
