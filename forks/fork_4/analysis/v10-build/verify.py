"""Cross-check v10 artifacts and the retained, targeted and independent offline records."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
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
    assert runpy.run_path(str(v.HERE/'verify.py'))['run']()==expected('out/verified')
    assert v.c.git(PLANNED,'agent.py')==v.c.git(PLANNED,'dist/agent.py')==CONTROL.read_bytes()
    assert v.c.git(SOURCE,'agent.py')==v.variant(plan.ARM).encode()
    for path in FILES.values():
        builder.actual(path)
    gate=read('out/build')
    check(gate, ok=True, compared=406, artifact_sha256=plan.PIN, source_bytes=838145,
          artifact_bytes=838145, artifact=str(FILES['distribution'].relative_to(v.c.ROOT)))
    trial=expected('out/gate-KNFA')
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate==dict(trial,artifact=gate['artifact'])
    static=read('out/originality-source')
    assert static==read('out/originality-distribution')==expected('out/originality-KNFA')
    return dict(**v.c.info(FILES['source'].read_text()), source_commit=SOURCE, plan_commit=PLANNED,
                control=v.PIN, shared_comparisons=gate['compared'], peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'])


def retained():
    reference=expected('out/KNFA')
    paired=read('out/timing')
    legacy=read('out/legacy')
    prior=read('../v9-build/out/legacy')['source']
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
        assert read('out/history-'+label)==expected('out/history-KNFA')
        timing=paired[label]
        check(timing, baseline=v.PIN, sha256=plan.PIN, needs_review=False,
              cases=21, digests=expected('out/timing')['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],legacy=limits['median_ms'])
    return dict(panel=reference['checks']['panels']['totals'], paired_ms_per_case=times,
                history=expected('out/history-KNFA')['summary'])


def execution():
    records=[]
    for label,path in FILES.items():
        item=read('out/execution-'+label)
        assert item.pop('path')==str(path.relative_to(v.c.ROOT))
        loads=item.pop('loads')
        assert set(loads)=={label,'base'} and loads[label]>=3 and loads['base']>=2
        records.append(item)
    prior=expected('out/replay')
    prior['retained']['schedule'].pop('example')
    assert records[0]==records[1]==dict(control=v.PIN, changes=expected('out/changes'),
                                       replay=prior, reach=expected('out/reach'))
    arms=read('out/isolation')
    assert arms['source']==arms['distribution']
    for group,labels in [('typed','base K KN NFA source distribution'),('scope','N A'),
                         ('untyped','F FA'),('clock','J Y V')]:
        table=expected('out/'+group)
        for label in labels.split():
            record=table[plan.ARM if label in FILES else label]
            counts=Counter()
            for row in record['groups'].values():
                counts.update(row)
            check(arms[label], sha256=record['sha256'], digest=record['digest'], totals=dict(counts))
    for label,n in dict(base=0,K=12,N=0,KN=30,F=0,A=0,FA=0,NFA=0,source=30,distribution=30).items():
        grid=arms[label]['crossed']
        check(grid, observations=72, permitted_preserved=42)
        assert grid.get('suppressed',0)==n and grid.get('adverse_repeat',0)==30-n
    return dict(local=arms['source']['totals'], crossed=arms['source']['crossed'],
                changed_modes=records[0]['changes']['modes'], held_cases=prior['new']['held'],
                held_followup_calls=prior['new']['later_calls_held'], pending_bills=len(prior['new']['bills']),
                historical_marker_hits=records[0]['reach']['all']['satisfied']['marker'])


def receipt():
    report=read('independent/receipt/comparison')
    check(report, reference_commit=v.BASE, source_commit=SOURCE, observations_per_artifact=3096,
          prior_report_sha256=digest('receipt/comparison'))
    assert all(report['checks'].values())
    files=report['artifacts']
    selected=files['source']
    assert selected==files['distribution'] and files['base']['sha256']==v.PIN
    ref=expected('receipt/comparison')
    check(selected, sha256=plan.PIN, inherited=ref['arms'][plan.ARM]['totals'],
          local_state=ref['state_followup'][plan.ARM])
    fresh=selected['fresh']
    check(fresh, n=168, changed=20, suppressed_repeats=20, avoided_harmful_exits=10, harmful_exits=17,
          unsupported_repeats=31, saved_requests=40, completed_recoveries=25, supported_second_calls=32,
          settled_or_polled=65, withheld_authorizations=16, relevant_exits=16, changed_contacts=0,
          new_harmful_exits=0, lost_results=0, lost_required_exits=0, increased_cost=0, unauthorized_orders=0,
          affected_recoveries=0, changed_before_first_payment=0, changed_unclassified=0, additional_requests=0)
    return fresh


def approval():
    a=read('independent/approval/approvals')
    schedule=read('independent/approval/schedule')
    history=read('independent/approval/replay')
    for report in (a,schedule,history):
        check(report, source_commit=SOURCE, plan_commit=PLANNED, control_commit=plan.FREEZE)
        assert report['plan_reports']=={k:digest('approval/'+k) for k in ('approval','gaps','replay')}
        for label in FILES:
            check(report['files'][label], sha256=plan.PIN, bytes=838145)
        check(report['files']['base'], sha256=v.PIN, bytes=837091)
    ref=expected('approval/approval')
    for group,arm in [('control','v9'),('source_and_distribution',plan.ARM)]:
        row=a[group]
        for name in ('previous_cases','receipts','timing','obligations','typed'):
            original=ref[name][arm]
            for k,value in row[name].items():
                base=original[k]
                assert value==(base['completed'] if isinstance(base,dict) else base), (name,k)
        check(row['schema'], allowed=84, denied=240, results_sha256=ref['schema']['compared_sha256'][arm])
        check(row['gaps'], full=32, seeded=32, results_sha256=expected('approval/gaps')['arms'][arm]['result_sha256'])
    check(schedule['lock'], target_sha256=plan.PIN, control_sha256=v.PIN, count=240)
    check(schedule['v9']['total'], forbidden_followups=20, rejected_repeat_violations=8, open=68, requests=1998)
    fresh=schedule['source_and_distribution']['total']
    check(fresh, rows=240, initial_violations=0, forbidden_followups=0, rejected_repeat_violations=0,
          changed_preservation=0, preservation=60, lost=0, limits=0, errors=0, requests=1948, open=88)
    for k,n in [('purchase',20),('poll',32),('no_order',24),('ack',16)]:
        assert fresh[k]['success']==n
    assert schedule['source_and_distribution']['by_step']['3']==schedule['v9']['by_step']['3']
    ref=expected('approval/replay')
    check(history, matched_objects=15, matched_normalized_sha256=ref['matched_normalized_sha256'],
          controls=ref['controls'])
    for name,panel in history['prior_panels'].items():
        check(ref['separate_panels'][name], **panel)
    for label in FILES:
        assert history['late'][label]==ref['late_step'][plan.ARM]
    return dict(new=fresh, prior_objects=history['matched_objects'], gaps=history['controls']['counts']['gaps'])


def transfer():
    report=read('independent/transfer/aggregate')
    check(report, source_commit=SOURCE, plan_commit=PLANNED, v9_source=v.BASE,
          v9_freeze=plan.FREEZE, planning_aggregate=digest('independent/aggregate'))
    stages=report['stages']
    assert stages['source']==stages['distribution']
    base,trial=stages['control'],stages['source']
    check(base, sha256=v.PIN, utf8_bytes=837091)
    check(trial, sha256=plan.PIN, utf8_bytes=838145)
    ref=expected('independent/aggregate')
    for stage,arm in [(base,'v9'),(trial,plan.ARM)]:
        expected_panels={'typed':ref['typed_followup'][arm]}
        for prefix,name in [('prior','prior'),('plan','fresh')]:
            for key,record in ref['stages'][arm][name].items():
                expected_panels[prefix+'-'+key]=record
        observed=stage['prior']['panels']
        assert len(observed)==19 and observed.keys()==expected_panels.keys()
        totals=Counter()
        for key,row in observed.items():
            assert row['trace_sha256']==expected_panels[key]['trace_sha256']
            check(expected_panels[key], **row)
            totals.update({k:v for k,v in row.items() if isinstance(v,int)})
        assert dict(totals)==stage['prior']['totals']
    check(base['prior']['totals'], observations=5581, scripted_calls=44860)
    old=trial['prior']['totals']
    check(old, observations=5581, calls_withheld=94, new_open=15, changed_contact=0, faults=0,
          new_second_calls=0, more_calls=0, scripted_calls=44812)
    check(base['fresh'], observations=502, end_to_end_open=20, all_acknowledgments=4,
          scripted_calls=4518, max_microdollars=1650, all_recoveries=78)
    new=trial['fresh']
    check(new, observations=502, end_to_end=310, continuations=192, calls_withheld=110,
          outcome_changes={'second to exit':44,'second to withheld':66}, new_open=44,
          end_to_end_open=64, all_acknowledgments=20, all_holds=50, all_recoveries=78,
          all_preserved=294, previously_correct_lost=0, changed_contact=0, more_calls=0,
          new_second_calls=0, faults=0, scripted_calls=4350, max_microdollars=1650)
    return dict(prior=old, fresh={k:v for k,v in new.items() if k!='per_panel'})


def run():
    assert __debug__
    return dict(identity=identity(), retained=retained(), execution=execution(), receipt=receipt(),
                approval=approval(), transfer=transfer())


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
