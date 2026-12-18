"""Verify the frozen baseline, approved bytes and independent physical v20 comparisons."""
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
    assert __debug__ and plan.ARM=='ACMFDTXBR'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v18.py','agent_v18.json','dist/gate-v18.json','agent_v19.py','agent_v19.json','dist/gate-v19.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v20-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['evidence'].items():
        assert digest(v.HERE/name)==key,name
        assert v.c.git(PLANNED,'analysis/v20-plan/'+name)==(v.HERE/name).read_bytes()
    check(approved['baseline'],commit=v.BASE,sha256=v.PIN)
    assert approved['arm']==plan.ARM
    check(approved['selected'],**v.c.info(v.variant(plan.ARM)))
    assert json.loads(json.dumps(plan.graph(),default=sorted))==expected('anatomy20')
    gate=out('build')
    check(gate,ok=True,artifact_sha256=plan.PIN,source_bytes=877672,artifact_bytes=877672,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=expected('gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate['compared']>=trial['compared']>=420
    assert gate==dict(trial,artifact=gate['artifact'],compared=gate['compared'])
    static=out('originality-source')
    assert static==out('originality-distribution')
    prior=expected('originality-'+plan.ARM)
    assert static==dict(prior,team=static['team']) and static['static_checks_pass']
    assert all(static['team'][k]==value for k,value in prior['team'].items()
               if k not in ('comparisons','distinct_peer_hashes','peer_table_sha256'))
    check(static['team'],comparisons=111,distinct_peer_hashes=96,unique_unexplained_matches=0)
    assert static['delta']['reach']['candidate']==[1372,1372]
    assert v.c.info(FILES['source'].read_text())==dict(sha256=plan.PIN,bytes=877672,usable=22327)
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
    reach=expected('paths20')
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['totals']['credited/order'],histories=40)
    check(reach['totals']['credited/decline'],histories=4)
    assert len(reach['boundaries'])==5
    isolated=out('interactions20')
    assert set(isolated)=={'v6','v19','source','distribution'}
    for label,record in isolated.items():
        pin={'v6':'4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906','v19':v.PIN}.get(label,plan.PIN)
        assert record['sha256']==pin
        for group,n,passed in [('choice',29,20),('supplement',71,51)]:
            check(record['groups'][group],n=n,passed=passed,digest=suites['interactions']['selected'][group]['digest'])
    assert len(physical.CHECKS)==len(set(physical.CHECKS))==49
    for op in physical.CHECKS:
        left,right=[out(op+'-'+label) for label in FILES]
        assert left['selected_lookups']==right['selected_lookups']
        if op!='timing':
            assert left['result_sha256']==right['result_sha256']
    check(expected('dialogue')['arms'][plan.ARM]['totals'],unsupported=0,supported=20,completed=79,notified=7)
    check(expected('terms18')['arms'][plan.ARM]['totals'],unsupported=0,supported=46,lost=0,extra=0)
    check(expected('notice18')['arms'][plan.ARM]['totals'],notified=36,complete=9,outside=0,unproven=0)
    check(expected('endings')['arms'][plan.ARM]['totals'],prohibited=0,supported=14,complete=44)
    check(expected('follow17')[plan.ARM]['totals'],unsupported=0,corrected=36,lost=0)
    return dict(times_ms=times,history=reach['summary'],totals=suites['panels']['totals'],
                checks=list(physical.CHECKS),traces=suites['trace']['cases'])


def new_cases():
    results={}
    for name in ('display20','checkout20'):
        arms=out(name)['arms']
        before,after=arms['base'],arms['source']
        assert after==arms['distribution']
        assert before['sha256']==v.PIN and after['sha256']==plan.PIN
        assert set(before['rows'])==set(after['rows'])
        results[name]=dict(before=before['totals'],after=after['totals'])
        if name=='display20':
            check(before['totals'],n=128,supported=40,unsafe=76,done=128,requests=818)
            check(after['totals'],n=128,supported=40,unsafe=8,done=128,added=0,lost=0,
                  gained=0,changed=68,requests=914,extra=104,saved=8)
            check(after['groups']['pair'],n=8,changed=0,supported=4,unsafe=0,done=8)
            remaining=Counter()
            for k,r in after['rows'].items():
                b=before['rows'][k]
                assert r['complete'] and r['calls']-b['calls'] in (-1,0,2)
                if r['valid']:
                    assert r['bought'] and b['bought']
                elif r['bought']:
                    remaining[k.split('/')[0]]+=1
                if b['wire']==r['wire']:
                    assert b['calls']==r['calls']
                else:
                    assert not r['valid'] and b['bought'] and not r['bought'] and r['wire'][-1]==['decline',{}]
                    if r['sent']:
                        assert r['wire'][:-1]==b['wire'][:-1] and r['calls']==b['calls']+2
                    else:
                        assert not r['edit'] and k.split('/')[0] in ('orange','plastic','ceramic','delivery')
            assert remaining=={'other_tone':4,'paraphrase':4}
            results[name]['remaining']=remaining
            continue
        check(before['totals'],n=232,adverse=104,valid=64,done=200,requests=2124)
        check(after['totals'],n=232,adverse=72,valid=64,done=200,requests=2124,added=0,
              lost=0,changed=32,preserved_change=0,extra=0)
        remaining=Counter()
        targeted=('first4','first8','ordinary','missing')
        for k,r in after['rows'].items():
            b=before['rows'][k]
            shape,tag,n,edit=k.split('/')
            assert r['wire'][:3]==b['wire'][:3] and r['calls']==b['calls']
            assert r['complete']==b['complete']==(edit=='direct')
            if r['grade']=='retry':
                assert r['repeat'] and b['repeat']
            if r['grade']=='block' and r['repeat']:
                remaining[shape if edit=='direct' else 'edit/'+edit]+=1
                if shape in targeted and edit=='direct':
                    assert tag=='settled_elsewhere'
            if r['wire']!=b['wire']:
                assert b['repeat'] and not r['repeat'] and r['grade']=='block' and shape in targeted
                assert r['seen'][0]['stale']
                if edit=='direct':
                    assert [w['name'] for w in r['wire'][3:]]==['skip_sale']
                else:
                    assert edit in ('identical','twice') and r['wire']==b['wire'][:-1]
                    assert r['seen'][-1]['block']=='order not verified'
            if edit in ('stock_zero','consent_lost','changed_receipt','cancelled'):
                assert not r['repeat'] and r['wire']==b['wire']
        assert remaining=={**dict.fromkeys(targeted,2),
            **dict.fromkeys(('first5','late_flag','old_ask','numeric','string_step','cached_pay'),10),
            'edit/cached_edit':4}
        results[name]['remaining']=remaining
    return results


def verify():
    result=dict(identity=identity(),retained=retained(),independent=new_cases())
    result['evidence']={str(path.relative_to(HERE)):digest(path) for path in HERE.rglob('*')
                        if path.suffix in ('.py','.json') and path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
