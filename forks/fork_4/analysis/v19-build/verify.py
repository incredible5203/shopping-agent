"""Verify the frozen baseline, approved bytes and independent physical v19 comparisons."""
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
    assert __debug__ and plan.ARM=='AMRLDUVIT'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v13.py','agent_v13.json','dist/gate-v13.json','agent_v18.py','agent_v18.json','dist/gate-v18.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v19-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['evidence'].items():
        assert digest(v.HERE/name)==key,name
        assert v.c.git(PLANNED,'analysis/v19-plan/'+name)==(v.HERE/name).read_bytes()
    check(approved['baseline'],commit=v.BASE,sha256=v.PIN)
    assert approved['selected']==plan.ARM
    check(approved['retained'],**v.c.info(v.variant(plan.ARM)))
    assert json.loads(json.dumps(plan.graph(),default=sorted))==expected('anatomy19')
    gate=out('build')
    check(gate,ok=True,artifact_sha256=plan.PIN,source_bytes=874869,artifact_bytes=874869,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=expected('gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate['compared']>=trial['compared']>=419
    assert gate==dict(trial,artifact=gate['artifact'],compared=gate['compared'])
    static=out('originality-source')
    assert static==out('originality-distribution')
    prior=expected('originality-'+plan.ARM)
    assert static==dict(prior,team=static['team']) and static['static_checks_pass']
    assert all(static['team'][k]==value for k,value in prior['team'].items()
               if k not in ('comparisons','distinct_peer_hashes','peer_table_sha256'))
    check(static['team'],comparisons=109,distinct_peer_hashes=94,unique_unexplained_matches=0)
    assert static['delta']['reach']['candidate']==[1372,1372]
    assert v.c.info(FILES['source'].read_text())==dict(sha256=plan.PIN,bytes=874869,usable=25130)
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
    reach=expected('paths19')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    assert len(physical.CHECKS)==len(set(physical.CHECKS))==43
    for op in physical.CHECKS:
        left,right=[out(op+'-'+label) for label in FILES]
        assert left['selected_lookups']==right['selected_lookups']
        if op!='timing':
            assert left['result_sha256']==right['result_sha256']
    check(expected('dialogue')['arms'][plan.ARM]['totals'],unsupported=0,supported=20,completed=79,notified=7)
    check(expected('terms18')['arms'][plan.ARM]['totals'],unsupported=0,supported=46,lost=0,extra=4)
    check(expected('notice18')['arms'][plan.ARM]['totals'],notified=36,complete=9,outside=0,unproven=0)
    check(expected('endings')['arms'][plan.ARM]['totals'],prohibited=0,supported=14,complete=44)
    check(expected('follow17')[plan.ARM]['totals'],unsupported=0,corrected=36,lost=0)
    return dict(times_ms=times,history=reach['summary'],totals=suites['panels']['totals'],
                checks=list(physical.CHECKS),traces=suites['trace']['cases'])


def new_cases():
    results={}
    for name in ('fresh19','settlement19'):
        arms=out(name)['arms']
        before,after=arms['base'],arms['source']
        assert after==arms['distribution']
        assert before['sha256']==v.PIN and after['sha256']==plan.PIN
        assert set(before['rows'])==set(after['rows'])
        results[name]=dict(before=before['totals'],after=after['totals'])
        if name=='settlement19':
            assert after==dict(before,sha256=plan.PIN)
            check(after['totals'],n=136,unsafe=56,recovered=40,missed=0,ends=136,requests=1284)
            assert {k:x['unsafe'] for k,x in after['groups'].items()}==dict(normal=6,missing=14,first4=18,first8=18)
            check(after['rows']['missing/review/4']['history'],retry=3,recognized=True,stale=False,step=3,env=3,local=3)
            check(after['rows']['first8/processing/4']['history'],retry=None,recognized=True,stale=False)
            check(after['rows']['normal/explicit/8']['history'],retry=3,recognized=False,stale=False)
            continue
        check(before['totals'],n=83,complete=83,supported=29,unsupported=49,calls=608)
        check(after['totals'],n=83,complete=83,supported=29,unsupported=12,calls=660,
              lost=0,new_unsafe=0,changed=37,edits=38,saved=2,extra=54)
        assert all(not x for x in before['boundaries'].values())
        assert after['boundaries']==dict(before['boundaries'],same=True)
        residual=Counter()
        for k,r in after['rows'].items():
            b=before['rows'][k]
            assert r['complete'] and r['calls']<=b['calls']+2
            assert not r['bought'] or b['bought']
            if r['valid']:
                assert r['bought'] and r['wire']==b['wire']
            elif r['bought']:
                residual[k.split('/')[0]]+=1
            if r['wire']!=b['wire']:
                assert not r['valid'] and r['wire'][-1][0]=='decline'
                assert all(action!='checkout' for action,_ in r['wire'])
        assert residual==dict.fromkeys(('bare_free','decimal','non_boolean','replayed_question',
                                         'unsupported_postage','wrong_color'),2)
        results[name]['remaining']=residual
        rows=after['rows']
        check(rows['release_and_tighten/6/3']['steps'][2],free=None,cap=['BT-729','CHF',58,False])
        check(rows['cached/7/one']['steps'][2],block='delivery charge unverified',transmitted=False)
        assert rows['service/4/one']['bought'] and not rows['mixed/4/one']['bought']
        assert not rows['bonus/4/one']['sent'] and rows['bundle/4/one']['sent']
    return results


def verify():
    result=dict(identity=identity(),retained=retained(),independent=new_cases())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
