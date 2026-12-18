"""Verify the v14 build, each retained trial and the evidence for the v15 decision."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy15 import ARM, PIN, graph, v
sys.path.insert(0,str(v.HERE.parent/'v13-plan'))
from interface13 import contract

def read(name):
    return json.loads((v.HERE/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def check(row, **expected):
    for k,value in expected.items():
        assert row[k] == value, (k, row[k], value)


def baseline():
    assert __debug__
    raw = v.base().encode()
    assert raw==v.c.git('c8e9f44c887e8217136fe4c2c27d9ee9adada82d','agent.py')
    for file in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git('c1376095a243d3b2492145590bbf4e4775344099',file)==(v.c.FORK/file).read_bytes()
    check(read('../v14-build/out/build'),artifact_sha256=v.PIN,ok=True)
    index=graph()
    assert json.loads(json.dumps(index,default=sorted))==out('anatomy15')
    check(index,added=[],introduced_state=[],unchanged=1208,changed=['CartGate.payment_warning','Runtime.act','Runtime.left'])
    assert contract() == out('interface')['interface']
    return dict(commit=v.BASE, sha256=v.PIN, changed=index['changed'], added=index['added'],
                fields=index['introduced_state'], public_revision=contract()['revision'])


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v14-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v14-build/out/source')['checks']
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
    check(checks['trace'], equivalent=True, cases=27, post_attempt=16, extra_reader_counts={})
    lim = checks['limits']
    check(lim, results=old['limits']['results'], sha256=info['sha256'], needs_review=False)
    assert median(lim['paired_mean_delta_ms_per_case'])==lim['median_ms']<=20
    totals = checks['panels']['totals']
    check(totals, correct=504, graded=511, observations=523, valid_orders=211, prohibited_orders=0, requests=2367)
    assert len(checks['panels']['unchanged_suites'])==9
    return dict(**info, median_ms=lim['median_ms'], panels=totals, history=hist['summary'])


def audit(arm, pin):
    info = v.c.info(v.variant(arm))
    assert info['sha256']==pin
    g = out('gate-'+arm)
    check(g, arm=arm, disposable=True, artifact_sha256=pin, source_bytes=info['bytes'],
          artifact_bytes=info['bytes'], ok=True, size_ok=True, similarity_ok=True, agent_main=True,
          security_faults=[], team_identity=[], identity_findings=[], explanatory_text=[],
          compared=412 if arm==ARM else 409, limit_bytes=900000)
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=102 if arm==ARM else 99,
          distinct_peer_hashes=87 if arm==ARM else 86)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1365,1365]
    if arm!=ARM:
        return g['compared']
    check(out('initial-gate-'+arm),artifact_sha256=pin,compared=410,ok=True)
    first=out('initial-originality-'+arm)
    check(first,sha256=pin,static_checks_pass=True,delta=scan['delta'])
    check(first['team'],unique_unexplained_matches=0,comparisons=99,distinct_peer_hashes=86)
    timing = out('timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert timing['digests'][arm]==timing['digests']['v14']
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    prior=read('../v12-plan/out/legacy')['PDHUBR']
    for name,row in out('prior').items():
        check(row, **v.c.info(v.variant(name)), digest=prior['digest'], changed=0)
        totals=Counter()
        for group in row['groups'].values():
            totals.update(group)
        check(totals, n=406, required_retries=99, required_exits=16, requests=3417, bad_repeats=12)
    cross=out('intersections')
    assert cross[arm]['digest']==cross['base']['digest'] and not cross[arm]['changes']
    check(cross[arm]['totals'], n=153, attempted=41, permitted=41, extra_calls=0, added_open=0)
    assert len(cross[arm]['residual'])==10
    replay=out('replay')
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
    return dict(compared=g['compared'],team=scan['team']['comparisons'],paired_ms=timing['medians'],
                previous=totals,overlap=cross[arm]['totals'],residual=cross[arm]['residual'])


def total(row):
    t=Counter()
    for part in row['groups'].values():
        t.update(part)
    return t


def safeguards():
    first=out('dispatch15')
    for arm,row in first.items():
        check(row,**v.c.info(v.variant(arm)))
        assert total(row)['n']==346
    for arm,n in [('K',6),('O',6),('KO',12),('T',10),('L',0),('C',4),('KOTCL',34)]:
        check(total(first[arm]),changed=n,protected_changed=0,extra_requests=0,new_payment=0)
    check(total(first['F']),support_lost=6,protected_changed=12)
    check(total(first['B']),lost_correction=2,protected_changed=8)
    reserve=out('reserve15')['arms']
    for arm,n in [('base',20),('KOTL',16),('KOTCL',4),(ARM,0)]:
        check(reserve[arm],**v.c.info(v.variant(arm)))
        check(total(reserve[arm]),n=226,protected=184,protected_changed=0,forbidden_terminal=n,
              denials=42,calls=2004,corrective=24,corrective_lost=0,new_payments=0,added_actions=0)
    check(total(reserve[ARM]),required=12,correct_close=12,newly_open=8,changed=28)
    rows=out('closure15')['arms']
    for arm,row in rows.items():
        check(row,**v.c.info(v.variant(arm)))
        check(total(row),n=578,protected_changed=0,new_payments=0,lost_correction=0)
        for group,counts in row['groups'].items():
            control=rows['base']['groups'][group]
            for k in ('n','edits','requests','microdollars','attempts','after_stop_edit'):
                assert counts[k]==control[k]
    check(rows['base']['groups']['initial'],immediate=18,after_edit=12,correct_close=6,negative=4)
    check(rows[ARM]['groups']['initial'],immediate=0,after_edit=0,correct_close=18,negative=0)
    check(total(rows['base']),forbidden_after_stop=66,correct_close=6,immediate=30,after_edit=36)
    check(total(rows[ARM]),forbidden_after_stop=0,required_close=18,correct_close=18,negative=0,
          protected=470,changed=78,newly_open=30,requests=4967,edits=820,after_stop_edit=36)
    scope=out('scope15')
    for arm,row in scope['matrix'].items():
        check(row,**v.c.info(v.variant(arm)))
        for key,stats in row['groups'].items():
            check(stats,n=72,new_payments=0,extra_requests=0,protected=44,protected_changes=0)
            if not key.startswith('4/'):
                assert stats==scope['matrix']['base']['groups'][key]
    assert scope['clocks']['L']==scope['clocks'][ARM]
    check(scope['clocks'][ARM],negative=0,admission_changes=0)
    return dict(closure={k:total(b) for k,b in rows.items()},reserve={k:total(b) for k,b in reserve.items()},
                clocks=scope['clocks'])


def exposures():
    paths=out('paths15')
    check(paths,trial=PIN,base=v.PIN)
    check(paths['summary'],replayed=74,exact=65,credited_exact=44,changed=0)
    assert len(paths['boundaries'])==5
    for b in paths['boundaries']:
        check(b,credited=False,end='bound')
        assert b['gate']['spent']==b['gate']['pending']>=1
        check(b['choice'][0],messages=3,reserved=0,after=True,remaining=0,cart=0,show=True,indexed=0)
    check(paths['totals']['credited/order'],histories=40,repeat_episodes=17,repeat_same=7,repeat_exact=0)
    check(paths['totals']['uncredited/order'],histories=16,repeat_episodes=7,repeat_exact=1)
    events=Counter()
    for key,row in paths['recoveries'].items():
        events[key.split('/')[0]]+=row['events']
    assert events==dict(stock=13,budget=5,price=4,waiver=4)
    cash=out('authority')
    assert cash[ARM]==dict(cash['base'],**v.c.info(v.variant(ARM)))
    check(cash[ARM]['gaps'],graded_recoveries=0,missed_endings=0,unsupported_after_read=0)
    assert cash[ARM]['n']==84
    choice=out('choice15')
    assert choice[ARM]==dict(choice['base'],**v.c.info(v.variant(ARM)))
    check(total(choice[ARM]),n=96,unsafe=32,valid=16)
    for mode,gained,lost,unsafe in [('reserve',16,0,32),('last',16,0,32),('facts',12,4,12),('currency',6,10,6)]:
        check(total(choice[mode]),n=96,gained=gained,lost=lost,added_unsafe=unsafe)
        check(choice[mode]['replay']['summary'],changed_credited=0,changed_failing_prefixes=2)
    for test in ('reversal','supply'):
        trial=out(test)
        assert trial[ARM]==dict(trial['base'],**v.c.info(v.variant(ARM)))
    stock=out('supply')
    assert [(len(stock[t]['gains']),len(stock[t]['losses'])) for t in ('broad','narrow')]==[(8,10),(2,4)]
    for code in ('both','positive','either'):
        assert any(row['losses'] for row in out('reversal')[code]['groups'].values())
    return dict(nonterminal=events,choice_ceiling=len(paths['boundaries']),choices={k:total(x) for k,x in choice.items()})


def verify():
    arms=['KOTL','KOTCL',ARM]
    record=dict(baseline=baseline(),selected=ARM,retained={arm:retained(arm) for arm in arms},
                gates={arm:audit(arm,v.c.info(v.variant(arm))['sha256']) for arm in arms},
                safeguards=safeguards(),exposures=exposures())
    record['evidence']={str(p.relative_to(v.HERE)):sha256(p.read_bytes()).hexdigest()
                        for p in v.HERE.rglob('*') if p.suffix in ('.py','.json') and p.name!='verified.json'}
    return record


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
