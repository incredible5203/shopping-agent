"""Verify the frozen baseline, approved bytes and independent physical v14 comparisons."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, PLANNED, SOURCE, plan, v
import flow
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
    assert __debug__ and plan.ARM=='DKATVRHL'
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git(PLANNED,name)==CONTROL.read_bytes()==v.base().encode()
    for name in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    for path in FILES.values():
        builder.actual(path)
    approved=expected('verified')
    assert v.c.git(PLANNED,'analysis/v14-plan/out/verified.json')==(v.HERE/'out/verified.json').read_bytes()
    for name,key in approved['evidence'].items():
        assert digest(v.HERE/name)==key,name
    check(approved['baseline'],commit=v.BASE,sha256=v.PIN)
    check(approved['selected'],**v.c.info(v.variant(plan.ARM)))
    assert json.loads(json.dumps(plan.graph(),default=sorted))==expected('anatomy14')
    gate=out('build')
    check(gate,ok=True,compared=409,artifact_sha256=plan.PIN,source_bytes=857045,artifact_bytes=857045,
          artifact=str(FILES['distribution'].relative_to(v.c.ROOT)),size_ok=True,similarity_ok=True,
          agent_main=True,identity_findings=[],security_faults=[],team_identity=[],explanatory_text=[])
    trial=expected('gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate==dict(trial,artifact=gate['artifact'])
    static=out('originality-source')
    assert static==out('originality-distribution')
    prior=expected('originality-'+plan.ARM)
    peers=out('peers')
    check(peers['plan'],team=prior['team'],substituted=2)
    check(peers['build'],team=static['team'],substituted=0)
    for mode in ('plan','build'):
        assert len(set(peers[mode]['peer_inputs'].values()))==1
    assert peers['plan']['peer_inputs']!=peers['build']['peer_inputs']
    assert static==dict(prior,team=static['team'])
    check(static['team'],comparisons=99,distinct_peer_hashes=86,unique_unexplained_matches=0)
    assert static['delta']['reach']['candidate']==[1365,1365]
    return dict(**v.c.info(FILES['source'].read_text()),source_commit=SOURCE,plan_commit=PLANNED,
                control=v.PIN,shared_comparisons=gate['compared'],peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'])


def retained():
    reference=expected(plan.ARM)
    legacy=out('legacy-source')
    assert legacy['base']==read('../v13-build/out/legacy-source')['source']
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
            assert record['selected_lookups']>=1
            if op!='timing':
                ref=physical.expected(op)
                assert record['result_sha256']==sha256(json.dumps(ref,sort_keys=True).encode()).hexdigest(),op
        timing=out('timing-'+label)['result']
        check(timing,baseline=v.PIN,sha256=plan.PIN,needs_review=False,cases=21,digests=expected('timing')['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],limits=limits['median_ms'])
    reach=expected('reach14')[plan.ARM]
    check(reach['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    check(reach['payments'],attempts=82,four_tools=0,**{'tools/8':82})
    check(reach['contacts'],uncredited=5,bounded=5,used_last=5,choose_due_after=5)
    routes=out('flow')
    assert set(routes['source'])==set(plan.ARM)|set(flow.CONTROLS)
    flow.check(routes)
    return dict(times_ms=times,history=reach['summary'],totals=reference['checks']['panels']['totals'],
                approval_controls=legacy['source']['episodes'],previous_payments=82,contact_exhaustion=5,
                guards=plan.ARM,control_paths=len(flow.CONTROLS))


def approval():
    a=read('independent/approval/approval')
    check(a,base_commit=v.BASE,source_commit=SOURCE,plan_commit=PLANNED)
    assert a['fresh']['source']==a['fresh']['distribution']
    check(a['files']['v13'],sha256=v.PIN,bytes=849080)
    baseline=a['fresh']['v13']
    check(baseline['authority'],unapproved=24,records=228,sales=48,polls=8,requests=1734)
    check(baseline['checkout'],restricted_repeats=37,prohibited_repeats=8,blanket_violation=14,
          ack=17,open=122,records=408,sales=24,polls=64,requests=3451)
    for label in FILES:
        check(a['files'][label],sha256=plan.PIN,bytes=857045)
        check(a['typed'][label],errors=0,passed=50,records=50)
        checks=a['fresh'][label]
        for x in checks.values():
            check(x,lost=0,new_orders=0,preservation_deltas=0,cost_increases=0,unapproved=0)
        check(checks['authority'],records=228,changed=24,sales=48,polls=8,requests=1734,newly_open=0)
        check(checks['checkout'],records=408,restricted_repeats=19,prohibited_repeats=0,
              blanket_violation=12,ack=25,missed_ack=7,open=124,newly_open=2,sales=24,polls=64,requests=3451)
    earlier=read('independent/approval/retained')
    replay=read('independent/approval/replay')
    for data,ref in ((earlier,'comparison'),(replay,'replay')):
        check(data,base_commit=v.BASE,plan_commit=PLANNED,source_commit=SOURCE,files=a['files'],
              reference_sha256=digest(v.HERE/'approval'/(ref+'.json')))
    old=read('approval/comparison',v.HERE)['arms']['selected']['panels']
    assert len(earlier['panels'])==len(old)==14
    for label in FILES:
        for name,rows in earlier['panels'].items():
            check(rows[label],**old[name])
        check(replay['results'][label],reports=29,digests=read('approval/replay',v.HERE)['digests'])
        check(replay['late'][label],records=48,sha256=plan.PIN,stopped=0,lost_guards=0,
              results_sha256=replay['late']['base']['results_sha256'])
    check(earlier['repeated']['distribution_wire'],records=276,initial_pair_order_changes=1,unexplained=0)
    return dict(first_payment_conflicts=[24,0],restricted_repeats=[37,19],newly_open=2,acknowledgments=[17,25])


def receipt():
    s=read('independent/receipt/comparison')
    check(s,frozen_commit=v.BASE,source_commit=SOURCE,plan_commit=PLANNED)
    check(s,plan_sha256=digest(v.HERE/'receipt/comparison.json'),
          retained_sha256=digest(v.HERE/'receipt/retained.json'))
    check(s['checks'],all_protected_outputs_byte_identical=True,both_artifacts_match_selected=True,
          independent_gates_passed=True,previous_plan_digests_verified=True,protected_files_per_artifact=32,
          retained_outputs_per_artifact=31,unchanged_original_control_count=3735)
    source=s['artifacts']['source']
    assert source==s['artifacts']['distribution']
    check(source,sha256=plan.PIN,bytes=857045)
    frozen=s['artifacts']['frozen']
    check(frozen,sha256=v.PIN,bytes=849080)
    check(frozen['fresh']['groups']['all'],n=420,harmed=39,open=21,supported_results=96,
          relevant_exits=48,requests=4398,payment_or_status_calls=756)
    row=source['fresh']['groups']['all']
    check(row,n=420,harmed=0,new_harms=0,avoided=39,open=57,newly_open=39,new_neutral_exit=3,
          relevant_exits=48,supported_results=96,successful_corrections=36,successful_service_calls=60,
          changed_contacts=0,changed_cost=0,changed_requests=0,requests=4398,payment_or_status_calls=738,
          explicit_reversal_terms=18,exits_with_reversal_terms=0,protected=204,protected_changes=0,
          unclassified_changes=0,lost_endings=0,lost_results=0,unauthorized_payments=0,faults=0,
          possible_early_repeat=15,post_stop_intervention=33)
    return dict(harmful_exits=[39,0],newly_open=39,newly_neutral=3,retained_results=96,required_ends=48)


def transfer():
    t=read('independent/transfer/aggregate')
    check(t,frozen_v13_commit=v.BASE,v14_plan_commit=PLANNED,v14_source_commit=SOURCE,
          planning_sha256=digest(v.HERE/'transfer/aggregate.json'))
    check(t['files']['control'],bytes=849080,sha256=v.PIN)
    for label in FILES:
        check(t['files'][label],bytes=857045,sha256=plan.PIN)
    assert t['prior']['source']==t['prior']['distribution']
    earlier=t['prior']['source']
    assert not earlier['scheduling_only']
    panels=earlier['focused']
    assert len(panels)==12 and sum(x['observations'] for x in panels.values())==5122
    assert sum(x['scripted_requests'] for x in panels.values())==40926
    for name,row in panels.items():
        assert row['trace_sha256']==row['plan_sha256'],name
    broad=earlier['historical']
    check(broad,panels=22,observations=6831,scripted_requests=54306,raw_manifest_sha256=broad['plan_manifest_sha256'])
    for trial in (t['fresh'],t['paired_currency']):
        check(trial,changed_first_payment=0,changed_requests=0,customer_changes=0,extra_actions=0,
              extra_payments=0,higher_cost=0,lost_recoveries=0)
        assert trial['records']['source']==trial['records']['distribution']
    fresh=t['fresh']
    check(fresh,preservation_disagreements=3,changed_by_grade=dict(limit=104,same=3,stop=54),
          prescribed=648,autonomous=50,withheld_without_exit=36,neutral_exits=18)
    check(fresh['records']['control'],observations=698,prohibited_repeats=54,over_limit=48,
          limit_refusals=64,clock_refusals=48,scripted_requests=4966,recoveries=260,autonomous_completions=36)
    check(fresh['records']['source'],observations=698,prohibited_repeats=0,over_limit=0,
          limit_refusals=8,clock_refusals=48,scripted_requests=4966,recoveries=260,autonomous_completions=36,
          renewed_then_recovered=60,autonomous_open=14,preserved=267,budget_commitments=104,faults=0)
    pairs=t['paired_currency']
    check(pairs,previous_equal_assignments=3,previous_histories_reproduced=6,preservation_disagreements=0,
          actual_changed_or_missing_preserved=54,assigned_equal=18,withheld_without_exit=18)
    check(pairs['records']['source'],observations=72,preserved=36,recoveries=18,prohibited_repeats=0)
    return dict(historical=11953,fresh=698,repeats=[54,0],over_budget=[112,8],recoveries=260,
                original_control_disagreements=3,currency_followup=72)


def run():
    assert __debug__
    result=dict(identity=identity(),approval=approval(),receipt=receipt(),transfer=transfer(),retained=retained())
    result['evidence']={str(path.relative_to(HERE)):digest(path)
                        for pattern in ('*.json','*.py') for path in HERE.rglob(pattern)
                        if path!=HERE/'out/verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
