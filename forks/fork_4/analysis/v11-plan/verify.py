"""Verify the frozen baseline, trial identities, rejection evidence and preservation gates."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy11 import ARM, FREEZE, PIN, graph, v

SOURCE = '36841a08dfe64d0bfd1fd9968f545d99492bf346'


def read(name):
    return v.c.read(v.HERE/(name+'.json'))


def check(row, **values):
    for k, expected in values.items():
        assert row[k] == expected, (k, row[k], expected)


def identity():
    base = v.base().encode()
    assert v.c.git(SOURCE,'agent.py') == base == v.c.git(FREEZE,'agent_v10.py')
    for path in ('agent.py','dist/agent.py'):
        assert v.c.git(FREEZE,path) == base
    for path in ('agent_v10.py','agent_v10.json','dist/gate-v10.json'):
        assert v.c.git(FREEZE,path) == (v.c.FORK/path).read_bytes()
    record = read('../../agent_v10')
    check(record, version=10, build_commit=v.BASE, paid_evaluations=[], submissions=[])
    check(record['source'], sha256=v.PIN, same_bytes_as_artifact=True)
    check(record['artifact'], sha256=v.PIN, bytes=len(base))
    gate = read('../../dist/gate-v10')
    assert gate == read('../v10-build/out/build')
    check(gate, compared=406, ok=True, artifact_sha256=v.PIN)
    assert json.loads(json.dumps(graph(),default=sorted)) == read('out/dependencies')
    for arm in ('PAECDR',ARM):
        info = v.c.info(v.variant(arm))
        g = read('out/gate-'+arm)
        check(g, arm=arm, disposable=True, artifact_sha256=info['sha256'], source_bytes=info['bytes'],
              artifact_bytes=info['bytes'], ok=True, size_ok=True, similarity_ok=True, agent_main=True,
              security_faults=[], team_identity=[], identity_findings=[], explanatory_text=[])
        assert g['similarity'] and g['compared'] >= 406
    scan = read('out/originality-'+arm)
    check(scan, sha256=info['sha256'], bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    check(scan['team'], comparisons=96, distinct_peer_hashes=83)
    assert scan['delta']['reach']['candidate']==[1359,1359]
    return dict(control=v.PIN, freeze=FREEZE, **info, shared=g['compared'], peer_records=scan['team']['comparisons'])


def retained():
    old = read('../v10-build/out/source')
    history = read('../v10-build/out/history-source')
    arm = ARM
    report = read('out/'+arm)
    info = v.c.info(v.variant(arm))
    check(report, label=arm, **info)
    assert read('out/history-'+arm)==dict(history,sha256=info['sha256'])
    checks = report['checks']
    assert set(checks)==set(old['checks'])
    for name in ('panels','prefixes','matrix','interactions','decisions'):
        expected = old['checks'][name].copy()
        if name in ('panels','prefixes'):
            expected.update(info)
        if name=='prefixes':
            expected['history'] = dict(expected['history'],sha256=info['sha256'])
        if name in ('matrix','interactions'):
            expected['selected'] = dict(expected['selected'],**info)
        expected['comparison_digest'] = checks[name]['comparison_digest']
        assert checks[name]==expected and expected['equal_except_verified_file_identity'], (arm,name)
    check(checks['trace'], equivalent=True, cases=27, post_attempt=16, extra_reader_counts={})
    lim = checks['limits']
    check(lim, results=old['checks']['limits']['results'], sha256=info['sha256'], needs_review=False)
    assert median(lim['paired_mean_delta_ms_per_case'])==lim['median_ms']<=20
    timing = read('out/timing')
    check(timing, baseline=v.PIN, sha256=PIN, needs_review=False, cases=21)
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    totals=checks['panels']['totals']
    check(totals, correct=504, graded=511, observations=523, valid_orders=211, prohibited_orders=0, requests=2367)
    assert len(checks['panels']['unchanged_suites'])==9
    reach = read('out/reach')
    check(reach, sha256=PIN, summary=history['summary'])
    check(reach['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    assert not any(reach['hits'].values())
    for name,n in [('all',82),('nonterminal',26)]:
        check(reach[name],attempts=n)
        check(reach[name]['satisfied'],marker=0,four_tools=0,edit_then_ask=0)
    return dict(panels=totals, history=reach['summary'], payments=82, marker=0,
                median_ms=lim['median_ms'], paired_ms=timing['medians'])


def local():
    report=read('out/legacy')
    assert report['base']['digest']==read('../v10-plan/out/typed')['KNFA']['digest']
    for arm, expected in zip(('base','P','AED','V','PAED','AECD','PAECDR','PAECDV',ARM),
                             (22,22,22,12,22,16,6,6,12),strict=True):
        row=report[arm]
        check(row,**v.c.info(v.variant(arm)))
        totals=Counter()
        for g in row['groups'].values():
            totals.update(g)
        check(totals, n=406, required_retries=99, required_exits=16, requests=3417, bad_repeats=expected)
        assert not any(totals[k] for k in ('lost_retries','lost_exits','missed_exits','more_requests',
            'changed_preservation','unsafe_exits','new_repeats','new_unsafe_exits'))
    check(totals,wire_changes=10,lost_terminal=8)
    overlap=read('out/overlap')
    for arm,left in zip(('base','P','AED','V',ARM),(30,21,23,30,14),strict=True):
        obs=overlap[arm]
        check(obs,**v.c.info(v.variant(arm)))
        check(obs['totals'],n=153,requests=1363,permitted_probes=41,permitted_attempts=41,
              preserve=104,extra_calls=0)
        assert len(obs['residual'])==left
    assert sum(x['before']!=x['after'] for x in obs['changes'])==17
    check(obs['totals'],added_open=1,stale_before_edit=12)
    replay=read('out/replay')
    previous=read('../v10-plan/out/replay')
    assert replay['sha256']==PIN and replay['new']==previous['new']
    check(replay['new'],episodes=90,held=36,finished=54,later_calls_held=0)
    old=previous['retained']
    current=replay['retained']
    for group in ('schedule','matrix','late'):
        ref=old[group] if group=='schedule' else old[group]['KNFA']
        for who,pin in [('base',v.PIN),(ARM,PIN)]:
            check(current[group][who],sha256=pin,digest=ref['digest'])
    assert current['matrix']['base']['groups']==current['matrix'][ARM]['groups']
    check(current['late'][ARM],n=48,stopped=[],lost_guards=[])
    check(current['schedule'][ARM],episodes=96,pending=dict(priced_once=True,reserved_after=0))
    check(current['schedule'][ARM]['totals'],more_requests=0,calls=720,missed_end=0,unsafe_end=0)
    held=current['previous_holds']
    for key in ('episodes','held','digest','finished','bills'):
        assert held[key]==old['previous_holds'][key]
    assert held['hits']==dict(old['previous_holds']['hits'],**{'CartGate.declared_risk':36})
    return dict(legacy=totals,cross=obs['totals'],cross_remaining=left,
                billing_episodes=replay['new']['episodes'],prior_holds=held['episodes'])


def inventory():
    data=read('out/inventory')
    assert sum(data['retained'].values())==173
    assert data['totals']['payments']==82 and sum(x['n'] for x in data['exposure'].values())==26
    base=data['arms']['base']
    for arm,gains,losses in [('base',0,0),('B',2,4),('H',2,2),('U',4,4),('S',4,4),('G',4,4),(ARM,0,0)]:
        record=data['arms'][arm]
        check(record,**v.c.info(v.variant(arm)))
        assert (len(record['gains']),len(record['losses']))==(gains,losses)
        trace=record['focus']
        check(trace['observed'],lines=6,first=97,finding_sold=1,finding_named=0,initial_veto=0,
              open=12,compare=2,records=17,identical_fields=17,reported_available=17,unavailable=0)
        if arm=='G':
            check(trace['observed'],sent=1,carried=1,veto=1)
            check(trace['replay'],actions=111,terminal=None,stop='model_end')
        else:
            assert trace['replay']==base['focus']['replay']
    assert record['rows']==base['rows'] and record['focus']==base['focus']
    return dict(exposure=data['exposure'],control=base['focus'],normalized_losses=data['arms']['G']['losses'])


def decisions():
    ranking=read('out/rank')
    reversals=read('out/reversals')
    for name,gains,losses in [('control',0,0),('enum',4,2),('operation',2,0),('price',4,16),('evidence',4,2)]:
        key=ARM+'-'+name
        groups=ranking[key]['groups']
        assert groups==ranking['base-'+name]['groups']
        assert sum(len(g['gains']) for g in groups.values())==gains
        assert sum(len(g['losses']) for g in groups.values())==losses
        assert reversals[key]['sha256']==ranking[key]['sha256']
        assert reversals[key]['examples']==reversals['base-'+name]['examples']
        for x in reversals[key]['examples'].values():
            check(x['record'],stop=None,terminal='order')
            check(x['proposals'][-1],held=0,both_inspected=True,prices_rise=True)
    words=read('out/wording')
    for name in ('original','sequence'):
        a,b=[words[k+'-'+name] for k in ('base',ARM)]
        for field in ('entries','additional','stale','states','adverse_changed','ungraded_orders'):
            assert a[field]==b[field]
    check(words[ARM+'-original']['entries'],passed=20,graded=29)
    check(words[ARM+'-original']['additional'],passed=51,requests=619)
    check(b['entries'],passed=22,graded=29)
    check(b['additional'],passed=51,requests=654,orders=6)
    check(b,adverse_changed=33,ungraded_orders=6)
    return dict(ranking_cases=50,price_only_losses=16,changed_adverse=33,new_ungraded_orders=6)


def reviews():
    review=read('independent/aggregate')
    assert review['v10_commit']==v.BASE
    for name,arm in [('v10','base'),('capture','P'),('PAECDX','PAECDX'),('PAECDR','PAECDR'),(ARM,ARM)]:
        check(review['stages'][name],sha256=v.c.info(v.variant(arm))['sha256'])
    x=review['stages'][ARM]['totals']
    check(x,observations=6831,changed=127,calls_withheld=127,scripted_calls=54306,changed_contact=0,
          new_open=19,more_calls=0,new_second_calls=0,faults=0)
    check(review['stages']['wide']['totals'],changed_contact=4,more_calls=16)
    check(review['stages']['allhold']['totals'],new_open=60)
    assert review['adverse_isolations']['C']['changes']==4
    a=read('approval/approval')
    s=read('receipt/comparison')
    for n,f,pin in [('independent','capture11',review['protected_sha256']['capture11.py']),
                    ('approval','approval11',a['transform_sha256']),('receipt','receipt11',s['transform_sha256'])]:
        assert sha256((v.HERE/n/(f+'.py')).read_bytes()).hexdigest()==pin
    for name in ('approval','replay','alternatives'):
        obj=read('approval/'+name)
        assert obj['baseline_commit']==v.BASE and obj['candidate']['sha256']==PIN
    assert read('approval/replay')['matched_objects']==20
    check(read('approval/gaps'),full=32,seeded=32,baseline_commit=v.BASE)
    p=a['arms'][ARM]['panels']
    assert p==a['arms']['AED']['panels']
    for k,n,changed in [('boundary',144,8),('receipt',294,6),('clocks',192,16),('proof',402,18),('holdout',104,8)]:
        check(p[k],records=n,changed=changed,error=0,extra_requests=0,lost=0,changed_initial_authority=0)
    check(p['proof'],new_ack=10,prohibited=8,poll=84,purchase=6,protected_changes=0,requests=3468)
    assert [a['arms'][k]['panels']['proof']['changed'] for k in 'AED']==[4,6,8]
    check(s['arms'][ARM],sha256=PIN,n=3543)
    assert all(s['checks'].values()) and s['base_commit']==v.BASE
    summed=Counter()
    for ref in s['arms'][ARM]['refs'].values():
        g=s['breakdowns'][ref]
        summed.update({k:v for k,v in g.items() if type(v) is int})
    check(summed,n=3543,harmful_exits=130,avoided_harmful_exits=120,additional_requests=3,
          additional_requests_without_gain=0,net_microdollars=450,added_supported_results=3,
          lost_supported_results=0,lost_relevant_exits=0,new_harmful_exits=0,changed_before_first_payment=0)
    assert summed['fewer_payment_submissions']+summed['suppressed_repeats']==134
    assert summed['settled_or_polled']+summed['supported_results']==1143
    return dict(independent=x,approval=p['proof'],receipt=summed)


if __name__=='__main__':
    assert __debug__
    result=dict(identity=identity(),retained=retained(),local=local(),
                inventory=inventory(),decisions=decisions(),reviews=reviews())
    result['evidence']={str(path.relative_to(v.HERE)):sha256(path.read_bytes()).hexdigest()
                        for path in v.HERE.rglob('*.json') if path.name!='verified.json'}
    print(json.dumps(result,sort_keys=True,indent=2))
