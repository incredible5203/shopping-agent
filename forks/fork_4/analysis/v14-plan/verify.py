"""Verify v13 pins, proposed v14 bytes, preservation panels and independent comparison summaries."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy14 import ARM, PIN, graph, v
sys.path.insert(0,str(v.HERE.parent/'v13-plan'))
from interface13 import contract

REJECTED = 'DKBVHL'
ORIGINAL = 'DKBVXL'


def read(name):
    return json.loads((v.HERE/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def digest(name):
    return sha256((v.HERE/name).read_bytes()).hexdigest()


def check(row, **expected):
    for k,value in expected.items():
        assert row[k] == value, (k, row[k], value)


def baseline():
    assert __debug__
    raw = v.base().encode()
    for path in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git(v.BASE,path) == (v.c.FORK/path).read_bytes()
    record = read('../../agent_v13')
    check(record, version=13, paid_evaluations=[], submissions=[])
    check(record['source'], sha256=v.PIN, same_bytes_as_artifact=True)
    check(record['artifact'], sha256=v.PIN, bytes=len(raw))
    assert read('../../dist/gate-v13')==read('../v13-build/out/build')
    for path in ('agent.py','dist/agent.py'):
        assert (v.c.FORK/path).read_bytes()==raw
        assert record['build_commit']=='17b485e29e480cd1107a7b5745a7ee66b794619e'
        assert raw == v.c.git(record['build_commit'],path)
    check(read('../../dist/gate-v13'), compared=408, ok=True, artifact_sha256=v.PIN)
    index = graph()
    assert json.loads(json.dumps(index, default=sorted)) == out('anatomy14')
    assert index['unchanged'] == 1205
    assert contract() == out('interface')['interface']
    return dict(commit=v.BASE, sha256=v.PIN, changed=index['changed'], added=index['added'],
                fields=index['introduced_state'], public_revision=contract()['revision'])


def retained(arm):
    info = v.c.info(v.variant(ORIGINAL if arm==REJECTED else arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v13-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v13-build/out/source')['checks']
    checks = report['checks']
    assert set(checks) == set(old)
    for name in ('panels','prefixes','matrix','interactions','decisions'):
        expected = old[name].copy()
        if name in ('panels','prefixes'):
            expected.update(info)
        if name=='prefixes':
            expected['history'] = dict(expected['history'],sha256=info['sha256'])
        if name in ('matrix','interactions'):
            expected['selected'] = dict(expected['selected'],**info)
        expected['comparison_digest'] = checks[name]['comparison_digest']
        assert checks[name]==expected and expected['equal_except_verified_file_identity'], (arm,name)
    extra={}
    if arm==ARM:
        for n in (3,4,8):
            extra['ordinary/'+str(n)]={'CartGate.direct_result':2 if n==3 else 4,
              'CartGate.message_evidence':1,'CartGate.simple_view':1 if n==3 else 2,'Runtime.act':3}
    check(checks['trace'], equivalent=True, cases=27, post_attempt=16, extra_reader_counts=extra)
    lim = checks['limits']
    check(lim, results=old['limits']['results'], sha256=info['sha256'], needs_review=False)
    assert median(lim['paired_mean_delta_ms_per_case'])==lim['median_ms']<=20
    totals = checks['panels']['totals']
    check(totals, correct=504, graded=511, observations=523, valid_orders=211, prohibited_orders=0, requests=2367)
    assert len(checks['panels']['unchanged_suites'])==9
    return dict(**info, median_ms=lim['median_ms'], panels=totals, history=hist['summary'])


def audit(arm, pin, prefix):
    info = v.c.info(v.variant(arm))
    assert info['sha256']==pin
    g = out('gate-'+arm)
    check(g, arm=arm, disposable=True, artifact_sha256=pin, source_bytes=info['bytes'],
          artifact_bytes=info['bytes'], ok=True, size_ok=True, similarity_ok=True, agent_main=True,
          security_faults=[], team_identity=[], identity_findings=[], explanatory_text=[],
          compared=409, limit_bytes=900000)
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=99, distinct_peer_hashes=85)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1365,1365]
    timing = out(prefix+'timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert timing['digests'][arm]==timing['digests']['v13']
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    prior=read('../v12-plan/out/legacy')['PDHUBR']
    for name,row in out(prefix+'prior').items():
        check(row, **v.c.info(v.variant(name)), digest=prior['digest'], changed=0)
        totals=Counter()
        for group in row['groups'].values():
            totals.update(group)
        check(totals, n=406, required_retries=99, required_exits=16, requests=3417, bad_repeats=12)
    cross=out(prefix+'intersections')
    assert cross[arm]['digest']==cross['base']['digest'] and not cross[arm]['changes']
    check(cross[arm]['totals'], n=153, attempted=41, permitted=41, extra_calls=0, added_open=0)
    assert len(cross[arm]['residual'])==10
    replay=out(prefix+'replay')
    earlier=read('../v13-plan/out/final-replay')
    assert replay['sha256']==pin and replay['new']==earlier['new']
    check(replay['new'], episodes=90, held=36, finished=54, later_calls_held=0)
    old=earlier['retained']
    current=replay['retained']
    for group in ('schedule','matrix','late'):
        ref=old[group]['CNQELVMU']
        for who,h in [('base',v.PIN),(arm,pin)]:
            check(current[group][who], sha256=h, digest=ref['digest'])
    assert current['matrix']['base']['groups']==current['matrix'][arm]['groups']
    check(current['late'][arm], n=48, stopped=[], lost_guards=[])
    check(current['schedule'][arm], episodes=96, pending=dict(priced_once=True,reserved_after=0))
    check(current['schedule'][arm]['totals'], more_requests=0, calls=720, missed_end=0, unsafe_end=0)
    assert current['previous_holds']==dict(old['previous_holds'],sha256=pin)
    interface=out('interface')['arms']
    check(interface[arm],**info,n=216,digest=interface['base']['digest'],historical=interface['base']['historical'])
    check(interface[arm]['historical']['attempts'],canonical=82,orders=82,four_tools=0,delivered=0)
    reach=out('reach14')
    assert reach[arm]==dict(reach['base'],**info)
    check(reach[arm]['payments'],attempts=82,four_tools=0,position_three=0,edit_then_question=0,
          single_allowance=0,**{'tools/8':82})
    check(reach[arm]['contacts'],uncredited=5,bounded=5,used_last=5,unreserved=5,outside_gate=5,
          choose_due_after=5,**{'chain/act/act/send/within/ask_next/interview/within/turns/work/run':5})
    return dict(public=g['compared'],team=scan['team']['comparisons'],paired_ms=timing['medians'],
                retained_prefixes=interface[arm]['historical']['summary'],payment_attempts=82,four_tools=0)


def identity(row,arm):
    info=v.c.info(v.variant(arm))
    check(row,sha256=info['sha256'],bytes=info['bytes'])


def reviews():
    a=read('approval/comparison')
    check(a,base_commit=v.BASE,transform_sha256=digest('approval/approval14.py'))
    for key,code in [('selected',ARM),('control','DKTVRHL'),('v13','base')]:
        identity(a['arms'][key],code)
    for code,row in read('approval/approval')['arms'].items():
        identity(row,code if code!='v13' else 'base')
    check(a['typed'],passed=50,records=50,wrong=0,errors=0,sha256=PIN)
    replay=read('approval/replay')
    identity(replay['selected'],ARM)
    assert replay['reports']==len(replay['digests'])==29
    before=a['arms']['v13']['panels']
    panels=a['arms']['selected']['panels']
    assert len(panels)==14
    for name,r in panels.items():
        check(r,errors=0,new_orders=0,new_repeats=0,lost=0,lost_polls=0,lost_ack=0,
              preservation_deltas=0,model_changes=0,cost_increases=0,unapproved=0,withheld_valid=0)
    for name,prior,n,sales in [('charge',24,348,56),('first',6,174,80),('explicit',24,120,32),('stress',8,240,40)]:
        check(before[name],unapproved=prior,records=n,complete=sales)
        check(panels[name],orders_withheld=prior,initial_changes=prior,records=n,complete=sales,newly_open=0)
    check(before['monitor'],restricted_repeats=40,records=480,requests=3896)
    check(panels['monitor'],restricted_repeats=12,records=480,requests=3896,added_ack=8,newly_open=4)
    check(panels['post'],records=288,restricted_repeats=6,added_ack=8,newly_open=2)
    s=read('receipt/comparison')
    check(s,selected_sha256=PIN,transform_sha256=digest('receipt/exit14.py'))
    for code in ('base','B','BV','T','TV','TVR','V',ARM):
        identity(s['arms'][code],code)
    check(s['arms']['B']['continuation'],lost_results=12,lost_relevant_exits=3,preserved_changes=21)
    check(s['arms']['first_dual_terminal']['service'],lost_results=3,lost_relevant_exits=3)
    warnings={}
    for name,n,harm,mid,remaining,paid,ends in [('matrix',126,27,16,10,38,10),('service',312,37,17,0,81,36),
                                                 ('continuation',180,15,6,0,51,9),('reserve',216,22,11,0,48,24)]:
        for code,expected in [('base',harm),('TV',mid),('TVR',remaining),(ARM,remaining)]:
            row=s['arms'][code][name]
            if name=='matrix':
                row=row['canonical_first_delivery']
            check(row,n=n,harmful_exits=expected,paid=paid,relevant_exits=ends,extra_requests=0,
                  additional_cost=0,lost_results=0,lost_relevant_exits=0,preserved_changes=0,
                  supported_changes=0,new_harms=0,newly_open=harm-expected)
        warnings[name]=dict(n=n,before=harm,after=remaining,newly_open=harm-remaining,retained=paid,ends=ends)
    retained=read('receipt/retained')
    check(retained,selected_sha256=PIN,reference_sha256=v.PIN, frozen_commit=v.BASE)
    check(retained['prior']['delta'],changed_histories=0)
    assert retained['prior']['candidate']==retained['prior']['frozen']
    check(retained['prior']['candidate'],n=3735,harmful_exits=49,supported_results=1213,relevant_exits=340)
    for label,n,duplicates,exits,supported,required in (
            ('challenge',328,8,0,72,36),('reserve',84,4,1,24,12),('final_position',52,4,4,8,0)):
        check(retained[label]['delta'],duplicate_removed=duplicates,new_exit=exits,newly_finished=exits,
              lost_required_exits=0,lost_supported_results=0,new_harmful_exits=0,unauthorized_calls=0,
              changed_requests=0,changed_costs=0,changed_contacts=0)
        check(retained[label]['candidate'],n=n,supported_results=supported,relevant_exits=required)
    t=read('transfer/aggregate')
    check(t,frozen_v13_commit=v.BASE,carry14_sha256=digest('transfer/carry14.py'))
    private={'broad':'1f984cb8f174c9a356369d60f286264d14d40d2e349690c141d50929310df6bc',
             'oldF':'d1b85fd3a4c4c8d4d7d6277ac00e82aa7c71b6a8cf64df5b00d935e8ae3a2768'}
    check(t['agent_sha256'],**private)
    check(t['targeted']['oldF'],observations=32,lost_recoveries=32)
    check(t['targeted']['broad'],observations=96,lost_recoveries=96)
    for code,pin in t['agent_sha256'].items():
        if code in private:
            continue
        assert v.c.info(v.variant(code))['sha256']==pin,code
    fresh=t['fresh']
    check(fresh['base'],prohibited_repeats=76,over_limit=24,ceiling_rejections=72)
    check(fresh['XL'],changed_preservation_at_valid_budget=4,preservation_exact=300)
    for code in ('HL',ARM):
        check(fresh[code],observations=820,prohibited_repeats=0,over_limit=0,ceiling_rejections=8,
              completed=40,neutral_exits=24,scripted_requests=5840,preserved_recoveries=296,preservation_exact=304,
              changed_by_grade=dict(limit=88,stop=76),lost_recoveries=0,extra_payments=0,customer_differences=0)
    assert sum(x['observations'] for x in t['earlier'].values())==4302
    for x in t['earlier'].values():
        check(x,lost_recoveries=0,changed_preservation_at_valid_budget=0,extra_actions=0,extra_payments=0,
              higher_cost=0,faults=0,customer_differences=0)
    check(t['earlier']['new13'],observations=516,completed=268,changed_public=24,preserved_recoveries=176)
    check(t['historical'],observations=6831,panels=22,scripted_requests=54306,raw_manifest_sha256=t['historical']['v13_manifest_sha256'])
    return dict(approval_panels=len(panels),historical_reports=29,conflicts_avoided=24,monitor_remaining=12,
                payment_exits=warnings,transfer_changed=fresh[ARM]['changed_by_grade'],transfer_opened=fresh[ARM]['opened'])


def collateral():
    scope=out('scope14')
    for code,entry in scope.items():
        identity(entry,code)
        for group,r in entry['groups'].items():
            check(r,n=72,new_payments=0,extra_requests=0,protected=44,protected_changes=0)
            if group.startswith('5/'):
                assert r==scope['base']['groups'][group]
    assert Counter(scope[ARM]['changes'])==sum((Counter(scope[k]['changes']) for k in ('DKA','TVR','HL')),Counter())
    check(scope[ARM]['groups']['4/first'],newly_open=8,repeats=4,conflict=0,harmful_exit=0,required_exit=4)
    wide=out('widen14')
    assert wide['front']['digest']==wide['selected']['digest']
    check(wide['wide']['groups']['absent/limited'],gained_authority=14,newly_open=6)
    cash=out('authority')
    assert cash[ARM]['gaps']==cash['base']['gaps'] and cash[ARM]['digest']==cash['A']['digest']
    check(cash[ARM]['gaps'],graded_recoveries=0,missed_endings=0,unsupported_after_read=0)
    assert cash[ARM]['n']==84 and len(cash[ARM]['changes'])==12
    for r in cash[ARM]['changes']:
        assert r['old'] and not r['new'] and r['key'][0] in ('charge','only') and r['requests']<=0
    contacts=out('choice14')
    check(contacts['base']['replay'],at_risk=5)
    check(contacts['base']['replay']['contacts'],last_with_choice=5,zero_reserved=5,outside_gate=5,needed_message=5)
    for mode,gained,lost in [('broad',5,3),('display',5,1),('narrow',3,1),('interview',5,1)]:
        item=contacts[mode]
        check(item['panels']['original']['totals'],gained=gained,lost=lost,new_unsafe=lost)
        check(item['replay']['summary'],changed_credited=0)
    topic=out('topic14')
    for mode,unsafe,valid in [('base',12,6),('display',24,12),('narrow',24,12),('topic',12,6),('amount',6,6)]:
        check(topic[mode]['totals'],n=36,unsafe=unsafe,valid=valid)
    check(topic['amount']['groups']['alias'],paid=0)
    check(topic['amount']['groups']['unsupported'],paid=6)
    for test in ('reversal','supply'):
        trial=out(test)
        assert trial[ARM]==dict(trial['base'],**v.c.info(v.variant(ARM)))
    stock=out('supply')
    assert [(len(stock[t]['gains']),len(stock[t]['losses'])) for t in ('broad','narrow')]==[(8,10),(2,4)]
    for code in ('both','positive','either'):
        assert any(row['losses'] for row in out('reversal')[code]['groups'].values())
    return dict(scope=288,five_tool_changes=0,adverse_scope_new_authority=14,contacts_at_risk=5,v0_gaps_remaining=7)


def verify():
    record=dict(baseline=baseline(),selected=retained(ARM),rejected=retained(REJECTED),
                independent=reviews(),collateral=collateral(),audit=audit(ARM,PIN,''))
    for old,code in [(REJECTED,ORIGINAL),('DKATVHL','DKATVXL')]:
        identity(out('originality-'+old),code)
    record['evidence']={str(p.relative_to(v.HERE)):sha256(p.read_bytes()).hexdigest()
                        for p in v.HERE.rglob('*') if p.suffix in ('.py','.json') and p.name!='verified.json'}
    return record


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
