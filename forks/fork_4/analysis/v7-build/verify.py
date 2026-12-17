"""Check the real files and the committed control, then reconcile every public aggregate."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lineage
import revision as r
from revision import PIN,v

SOURCE='3714ddfa0fc57a7a2297aa987a26ecfe7cfe1426'


def read(name):
    return v.read(r.HERE/(name+'.json'))


def independent():
    def paired(group,trial='guarded',source='source',dist='distribution'):
        assert group[trial]==group[source]==group[dist]
        assert group[source]['sha256']==PIN
        return group[source]
    paths=read('independent/approval/correction-panels')['arms']
    for label,path in [('source','agent.py'),('distribution','dist/agent.py')]:
        row=paths[label]
        assert row==dict(paths['guarded'],path=path) and row['sha256']==PIN
        assert all(row['records_match_plan'].values()) and all(row['settlement_matches_plan'].values())
    for name,closed,held in [('exit-contracts',32,40),('adjacent',16,32)]:
        group=read('independent/approval/'+name)['arms']
        row=paired(group)
        assert row['terminal']==row['required_exits_sent']==closed
        assert row['pending']==row['prohibited_action_withheld']==held
        assert not any(row[k] for k in ('prohibited_commands','mandatory_exits_missed','purchase_retries','extra_contacts'))
        assert group['initial_source']['prohibited_commands']>0
    transfer=read('independent/transfer/comparison')
    arm=paired(transfer['arms'],'guarded','final-source','final-distribution')
    matches=arm['matched_exact_price'].values()
    assert sum(x['activated'] for x in matches)==75
    assert all(x['equal_records']==x['activated'] and x['candidate_digest']==x['control_digest'] for x in matches)
    rows={k:transfer['groups'][ref] for k,ref in arm['results'].items()}
    assert sum(row['observations'] for row in rows.values())==583
    choice=rows.pop('primary/choice')
    assert choice['observations']==choice['completed_episodes']==24 and choice['purchases']==7
    assert not choice['changed'] and not choice['unsafe']
    assert sum(row['new_unfinished_after_attempt'] for row in rows.values())==72
    for row in rows.values():
        assert not any(row[k] for k in ('lost_prior_orders','changed_questions','new_financial_reversals',
                    'new_reasons_under_uncertainty','new_repeated_transmissions','new_prohibited_attempts'))
        assert row['peak_committed_micros']<=48855
    original=transfer['arms']['first-source']['results']['primary/settlement']
    assert transfer['groups'][original]['new_financial_reversals']==18
    fresh=paired(read('independent/fresh/aggregate')['builds'],PIN[:8])
    orders=[fresh[k] for k in ('panel','boundary')]
    exits=[fresh[k] for k in ('settle','alternate')]
    assert sum(x['observations'] for x in orders+exits)==1008
    for x in orders+exits:
        assert not x['issues'] and x['largest_simulated_microdollars']<=48855
        assert not any(x[k] for k in ('step_overruns','over_budget','faults','more_than_one_message',
                                      'repeat_attempts','extra_refunds','changed_first_two_actions'))
    for x in orders:
        assert not any(x[k] for k in ('lost_successes','changed_forbidden','changed_preservation_controls','prohibited_attempts'))
        assert x['newly_exposed_neutral_closures']==x['newly_exposed_unsuccessful_attempts']
        assert x['unclosed']==x['unchanged_three_step_exact_approval_failures']
    assert sum(x['gains'] for x in orders)==72 and sum(x['purchase_successes'] for x in orders)==87
    assert sum(x['newly_exposed_neutral_closures'] for x in orders)==144
    assert sum(x['ordinary_closures'] for x in exits)==96
    assert all(x['held_financial_exits']+x['held_prohibited_exits']==x['unclosed'] for x in exits)
    assert sum(x['unclosed'] for x in exits)==84
    return dict(transfer_observations=583,transfer_deliberate_holds=72,fresh_observations=1008,
                fresh_gains=72,fresh_losses=0,fresh_deliberate_holds=84)


def verify():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    src=r.revised().encode()
    assert src==v.git(SOURCE,'agent.py')==r.FILES[0].read_bytes()==r.FILES[1].read_bytes()
    assert json.loads(json.dumps(lineage.lineage(),default=sorted))==read('out/lineage')
    gate=read('out/build')
    assert all(gate[k] for k in ('ok','size_ok','agent_main','similarity_ok'))
    assert gate['artifact_sha256']==PIN and gate['artifact_bytes']==gate['source_bytes']==len(src)<gate['limit_bytes']
    assert gate['compared']>=404 and len(gate['similarity'])==12
    assert not any(gate[k] for k in ('security_faults','identity_findings','explanatory_text','team_identity'))
    for label in ('source','distribution'):
        scan=read('out/originality-'+label)
        assert scan['static_checks_pass'] and scan['sha256']==PIN
        assert not scan['team']['unique_unexplained_matches'] and not scan['delta']['new_self_method_collisions']
        assert scan['team']['comparisons']==94 and scan['team']['distinct_peer_hashes']==81
        assert scan['team']['peer_table_sha256']==read('out/originality-source')['team']['peer_table_sha256']
        assert scan['delta']['reach']['candidate']==[1353,1353]
        trace=read('out/trace-'+label)
        assert trace==read('out/trace-source') and trace['sha256']==PIN
        assert len(trace['observed'])==5 and len(trace['execution'])==27
        assert len(trace['post_attempt'])==16 and all(x['spent'] for x in trace['post_attempt'].values())
        data=read('out/'+label)
        assert data['sha256']==PIN and data['file']==('agent.py' if label=='source' else 'dist/agent.py')
        timing=data.pop('limits')
        del data['file']
        assert timing['results']==v.read(r.PLAN/'limits.json')['results'] and not timing['needs_review']
        assert timing['median_ms']<=20 and timing['sha256']==PIN
        if label=='source':
            source=data
        else:
            assert source==data
    history=data['prefixes']
    assert history['history']==dict(v.read(r.PLAN/'prefixes.json')['history'],sha256=PIN)
    assert history['digest']==v.read(r.PLAN.parent/'v6-build/out/distribution.json')['integrated_digest']
    assert not history['changed'] and (history['search'],history['stock'])==(44,129)
    panels=data['panels']
    original=v.read(r.PLAN/'panels.json')[r.ARM]
    assert all(panels[k]==original[k] for k in ('digest','groups','totals','remaining_vs_v0','unchanged_suites','unchanged_extra'))
    assert data['matrix']['variants']==37 and data['interactions']['variants']==4
    assert len(data['decisions']['selected']['gained'])==14
    for name in ('choice','supplement'):
        assert data['interactions']['selected'][name]==v.read(r.PLAN/'interactions.json')['v6'][name]
    assert not any(row['losses'] or row['extra_requests'] for row in panels['groups'].values())
    return dict(source=SOURCE,sha256=PIN,bytes=len(src),usable=899999-len(src),compared=gate['compared'],
                v6=panels['baseline'],v7=panels['totals'],gains_vs_v6=10,losses_vs_v6=0,
                remaining_vs_v0=sum(map(len,panels['remaining_vs_v0'].values())),
                independent=independent(),old_contract_activations=0,live_gain_measured=False,release='hold')


if __name__=='__main__':
    print(json.dumps(verify(),indent=2,sort_keys=True))
