"""Check the real build, the pinned functional comparison and independent summary records."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import checks as b
import execution
import capacity as c

FROZEN='2898505a4411b2a5d4724e724bfb8180f65ff2f1'

def report(name):
    return c.read(b.HERE/(name+'.json'))

def plan(name):
    return c.read(b.PLAN/(name+'.json'))

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def artifact():
    for path in ('agent_v7.py','agent_v7.json','dist/gate-v7.json'):
        assert c.git(FROZEN,path)==(c.FORK/path).read_bytes()
    assert c.control().encode()==(c.FORK/'agent_v7.py').read_bytes()
    with tempfile.TemporaryDirectory() as work:
        paths=execution.materialize(Path(work))
        pins={k:digest(path) for k,path in paths.items()}
    assert pins['base']==plan('verified')['compact']['sha256']
    gate=report('out/build')
    assert gate['ok'] and gate['size_ok'] and gate['agent_main'] and gate['similarity_ok']
    assert gate['source_bytes']==gate['artifact_bytes']==828657 and gate['artifact_sha256']==b.PIN
    assert gate['compared']==405 and gate['artifact']==str(b.FILES['distribution'].relative_to(c.ROOT))
    assert not any(gate[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    for label in b.FILES:
        scan=report('out/originality-'+label)
        assert scan['static_checks_pass'] and scan['sha256']==pins[label]==b.PIN
        assert scan['delta']['reach']['candidate']==[1355,1355] and not scan['delta']['new_self_method_collisions']
        assert not scan['team']['unique_unexplained_matches']
        assert scan==plan('out/originality-trial')
    return pins

def behavior(pins):
    expected=plan('out/trial')['checks']
    old=plan('history')['trial']
    for label in b.FILES:
        details=report('out/'+label)
        assert details['label']==label and details['sha256']==b.PIN
        runs=details['checks']
        assert set(runs)==set(b.p.TESTS)
        for k,r in runs.items():
            if k=='limits':
                assert r['sha256']==b.PIN and not r['needs_review'] and r['median_ms']<=20
                assert r['results']==expected[k]['results']
            else:
                assert r==expected[k],(label,k)
        replay=report('out/history-'+label)
        assert replay=={k:old[k] for k in ('sha256','confirmed_before_stop','summary','decisions')}
        assert replay['summary']['changed']==0 and replay['summary']['credited_exact']==44
    assert expected['panels']['totals']==plan('verified')['legacy']
    runs=report('out/execution')
    for k,pin in pins.items():
        charge=runs['scheduling'][k]
        order=runs['checkout'][k]
        assert charge['sha256']==order['sha256']==pin
        assert order['sequence_probes']==12 and order['episodes']==90
        assert charge['episodes']==96 and charge['pending']==dict(priced_once=True,reserved_after=0)
        ref='trial' if k in ('source','distribution','retry') else 'base'
        assert order['calls']==plan('dispatch')[ref]['calls']
        if k not in ('issue','retry'):
            assert order['digest']==plan('dispatch')[ref]['digest']
        cost_ref='combined' if k in b.FILES else 'issue' if k=='issue' else 'base'
        assert charge['digest']==plan('economy')[cost_ref]['digest']
    assert runs['paired']['prevented']==plan('dispatch')['trial']['changed']
    assert sum(runs['paired']['saved_after_hold'].values())==12
    return expected['panels']['totals']

def pair(arms,pins,base='compact'):
    assert arms['source']==arms['distribution'] and arms['source']['sha256']==b.PIN
    assert arms[base]['sha256']==pins['base']
    return arms['source']

def approvals(pins):
    old=report('independent/approval/replay')
    assert old['source_commit']==b.SOURCE and old['compact_commit']==b.BASE
    current=pair(old['arms'],pins)
    assert old['matching_plan_records'] and old['matching_source_distribution_records']
    assert old['all_legacy_suites_and_extra_unchanged'] and old['remaining_v0_purchases']==7
    assert old['settlement_unresolved_at_3_4_8']==[0,14,14]
    for name,pin in old['reference_reports_sha256'].items():
        assert pin==digest(b.PLAN/'losses'/(name+'.json'))
    assert current['legacy_sha256']==plan('losses/legacy')['arms']['named_issue']['records_sha256']
    assert current['ordinary_sha256']==plan('losses/ordinary')['arms']['named_issue']['sorted_fields_sha256']
    for k,entry in current['approval'].items():
        previous=plan('losses/approval')['arms']['named_issue']['panels'][k]
        # The independent build collector hashes the sorted fields in every row.
        assert entry==dict(records=previous['records'],requests=previous['requests'],
                           records_sha256=previous['sorted_fields_sha256'])
    assert sum(x['required_sent'] for x in current['exits'].values())==48
    assert not any(x['prohibited_sent'] for x in current['exits'].values())
    arms=report('independent/approval/schedule')['arms']
    fresh=pair(arms,pins)
    assert fresh['identical_shop_step_positions'] and fresh['identical_surviving_model_requests']
    total=fresh['total']
    assert total['records']==156 and total['valid_completed']==28 and total['mandatory_exit_sent']==8
    assert not any(total[k] for k in ('valid_lost','errors_or_limit_failures','mandatory_exit_missed',
                   'post_hold_requests','post_hold_shop_action','prohibited_initial','prohibited_repeat'))
    assert arms['compact']['total']['prohibited_repeat']==24
    return dict(observations=156,prohibited_before=24,prohibited_after=0,valid=28)

def retry(pins):
    r=report('independent/retry/comparison')
    assert r['reference_commit']==b.BASE and all(r['checks'].values())
    current=pair(r['arms'],pins)
    for k,arm in r['arms'].items():
        assert arm['sha256']==pins['base' if k=='compact' else k]
        assert arm['observations']==1481 and arm['matched_locked_plan_groups']==9
    rows={k:r['groups'][ref] for k,ref in current['summary'].items()}
    assert all(row['count']==r['panels'][k] for k,row in rows.items())
    assert not any(row[k] for row in rows.values() for k in ('changed_contacts','changed_valid_completions',
                   'extra_request_cases','lost_sessions','new_unsafe_exits'))
    assert [rows[k]['changed_actions'] for k in ('locked','fresh','semantic','boundaries')]==[6,60,102,30]
    compact=r['groups'][r['arms']['compact']['summary']['locked']]
    assert rows['locked']['completed_sessions']-compact['completed_sessions']==3
    assert rows['fresh']['valid_completions']==120 and rows['boundaries']['invited']==30
    assert rows['boundaries']['preserved_ungraded']==36
    assert all(t['wall_ms']['paired_median_delta']<=20 for t in r['timing'].values())
    branches=report('independent/retry/branches')
    assert branches['exact_disjoint_union']
    assert [sum(branches['arms'][k]['changed'].values()) for k in ('N','P','D','retry')]==[122,38,38,198]
    return dict(observations=1481,prevented=198,extra_neutral_endings=3)

def transfer(pins):
    r=report('independent/transfer/aggregate')
    assert r['source_commit']==b.SOURCE and r['control_commit']==b.BASE
    assert r['prior_aggregate_sha256']==digest(b.PLAN/'independent/aggregate.json')
    stages=r['stages']
    source=pair(stages,pins,'control')
    for k,trial in [('control','compact'),('source','named_issue')]:
        prior=plan('independent/aggregate')['stages'][trial]
        for name,group in stages[k]['prior'].items():
            assert group['trace_sha256']==prior[name]['sha256']
        assert sum(d['observations'] for d in stages[k]['prior'].values())==2240
    before=stages['control']
    calls=lambda d:sum(x['scripted_calls'] for x in d['prior'].values())
    assert (calls(before),calls(source))==(17034,16790)
    fresh=source['fresh']
    assert not any(fresh[k] for k in ('changed_completion','changed_messages','faults','over_contacts','step_overruns'))
    def total(field):
        return sum(x[field] for x in fresh['areas'].values())
    assert total('observations')==428 and total('stopped_repeats')==52 and total('invited_successes')==28
    assert fresh['delayed_repeats_after_change']==6 and fresh['areas']['unresolved']['attempted_twice']==12
    assert total('model_calls')==3794 and sum(x['model_calls'] for x in before['fresh']['areas'].values())==3830
    return dict(prior=2240,prior_calls_saved=244,fresh=428,fresh_prevented=52,fresh_invited=28,
                fresh_calls_saved=36,prior_entry_prohibited_remaining=prior['entry']['prohibited_repeats'])

def verify():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    pins=artifact()
    return dict(source_commit=b.SOURCE,compact_commit=b.BASE,frozen_v7=FROZEN,build=plan('trial'),
                public_comparisons=report('out/build')['compared'],legacy=behavior(pins),remaining_vs_v0=7,
                approval=approvals(pins),retry=retry(pins),transfer=transfer(pins),live_gain_measured=False,
                release='hold')

if __name__=='__main__':
    print(json.dumps(verify(),indent=2,sort_keys=True))
