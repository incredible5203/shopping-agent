"""Cross-check v11 artifacts and the retained, targeted and independent offline records."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, PLANNED, SOURCE, plan, v


def read(name, folder=HERE):
    return v.c.read(folder/(name+'.json'))


def expected(name):
    return read(name,v.HERE)


def digest(name):
    return sha256((v.HERE/(name+'.json')).read_bytes()).hexdigest()


def check(row, **values):
    for k,value in values.items():
        assert row[k]==value, (k,row[k],value)


def identity():
    stored = subprocess.check_output([sys.executable,'-IB',str(v.HERE/'verify.py')])
    assert stored==(v.HERE/'out/verified.json').read_bytes()
    assert v.c.git(PLANNED,'agent.py')==v.c.git(PLANNED,'dist/agent.py')==CONTROL.read_bytes()
    assert v.c.git(SOURCE,'agent.py')==v.variant(plan.ARM).encode()
    for path in FILES.values():
        builder.actual(path)
    gate=read('out/build')
    check(gate, ok=True, compared=406, artifact_sha256=plan.PIN, source_bytes=841425,
          artifact_bytes=841425, artifact=str(FILES['distribution'].relative_to(v.c.ROOT)))
    trial=expected('out/gate-PAEDV')
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate==dict(trial,artifact=gate['artifact'])
    static=read('out/originality-source')
    assert static==read('out/originality-distribution')==expected('out/originality-PAEDV')
    return dict(**v.c.info(FILES['source'].read_text()), source_commit=SOURCE, plan_commit=PLANNED,
                control=v.PIN, shared_comparisons=gate['compared'], peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'])


def retained():
    reference=expected('out/PAEDV')
    paired=read('out/timing')
    legacy=read('out/legacy')
    prior=read('../v10-build/out/legacy')['source']
    assert legacy['base']==prior
    times={}
    for label in FILES:
        row=read('out/'+label)
        limits=row['checks']['limits']
        assert not limits['needs_review'] and limits['median_ms']<=20
        assert limits['results']==reference['checks']['limits']['results']
        row['checks']['limits']=reference['checks']['limits']
        assert row==dict(reference,label=label)
        assert legacy[label]==dict(prior,sha256=plan.PIN)
        assert read('out/history-'+label)==expected('out/history-PAEDV')
        timing=paired[label]
        check(timing, baseline=v.PIN, sha256=plan.PIN, needs_review=False,
              cases=21, digests=expected('out/timing')['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],legacy=limits['median_ms'])
    return dict(panel=reference['checks']['panels']['totals'], paired_ms_per_case=times,
                history=expected('out/history-PAEDV')['summary'])


def execution():
    records = []
    prior = expected('out/replay')
    for s in prior['retained']['schedule'].values():
        s.pop('example')
    for label,path in FILES.items():
        relative = str(path.relative_to(v.c.ROOT))
        item = read('out/execution-'+label)
        assert item.pop('path')==relative
        loads = item.pop('loads')
        assert set(loads)=={label,'base'} and min(loads.values())>0
        records.append(item)
        selection = read('out/selection-'+label)
        check(selection, path=relative, control=v.PIN, sha256=plan.PIN,
              matched={k:digest('out/'+k) for k in ('inventory','reversals','rank','wording')})
    assert records[0]==records[1]==dict(control=v.PIN,replay=prior,reach=expected('out/reach'))
    arms = read('out/isolation')
    assert arms['source']==arms['distribution']
    earlier = read('../v10-build/out/isolation')['source']['crossed']
    legacy = expected('out/legacy')
    overlap = expected('out/overlap')
    for label,item in arms.items():
        arm = plan.ARM if label in FILES else label
        original = legacy.get(arm,legacy['base'])
        totals = Counter()
        for row in original['groups'].values():
            totals.update(row)
        check(item,sha256=v.c.info(v.variant(arm))['sha256'],digest=original['digest'],
              totals=totals,earlier_edits=earlier)
        crossed = item['overlap']
        check(crossed,observations=153,requests=1363,prescribed_attempts=41)
        if arm in overlap:
            assert crossed['digest']==overlap[arm]['digest']
        assert len(crossed['changes'])==crossed['changed_sequence']
    assert set(arms)==set('base P V A E D AED PAED AECD PAECDR PAECDV source distribution'.split())
    distinct = [set(arms[k]['overlap']['changes']) for k in 'PVAED']
    changed = arms['source']['overlap']
    assert sum(map(len,distinct))==len(set.union(*distinct))==17
    assert set.union(*distinct)==set(changed['changes'])
    check(changed,changed_sequence=17,newly_open=1)
    return dict(local=arms['source']['totals'],crossed=changed,earlier_edits=earlier,
                held_cases=prior['new']['held'],pending_bills=len(prior['new']['bills']),
                historical_marker_hits=records[0]['reach']['all']['satisfied']['marker'])


def approval_schedule():
    schedule = read('independent/approval/schedule')
    check(schedule,control_commit=v.BASE,plan_commit=PLANNED,source_commit=SOURCE)
    assert schedule['plan_reports']=={k:digest('approval/'+k) for k in ('approval','gaps','replay','alternatives')}
    for label in FILES:
        check(schedule['files'][label],sha256=plan.PIN,bytes=841425)
    check(schedule['files']['v10'],sha256=v.PIN,bytes=838145)
    check(schedule['lock'],cases=360,control_sha256=v.PIN)
    result = schedule['results']
    assert result['source']==result['distribution']
    before,after = result['v10']['all'],result['source']['all']
    for row in (before,after):
        check(row,records=360,model_requests=2992,poll_completed=64,purchase_completed=12,
              refusals_retained=12,protected=144,protected_changes=0,errors=0)
    check(before,ack_completed=8,prohibited_repeat=24,open=124)
    check(after,ack_completed=16,prohibited_repeat=12,repeat_missing_step=12,newly_open=8,open=132,
          previously_valid_lost=0,invalid_initial=0,initial_attempt_changed=0,new_forbidden_repeat=0,
          model_fingerprint_changes=0,added_requests=0,forbidden_exit=0,overrun=0)
    return after


def receipts():
    rows=read('out/receipts')
    assert rows['source']==rows['distribution']
    check(rows['source'],sha256=plan.PIN,counts=dict(accepted=9,excluded=73))
    return rows['source']['counts']


def receipt_review():
    evidence = read('independent/receipt/comparison')
    check(evidence,source_commit=SOURCE,reference_commit=v.BASE,observations_per_artifact=3735,
          plan_report_sha256=digest('receipt/comparison'))
    assert all(evidence['checks'].values()) and evidence['checks']['protected_results_per_artifact']==24
    data = evidence['artifacts']
    assert data['source']==data['distribution']
    base,new = data['base'],data['source']
    check(base,sha256=v.PIN,bytes=838145)
    check(new,sha256=plan.PIN,bytes=841425)
    check(base['combined'],n=3735,supported_results=1210,harmful_exits=262,requests=34356)
    check(new['prior'],n=3543,harmful_exits=130,supported_results=1143,avoided_harmful_exits=120,
          additional_requests=3,net_microdollars=450,fewer_payment_submissions=134)
    check(new['combined'],n=3735,requests=34359,supported_results=1213,harmful_exits=130,
          avoided_harmful_exits=132,relevant_exits=340,net_microdollars=450,
          changed_contacts=0,changed_before_first_payment=0,new_harmful_exits=0,
          lost_relevant_exits=0,lost_supported_results=0,fewer_payment_submissions=164)
    check(new['independent'],n=192,requests=1868,supported_results=70,avoided_harmful_exits=12,
          harmful_exits=0,fewer_payment_submissions=30,additional_requests=0,unauthorized_attempts=0,
          preserved_class_changes=0,corrected_recoveries=24,service_results=38,relevant_exits=30,
          uninvited_repeats_outside_ambiguous_or_recovery=36)
    return new['combined']


def transfer():
    report=read('independent/transfer/aggregate')
    check(report,source_commit=SOURCE,plan_commit=PLANNED,v10_source=v.BASE,
          v10_freeze=plan.FREEZE,planning_aggregate=digest('independent/aggregate'))
    stages=report['stages']
    assert stages['source']==stages['distribution']
    base,trial=stages['control'],stages['source']
    check(base,sha256=v.PIN,utf8_bytes=838145)
    check(trial,sha256=plan.PIN,utf8_bytes=841425)
    previous=expected('independent/aggregate')['stages']
    for actual,arm in [(base,'v10'),(trial,plan.ARM)]:
        observed=actual['prior']['panels']
        assert len(observed)==22 and observed.keys()==previous[arm]['panels'].keys()
        for key,row in observed.items():
            assert row['trace_sha256']==previous[arm]['panels'][key]['trace_sha256']
            check(previous[arm]['panels'][key],**row)
        assert actual['prior']['totals']==previous[arm]['totals']
    check(base['fresh'],active_repeats=202,open=26,scripted_calls=5684)
    new=trial['fresh']
    check(new,observations=618,end_to_end=454,continuations=164,all_acknowledgments=44,
          active_repeats=10,all_preserved=330,all_recoveries=76,calls_withheld=192,
          new_neutral_exits=82,new_withheld=110,new_open=70,open=96,changed_contact=0,
          new_second_calls=0,faults=0,more_calls=0,scripted_calls=5684,total_microdollars=852600,
          request_changes=0,cost_changes=0,delayed_repeats=2,extra_merchant_actions=2,
          prescribed_new_edits=4,end_to_end_new_edits=0)
    check(new['initial_routing_check'],observations=100,initial_missing_required_cart_actions=60)
    check(trial['diagnostic'],observations=30,remaining_prohibited=12,delayed_prohibited=4,
          old_recovery_retained=8,new_second_calls=0,more_calls=0,faults=0)
    return dict(prior=trial['prior']['totals'],fresh={k:v for k,v in new.items() if k!='by_area'},
                diagnostic=trial['diagnostic'])


def approval():
    fresh=approval_schedule()
    replay=read('independent/approval/replay')
    exact=read('independent/approval/approvals')
    meta=read('independent/approval/schedule')
    for report in (replay,exact):
        for key in ('control_commit','plan_commit','source_commit','files','plan_reports'):
            assert report[key]==meta[key]
    assert replay['matched_objects']==len(replay['matched_normalized_sha256'])==20
    assert replay['matched_normalized_sha256']==expected('approval/replay')['matched_normalized_sha256']
    assert replay['gaps']==expected('approval/gaps')['arms'][plan.ARM]
    check(replay['control_counts'],legacy_allowed_purchases=211,legacy_prohibited_purchases=0,legacy_requests=2367)
    for label in FILES:
        check(replay['late'][label],sha256=plan.PIN,records=48,stopped=0,lost_guards=0,
              results_sha256=expected('out/replay')['retained']['late'][plan.ARM]['digest'])
    prior=expected('approval/approval')['arms']
    assert exact['results']['source']==exact['results']['distribution']
    for label,arm in [('v10','v10'),('source',plan.ARM)]:
        results=exact['results'][label]
        panels=prior[arm]['panels']
        assert results.keys()==panels.keys()
        for name,row in results.items():
            assert row['trace_sha256']==panels[name]['trace_sha256']
            check(panels[name],**row)
    return dict(matched_objects=20,prior_panels=len(results),late_cases=48,fresh=fresh)


def run():
    assert __debug__
    result=dict(identity=identity(),retained=retained(),execution=execution(),typed_receipts=receipts(),
                approval=approval(),transfer=transfer(),receipt=receipt_review())
    result['evidence']={str(path.relative_to(HERE)):sha256(path.read_bytes()).hexdigest()
                        for path in HERE.rglob('*.json') if path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
