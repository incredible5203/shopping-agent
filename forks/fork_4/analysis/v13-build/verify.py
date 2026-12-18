"""Validate the v13 evidence against the exact selected trial and both committed input pins."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, PLANNED, SOURCE, plan, v


def read(name,root=HERE):
    return json.loads((root/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def expected(name):
    return read('out/'+name,v.HERE)


def check(row, **values):
    for k,item in values.items():
        assert row[k]==item,(k,row[k],item)


def identity():
    assert __debug__
    for path in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,path)==CONTROL.read_bytes()==v.base().encode()
    for path in FILES.values():
        builder.actual(path)
    gate=out('build')
    check(gate, ok=True, compared=408, artifact_sha256=plan.PIN, source_bytes=849080,
          artifact_bytes=849080, artifact=str(FILES['distribution'].relative_to(v.c.ROOT)))
    trial=expected('gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate==dict(trial,artifact=gate['artifact'])
    static=out('originality-source')
    assert static==out('originality-distribution')
    prior=expected('originality-'+plan.ARM)
    peers=out('peers')
    check(peers['plan'],team=prior['team'],substituted=2)
    check(peers['build'],team=static['team'],substituted=0)
    assert static==dict(prior,team=static['team'])
    check(static['team'],comparisons=98,distinct_peer_hashes=85,unique_unexplained_matches=0)
    assert static['delta']['reach']['candidate']==[1362,1362]
    return dict(**v.c.info(FILES['source'].read_text()), source_commit=SOURCE, plan_commit=PLANNED,
                control=v.PIN, shared_comparisons=gate['compared'], peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'])


def retained():
    reference=expected(plan.ARM)
    legacy=out('legacy-source')
    assert legacy['base']==read('../v12-build/out/legacy')['source']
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
        for op in ('replay','prior','interface','cases','intersections','supply','reversal','timing'):
            record=out(op+'-'+label)
            check(record,file=str(path.relative_to(v.c.ROOT)),control=v.PIN,sha256=plan.PIN,panel=op)
            assert record['selected_lookups']>=2
            if op=='timing':
                continue
            if op in ('supply','reversal'):
                ref=expected(op)
                ref[plan.ARM]=dict(ref.pop('CNQELVM'),**v.c.info(path.read_text()))
            else:
                ref=expected('final-'+op)
            assert record['result_sha256']==sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest()
        timing=out('timing-'+label)['result']
        check(timing,baseline=v.PIN,sha256=plan.PIN,needs_review=False,
              cases=21,digests=expected('final-timing')['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],limits=limits['median_ms'])
    c=out('coverage')
    assert c['summary']==expected('history-'+plan.ARM)['summary']
    check(c['totals']['all'],histories=74,payments=82,unfinished_payments=26,
          replayed_false=82,four_tools=0,choose_gate_spent=14)
    check(c['affected']['all'],choose_gate_spent=5)
    assert all(not c['totals']['all'].get('observed_'+name) for name in
               ('receipt_at','delivered_order','order_budget_spent','reversal_at','decline_at','hold_exit'))
    return dict(times_ms=times,history=c['summary'],totals=reference['checks']['panels']['totals'],
                approval_controls=legacy['source']['episodes'],previous_payments=82)


def flow():
    rows=out('flow')
    assert rows['source']==rows['distribution'] and set(rows['source'])==set(plan.ARM)
    for k,r in rows['source'].items():
        old=rows['base'][k]
        assert old['initial']==r['initial'] and r['calls']==old['calls']
        assert not r['attempted_beyond_limit']
        state=r['states'][-1]
        if k=='L':
            assert old['attempted_beyond_limit']==['skip_sale'] and state['spent'] and state['left']==0
            continue
        assert r['actions']==old['actions'][:-1]
        assert old['actions'][-1]==('skip_sale' if k in 'VM' else 'pay_now')
        if k in 'VM':
            assert state['position']==state['decline']==(4 if k=='V' else 5)
        else:
            assert state['stale']
            if k in 'CNQ':
                assert state['receipt']==3
            if k=='U':
                assert state['delivered']==3
            if k=='E':
                assert state['terminal']==4 and r['ordinals']==[1,2,3,3]
    return dict(guards=sorted(rows['source']), unchanged_first_payment=True)


def approval():
    a=read('independent/approval/approval')
    b=read('independent/approval/retained')
    history=read('independent/approval/replay')
    assert history['results']['source']==history['results']['distribution']
    assert history['results']['source']['reports']==len(history['results']['source']['digests'])==29
    assert sum(history['missed_vs_v0'].values())==7
    for late in history['late'].values():
        check(late,records=48,lost_guards=0,stopped=0)
    for report in (a,b,history):
        check(report, base_commit=v.BASE,plan_commit=PLANNED,source_commit=SOURCE)
        for label in FILES:
            check(report['files'][label],sha256=plan.PIN,bytes=849080)
    r=a['fresh']
    assert r['source']==r['distribution']
    check(r['v12'],records=480,prohibited_repeats=64,repeated_on_restricted_duties=88)
    check(r['source'],records=480,prohibited_repeats=16,repeated_on_restricted_duties=40,
          initial_changes=0,missed_ack=8,blanket_violation=16,missed_polls=0,polls=64,ack=8,
          sales=24,paid=360,requests=3896,open=112,lost=0,new_orders=0,newly_open=0,
          preservation_deltas=0,errors=0)
    assert len(b['panels'])==11
    for panel in b['panels'].values():
        assert panel['source']==panel['distribution']
    check(b['panels']['wire']['source'],records=276,prohibited_repeats=8,polls=40,initial_changes=0)
    check(b['panels']['new']['source'],records=468,prohibited_repeats=0,complete=102)
    check(b['panels']['first']['source'],unapproved=6)
    check(b['panels']['explicit']['source'],unapproved=24)
    return dict(records=480,restricted_repeats=[88,40],no_repeat_grade=[64,16],valid_polls=64)


def transfer():
    t=read('independent/transfer/aggregate')
    check(t,frozen_v12_commit=v.BASE,planning_commit=PLANNED,source_commit=SOURCE)
    for k in ('fresh','prior'):
        assert t[k]['source']==t[k]['distribution']
    check(t['fresh']['control'],prohibited_repeats=104,prohibited_exits=6,beyond_limit_proposals=32)
    check(t['fresh']['source'],observations=516,prohibited_repeats=48,prohibited_exits=0,beyond_limit_proposals=0,
          autonomous_completed=268,changed_first_payments=0,lost_recoveries=0,recoveries=176,preserved_controls=166,
          cost_increases=0,customer_changes=0,faults=0,lost_completions=0,scripted_requests=4400)
    prior=t['prior']['source']
    h=prior['historical']
    check(h,observations=6831,panels=22,scripted_requests=54306,raw_manifest_sha256=h['plan_and_control_manifest_sha256'])
    assert not prior['scheduling'] and len(prior['transfer'])==10
    for result in prior['transfer'].values():
        assert result['expected_sha256']==result['trace_sha256']
    assert sum(x['observations'] for x in prior['transfer'].values())==3786
    return dict(historical=h['observations'],focused=3786,fresh=516,prohibited_repeats=[104,48],
                lost_recoveries=0,attempted_beyond_limit=[32,0])


def receipt():
    report=read('independent/receipt/comparison')
    check(report,frozen_commit=v.BASE,source_commit=SOURCE)
    assert all(report['checks'].values())
    x=report['artifacts']['source']
    assert x==report['artifacts']['distribution']
    check(x,protected_files=35,bytes=849080,sha256=plan.PIN,unchanged_previously_open=97)
    check(x['panels']['prior'],n=3735,supported_results=1213,relevant_exits=340,harmful_exits=49,
          open=1013,newly_open=12)
    check(x['envelope']['groups']['normal_fresh'],n=126,harmful_exits=27,paid=38,relevant_exits=10)
    check(x['beyond_limit_diagnostic'],n=2,invalid_reported_budget=2,actual_action_overruns=0,changed=0)
    for name,n,results,exits,avoided,suppressed,residual in (
            ('fresh',328,72,36,8,8,16),('reserve',84,24,12,7,4,3)):
        check(x[name]['groups']['all'],n=n,supported_results=results,relevant_exits=exits,
              avoided_harmful_exits=avoided,harmful_exits=residual,only_repeat_removed=suppressed,
              lost_relevant_exits=0,lost_supported_results=0,new_harmful_exits=0,additional_calls=0,
              changed_before_first_payment=0,changed_contacts=0,changed_cost=0,unauthorized_attempts=0,
              protected_changes=0,faults=0)
    return dict(historical=3735,harmful_exits=[61,49],newly_open=12,
                fresh_harmful_exits=[24,16],reserve_harmful_exits=[10,3])


def run():
    assert __debug__
    identity_check=identity()
    assert subprocess.check_output([sys.executable,'-IB',str(v.HERE/'verify.py')])==(v.HERE/'out/verified.json').read_bytes()
    result=dict(identity=identity_check,retained=retained(),flow=flow(),
                approval=approval(),transfer=transfer(),receipt=receipt())
    result['evidence']={str(path.relative_to(HERE)):sha256(path.read_bytes()).hexdigest()
                        for pattern in ('*.json','*.py') for path in HERE.rglob(pattern)
                        if path!=HERE/'out/verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
