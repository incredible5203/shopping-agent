"""Cross-check v12 artifacts and the retained, targeted and independent offline records."""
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
    check(gate, ok=True, compared=407, artifact_sha256=plan.PIN, source_bytes=844626,
          artifact_bytes=844626, artifact=str(FILES['distribution'].relative_to(v.c.ROOT)))
    trial=expected('out/gate-'+plan.ARM)
    assert trial.pop('disposable') and trial.pop('arm')==plan.ARM
    assert gate==dict(trial,artifact=gate['artifact'])
    static=read('out/originality-source')
    assert static==read('out/originality-distribution')
    # The two current working peer files no longer duplicate a frozen peer.
    trial=expected('out/originality-'+plan.ARM)
    check(trial['team'], distinct_peer_hashes=83)
    trial['team'].update(distinct_peer_hashes=84,
              peer_table_sha256='cccf9a2fa207fed73a9646adc4e044896a86863b0dba74501e4dfa201c74e952')
    assert static==trial
    check(static['team'],comparisons=97,unique_unexplained_matches=0)
    return dict(**v.c.info(FILES['source'].read_text()), source_commit=SOURCE, plan_commit=PLANNED,
                control=v.PIN, shared_comparisons=gate['compared'], peer_records=static['team']['comparisons'],
                reachable=static['delta']['reach']['candidate'])


def retained():
    reference=expected('out/PDHUBR')
    paired=read('out/timing')
    legacy=read('out/legacy')
    prior=read('../v11-build/out/legacy')['source']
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
        assert read('out/history-'+label)==expected('out/history-PDHUBR')
        timing=paired[label]
        check(timing, baseline=v.PIN, sha256=plan.PIN, needs_review=False,
              cases=21, digests=expected('out/timing')['digests'])
        for key in ('cpu','elapsed'):
            sample=timing['paired_ms_per_case'][key]
            assert len(sample)==8 and round(median(sample),4)==timing['medians'][key]<=20
        times[label]=dict(**timing['medians'],legacy=limits['median_ms'])
    return dict(panel=reference['checks']['panels']['totals'], paired_ms_per_case=times,
                history=expected('out/history-PDHUBR')['summary'])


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
              matched={k:digest('out/'+k) for k in ('supply','reversal')})
    assert records[0]==records[1]==dict(control=v.PIN,replay=prior,reach=expected('out/reach'))

    arms=read('out/isolation')
    assert arms['source']==arms['distribution']
    earlier=read('../v11-build/out/isolation')['source']['earlier_edits']
    legacy=expected('out/legacy')
    overlap=expected('out/overlap')
    assert set(arms)==(set(overlap)-{plan.ARM}) | set(FILES)
    for label,item in arms.items():
        arm=plan.ARM if label in FILES else label
        original=overlap[arm]
        check(item,sha256=v.c.info(v.variant(arm))['sha256'],digest=original['digest'],
              changed=sorted(x['probe'] for x in original['changes']))
        if arm in legacy:
            total=Counter()
            for group in legacy[arm]['groups'].values():
                total.update(group)
            check(item,legacy=legacy[arm]['digest'],totals=total)
        if label in FILES or label=='base':
            check(item,earlier_edits=earlier)
    assert set(arms['source']['changed'])==set(arms['P']['changed']+arms['D']['changed'])
    return dict(local=arms['source']['totals'],crossed=overlap[plan.ARM]['totals'],earlier_edits=earlier,
                held_cases=prior['new']['held'],pending_bills=len(prior['new']['bills']),
                historical_marker_hits=records[0]['reach']['all']['satisfied']['marker'])


def dispatch():
    from flow import LINES
    records=read('out/flow')
    assert records['source']==records['distribution']
    check(records['base'],sha256=v.PIN)
    check(records['source'],sha256=plan.PIN)
    old,now=(records[label]['episodes'] for label in ('base','source'))
    assert set(now)==set(old)==set(LINES)
    suffix={'P':['skip_sale'],'D':['skip_sale'],'H':['set_bag'],'U':[],'B':[],'R':['pay_now']}
    for k,item in now.items():
        check(item,lines=sorted(LINES[k]),initial_digest=old[k]['initial_digest'],
              actions=['set_bag','contact_shopper','pay_now']+suffix[k])
        assert item['requests']<=old[k]['requests'] and item['actions']!=old[k]['actions']
        assert old[k]['wire_digest']!=item['wire_digest']
    return {k:x['lines'] for k,x in now.items()}


def receipts():
    rows=read('out/receipts')
    assert rows['source']==rows['distribution']
    check(rows['source'],sha256=plan.PIN,counts=dict(accepted=9,excluded=73))
    return rows['source']['counts']


def approval():
    review=read('independent/approval/approval')
    retained=read('independent/approval/retained')
    check(review,source_commit=SOURCE,base_commit=plan.FREEZE,plan_commit=PLANNED)
    for k in ('files','lock_sha256','source_commit','base_commit','plan_commit','history_driver_sha256'):
        assert review[k]==retained[k]
    check(review['files']['base'],sha256=v.PIN,bytes=841425)
    for label in FILES:
        check(review['files'][label],sha256=plan.PIN,bytes=844626)
    check(review['lock'],cases=486,baseline=v.PIN,target=plan.PIN)
    check(review['currency_lock'],records=96,existing_lock_sha256=review['lock_sha256'])
    for series in (review['independent'],review['currency'],retained['results']):
        assert series['source']==series['distribution']
    before=review['independent']['base']['all']
    new=review['independent']['source']
    after=new['all']
    check(before,bad_repeat=16,payments=576)
    for row in (before,after):
        check(row,records=486,requests=3990,first_sale=18,refusals=18,polls=60,exit_due=12,
              contacts=414,opened=132,first_payments=378,errors=0,overrun=0)
    assert new['strict_original_parity'] is False
    check(after,bad_repeat=0,payments=558,repeat_to_neutral=18,protected_changes=2,protected=246,
          unauthorized=0,first_changed=0,model_changes=0,forbidden_exit=0,new_violation=0,lost=0)
    currency=review['currency']['source']
    check(currency['all'],records=96,requests=864,protected=64,protected_changes=0,lost=0,errors=0)
    for k in ('missing','other'):
        check(currency['by_feature'][k],records=24,payments=48,changed=0)
    check(retained,plan_schedule_sha256=digest('approval/approval'),
          plan_envelope_sha256=digest('approval/boundaries'))
    panels=expected('approval/approval')['arms'][plan.ARM]['panels']
    boundary=expected('approval/boundaries')['arms'][plan.ARM]
    panels['bounds']=boundary['full']
    check(retained['results']['source']['bounds'],prefix_sha256=boundary['prefix_sha256'])
    for k,n,changes in [('bounds',108,8),('challenge',360,12),('fresh12',840,28)]:
        row=retained['results']['source'][k]
        check(row,trace_sha256=panels[k]['trace_sha256'],records=n,changed=changes,bad_repeat=0,
              errors=0,protected_changes=0,newly_open=0,lost=0,overrun=0)
    check(retained['results']['source']['bounds'],prefix_only=60,prefix_changes=0,missed_poll_with_spare=8)
    return dict(new=after,currency=currency['all'])


def service():
    report=read('independent/receipt/comparison')
    check(report,frozen_commit=plan.FREEZE,source_commit=SOURCE,plan_sha256=digest('receipt/comparison'))
    assert all(report['checks'].values())
    check(report['checks'],planned_outputs_per_artifact=27,protected_files_compared_per_artifact=29)
    artifacts=report['artifacts']
    assert artifacts['source']==artifacts['distribution']
    before,after=artifacts['frozen'],artifacts['source']
    check(before,sha256=v.PIN,bytes=841425)
    check(after,sha256=plan.PIN,bytes=844626)
    planned=expected('receipt/comparison')['arms'][plan.ARM]
    for k in ('prior','novel','continuation','once'):
        check(planned[k],**after[k])
    check(after['prior'],n=3735,supported_results=1213,harmful_exits=61,relevant_exits=340,
          newly_open=97,open=1001)
    for row in (before,after):
        check(row['fresh'],n=410,paid=114,service=64,recoveries=40,relevant_exits=54)
    check(before['fresh'],harmful_exits=48,open=66,payments=688,requests=4090)
    check(after['fresh'],harmful_exits=0,open=114,newly_open=48,requests=4058,payments=644,
          preservation_changes=0,unauthorized_payment_calls=0,lost_results=0,lost_endings=0,
          changed_edits=0,first_payment_prefix_changes=0,contact_changes=0,faults=0,withheld=20,
          additional_requests=0,blocked_calls_sent=0)
    check(after['instrumented'],n=115,same_external_histories=True)
    check(after['instrumented']['events'],actual_decline_veto_R=4,repeat_review_R=28,
          second_purchase_or_poll_sent_after_notice=28,declared_edit_H=20,explicit_pair_B=32,explicit_stop_U=4)
    return dict(previous=after['prior'],fresh=after['fresh'])


def history():
    report=read('independent/approval/replay')
    meta=read('independent/approval/approval')
    for k in ('files','lock_sha256','source_commit','base_commit','plan_commit','history_driver_sha256'):
        assert report[k]==meta[k]
    original=expected('approval/replay')['arms'][plan.ARM]
    check(report,plan_sha256=digest('approval/replay'),control_sha256=original['prior_sha256'],
          historical=original['legacy'],missed_vs_v0=original['stock_and_reserve'],
          schema=original['schema'],limited=original['limited'])
    hashes=report['matched_sha256']
    assert hashes['source']==hashes['distribution']==original['result_sha256']
    assert len(hashes['source'])==25 and len(hashes['base'])==10
    assert hashes['base'].items()<=hashes['source'].items()
    assert report['controls']['source']==report['controls']['distribution']
    assert report['late']['source']==report['late']['distribution']==original['late']
    return dict(matched_objects=len(hashes['source']),control_objects=len(hashes['base']),
                gaps=report['missed_vs_v0'],late=original['late'])


def transfer():
    report=read('independent/transfer/aggregate')
    check(report,source_commit=SOURCE,plan_commit=PLANNED,frozen_commit=plan.FREEZE,
          plan_aggregate_sha256=digest('independent/aggregate'))
    assert report['artifacts']==read('independent/approval/approval')['files']
    prior=report['reproduced_plan']
    check(prior,prior_panels=22,source_and_distribution_replayed=True)
    reference=expected('independent/aggregate')['arms'][plan.ARM]
    for k in ('prior','fresh','diagnostic','transfer','state','mechanism'):
        assert prior[k]==reference[k]
    check(prior['snapshot_evidence'],paired=82,equal_before=82,matched_after=80,
          position_advanced_with_same_pending_and_stale_basket=2,second_payment_withheld=2)
    assert prior['raw_manifest_sha256']['source']==prior['raw_manifest_sha256']['distribution']
    check(prior['ordering_review']['distribution']['fresh'],order_only=1,exact_on_repeat=1)
    assert prior['ordering_review']['source']=={}
    fresh=report['fresh_checks']
    assert fresh['source']==fresh['distribution']
    check(report['new_labels'],same=278,retry=46,hold=178,stop=40)
    check(fresh['base'],remaining_repeats=108,accepted_store_actions=2322)
    row=fresh['source']
    check(row,observations=542,changed=134,accepted_store_actions=2226,extra_edits=6,
          original_repeats=108,remaining_repeats=0,forbidden_exits=0,valid_recoveries=46,
          contact_changes=0,additional_payments=0,contact_or_step_excesses=0,preservation_changes=0,
          faults=0,new_open=0,cost_changes=0,request_sequence_changes=0,lost_recoveries=0,
          scripted_calls=4312,boundary_counts=dict(clock=36,limit=8))
    check(row['autonomous'],observations=218,completed=140,neutral_exits=32,bounded_only=20,other_open=58)
    check(row['prescribed'],observations=324,suppressed_exits=26,suppressed_repeats=76,bounded_only=24)
    return dict(fresh=row,prior=prior['prior'],ordering_review=prior['ordering_review'])


def run():
    assert __debug__
    result=dict(identity=identity(),retained=retained(),execution=execution(),typed_receipts=receipts(),
                paths=dispatch(),approval=approval(),history=history(),transfer=transfer(),receipt=service())
    result['evidence']={str(path.relative_to(HERE)):sha256(path.read_bytes()).hexdigest()
                        for path in HERE.rglob('*.json') if path.name!='verified.json'}
    return result


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
