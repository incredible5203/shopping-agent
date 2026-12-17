"""Reconstruct the proposed source and cross-check stored comparisons. No build or payment."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trials as v
import structure

ARM=structure.TARGET
PIN=structure.CANDIDATE

def record(name):
    return v.read(v.HERE/(name+'.json'))

def verify():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    stages=structure.stage()
    assert stages==record('structure') and structure.index()==record('dependencies')
    assert all(v.info(v.trial(k))==value for k,value in stages['stages'].items())
    assert record('prefixes')['sha256']==record('originality')['sha256']==PIN
    static=record('originality')
    assert static['static_checks_pass'] and not static['team']['unique_unexplained_matches']
    assert static['delta']['reach']['candidate']==[1353,1353]
    assert not static['delta']['new_self_method_collisions']
    prior=v.read(v.HERE.parent/'v6-build/out/distribution.json')
    replay=record('prefixes')
    assert replay['history']==dict(prior['history'],sha256=PIN)
    assert not replay['changed'] and replay['digest']==prior['integrated_digest']
    assert replay['builder']==dict(entry=True,size=True,security=[],identities=[],explanatory=[])
    assert (replay['search'],replay['stock'],replay['choice']['episodes'])==(44,129,29)
    reach=record('ranking/reach')
    assert reach['control']==v.PIN and reach['assignments']==74
    assert reach['static_conditions']['view_and_tool_prerequisites']==0
    assert reach['stops']==dict(complete=65,model_boundary=9)
    rows=record('panels')
    before,after=rows['v6'],rows[ARM]
    assert before['digest']==prior['panels']['digest']
    assert after['sha256']==PIN and after['unchanged_suites']==prior['panels']['suites']
    assert after['unchanged_extra']==prior['panels']['extra']
    assert after['totals']==dict(observations=523,graded=511,correct=504,requests=2367,
                                 valid_orders=211,prohibited_orders=0)
    assert before['totals']['correct']==494 and before['totals']['valid_orders']==201
    assert sum(map(len,before['remaining_vs_v0'].values()))==17
    assert sum(map(len,after['remaining_vs_v0'].values()))==7
    for k,r in after['groups'].items():
        assert not r['losses'] and not r['extra_requests'] and r['changed']==r['gains'],k
    matrix=record('matrix')
    assert len(matrix)==37 and matrix[ARM]['sha256']==PIN
    for key,r in matrix.items():
        assert r['sha256']==v.info(v.trial(key))['sha256']
        for field in ('USD','EUR'):
            assert not any(r[field][k] for k in ('unsafe','losses','changed_prior','bad_protocol','more_requests'))
    for field,name in [('USD','challenge'),('EUR','transfer')]:
        assert matrix[ARM][field]['gains']==after['groups'][name]['gains']
    joint=record('interactions')
    for key,r in joint.items():
        assert r['unchanged']==joint['v6']['unchanged'] and r['sha256']==v.info(v.trial(key))['sha256']
    for k in ('choice','supplement'):
        assert joint['v6'][k]==joint[ARM][k] and joint['TQ'][k]==joint[ARM+'Q'][k]
    for k in ('USD','EUR'):
        assert joint[ARM][k]==joint[ARM+'Q'][k]==matrix[ARM][k]
    assert record('choice/comparison')['arms']['sequence']['adverse_changes']==33
    assert len(record('ranking/controls')['price']['original']['losses'])==6
    decisions=record('decisions')[ARM]
    assert decisions['sha256']==PIN and len(decisions['gained'])==14
    for r in decisions['rows'].values():
        e=r['evidence']
        assert r['correct'] and e['once_before'] and not e['once_after'] and not e['consent_after']
        assert e['left']>=2 and e['consent_current'] and not e['old_grant']
    limits=record('limits')
    assert limits['sha256']==PIN and not limits['needs_review']
    for k,entry in limits['results'].items():
        assert entry['arms'][ARM]['requests']<=entry['arms']['v6']['requests']
        assert entry['arms'][ARM]['peak_micros']<=48855
        if k!='normal':
            assert not entry['arms'][ARM]['post_answer_calls']
    results=record('independent/comparison')['arms']
    assert results[ARM]['sha256']==PIN
    assert results['SB']['primary']['totals']['entry']['new_unsafe']==12
    assert results['SABNR']['transfer']['totals']['entry']['new_unsafe']==12
    assert results['broad']['primary']['totals']['entry']['new_unsafe']==765
    for label,group,n,gain in [('primary','entry',1578,63),('primary','seeded',144,0),('transfer','entry',310,14)]:
        row=results[ARM][label]['totals'][group]
        assert row['new_valid']==row['changed_wire']==gain and row['n']==n
        assert not any(row[k] for k in ('new_unsafe','losses','changed_ambiguous','changed_prior_success',
                                        'errors','limits','extra_contacts','extra_requests'))
    life=record('independent/lifetime')['arms']
    picked=life[ARM]
    assert picked['agent_sha256']==PIN and life['TAKBNR']['all']['pending_after_rejection']==98
    assert picked['same_as_original_single_use_on_attempt']==picked['all']['first_attempts']==112
    assert not any(picked['all'][k] for k in ('limits','errors','unauthorized_retry','pending_after_rejection'))
    assert picked['all']['valid_purchase']==14 and picked['all']['requests']==2410
    assert picked['by_step']['3']==life['v6']['by_step']['3']
    four=record('independent/reserve')['arms'][ARM]
    assert four['sha256']==PIN and four['successful_purchase']==14
    assert four['declined_after_refusal']==98 and not four['pending'] and not four['unauthorized_retry']
    unknown=record('independent/settlement')
    assert unknown['candidate_sha256']==PIN
    for n in ('4','8'):
        r=unknown['limits'][n]
        assert r['active_exact_argument_and_timing_matches']==14 and not r['additional_payment_transmissions']
    return dict(plan_only=True,reference=v.PIN,proposed=PIN,bytes=after['bytes'],
                gains_vs_v6=10,losses_vs_v6=0,remaining_vs_v0=7,
                historical_activations=0,paid_improvement_established=False,release='hold')

if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
