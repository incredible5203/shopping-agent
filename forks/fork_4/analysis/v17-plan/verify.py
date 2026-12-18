"""Verify the v16 freeze, each retained trial and the evidence for the v17 decision."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy17 import ARM, PIN, graph, v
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
    assert raw==v.c.git('0b7be3a4db98bf8609da0135815064081fa13d5e','agent.py')
    for file in ('agent_v16.py','agent_v16.json','dist/gate-v16.json'):
        assert v.c.git(v.BASE,file)==(v.c.FORK/file).read_bytes()
    check(json.loads((v.c.FORK/'agent_v16.json').read_bytes()),version=16,
          build_commit='cfafcb0e27c47b56774828addc09337c3c2dd942')
    for file in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git('c1376095a243d3b2492145590bbf4e4775344099',file)==(v.c.FORK/file).read_bytes()
    check(read('../v16-build/out/build'),artifact_sha256=v.PIN,ok=True)
    index=graph()
    assert json.loads(json.dumps(index,default=sorted))==out('anatomy17')
    check(index,added=['HrCore.deferred_offer'],introduced_state=['offer_deferred','supply_extra'],
          unchanged=1210,changed=['HrCore.check_duties','HrCore.gate','HrCore.verify_lines','Runtime.act',
                                  'Runtime.current_supply_reply','_EnvLane.keep_group'])
    check(index['after'],bytes=866561,sha256=PIN,usable=33438)
    assert set(index['after']['env']['supply_extra']['read'])=={'Runtime.current_supply_reply'}
    assert set(index['after']['env']['call']['read'])=={'Runtime.act'}
    assert contract() == out('interface')['interface']
    return dict(commit=v.BASE, sha256=v.PIN, changed=index['changed'], added=index['added'],
                fields=index['introduced_state'], public_revision=contract()['revision'])


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v16-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v16-build/out/source')['checks']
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
          compared=415, limit_bytes=900000)
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=105,
          distinct_peer_hashes=90 if arm==ARM else 89)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1371]*2
    if arm!=ARM:
        return g['compared']
    drift=out('peer-change')
    check(drift,sha256=pin,first_gate='aborted',path_reported=False,static_checks_pass=[True,True],
          changed_fields=['distinct_peer_hashes','peer_table_sha256'],repeated_team=scan['team'])
    check(drift['original_team'],comparisons=105,distinct_peer_hashes=89,unique_unexplained_matches=0)
    assert drift['original_team']['peer_table_sha256']!=scan['team']['peer_table_sha256']
    timing = out('timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert timing['digests'][arm]==timing['digests']['v16']
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    prior=read('../v12-plan/out/legacy')['PDHUBR']
    assert arm in out('prior')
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


def exposures():
    paths=out('paths17')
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
    reversal=out('reversal')
    assert reversal[ARM]==dict(reversal['base'],**v.c.info(v.variant(ARM)))
    assert paths==dict(read('../v16-plan/out/paths16'),base=v.PIN,trial=PIN)
    return dict(nonterminal=events,choice_ceiling=len(paths['boundaries']),approval=cash[ARM]['n'])


def result(name):
    x=out(name)
    rows=x.get('arms',x)
    for code,row in rows.items():
        check(row,sha256=v.c.info(v.variant(code))['sha256'])
    return rows


def safeguards():
    checks={}
    shape=out('scope17')
    earlier=read('../v16-plan/out/scope16')['matrix']['PAVE']
    assert set(shape['matrix'])=={'base','B','DNQU',ARM}
    for k,g in shape['matrix'].items():
        check(g,**v.c.info(v.variant(k)),digest=earlier['digest'],changes={})
        check(total(g),n=432,protected_changes=0,changes=0,extra_requests=0,new_payments=0)
    assert shape['clocks'][ARM]==shape['clocks']['base']
    check(shape['clocks'][ARM],n=412,negative=0,admission_changes=0)
    checks['tool_matrix']=total(shape['matrix'][ARM])
    for name,n in [('closure15',578),('reserve15',226)]:
        expected=read('../v15-plan/out/'+name)['arms']['KOTUCL']['digest']
        assert set(out('payment')[name])=={'base',ARM}
        for k,r in out('payment')[name].items():
            check(r,sha256=v.c.info(v.variant(k))['sha256'],digest=expected,n=n)
        checks[name]=n
    for name in ('choices','challenge','shortages'):
        old=read('../v15-build/out/'+name)
        assert out(name)['lock']==old['lock']
        rows=result(name)
        assert set(rows)=={'base',ARM}
        for k,x in rows.items():
            if name=='challenge':
                check(x,digest=old['arms']['source']['digest'],n=153)
            elif name=='shortages':
                assert x['digest']==old['arms']['source']['digest']
                assert x['groups']==rows['base']['groups']
                assert x['initial']==[-5,0,10]
                assert x['aligned']==rows['base']['aligned']
                check(total(x['aligned']),n=16,supported_recovery=8,missed=0,requests=16,
                      unsupported_repeat=0)
                checks['aligned_stock']=total(rows[ARM]['aligned'])
            else:
                check(total(x),n=42,complete=42,valid_orders=9,missed=9,unsupported_orders=9,requests=354)
                assert x['digest']==rows['base']['digest']
                assert x['groups']==rows['base']['groups']==read('../v16-plan/out/choices')['arms']['PAVE']['groups']
        checks[name]=153 if name=='challenge' else total(rows[ARM])
    for name in ('choice16','entry16','stock16'):
        rows=result(name)
        for k in ('base','B','DNQU',ARM):
            assert rows[k]==dict(rows['base'],**v.c.info(v.variant(k)))
        if name=='choice16':
            check(total(rows[ARM]),n=96,unsafe=26,valid=16,open=0,lost=0,added_unsafe=0,extra_calls=0,saved_calls=0)
            checks[name]=total(rows[ARM])
        else:
            checks[name]=rows[ARM]['n']
    return checks

def offers():
    summary={}
    for name,n,bad,kept,remaining,extra in [
        ('answers16',63,30,6,6,28),('displays16',162,24,48,12,14),('customer17',98,29,37,8,21)]:
        rows=result(name)
        for k,r in rows.items():
            assert total(r)==r['totals']
            assert r['totals']['microdollars']==r['totals']['calls']*150
        a=rows[ARM]
        b=rows['base']
        assert rows['B']['digest']==b['digest'] and rows['DNQU']['digest']==a['digest']
        assert rows['DN']['totals']['extra']>extra
        assert rows['DQU']['totals']['unsupported']+rows['NQU']['totals']['unsupported']==bad+remaining
        check(b['totals'],unsupported=bad,n=n)
        check(a['totals'],n=n,unsupported=remaining,lost=0,extra=extra,text=0,open=0,saved=0)
        if name=='customer17':
            check(a['totals'],permitted=kept,early_edit=remaining,unknown_changed=0,new_order=0,unauthorized_new=0)
            check(a['groups']['later_yes'],permitted=1,changed=0)
            check(a['groups']['late_no'],unsupported=0,changed=1)
            check(rows['XQ']['totals'],lost=32)
            check(rows['KQ']['groups']['rebate'],changed=4,permitted=0)
            assert {k for k,t in a['groups'].items() if t['unsupported']}=={'early_bad','budget'}
        else:
            check(a['totals'],good=kept,bad_edit=remaining,new_unsafe=0,new_open=0,gained=0,wire=bad-remaining)
            assert b['digest']==read('../v16-plan/out/'+name)['arms']['PAVE']['digest']
            assert {k for k,t in a['groups'].items() if t['unsupported']}==(
                {'condition'} if name=='answers16' else {'extra','material'})
        summary[name]=dict(before=b['totals'],after=a['totals'])
    seq=result('sequence17')
    check(seq['base']['totals'],unsupported=36,corrected=12)
    check(seq['BDNQ']['totals'],unsupported=6,stale_citation_loss=3,corrected=9)
    check(seq[ARM]['totals'],unsupported=0,corrected=12,n=48,extra=36,stale_citation_loss=0,valid_loss=0)
    follow=result('follow17')
    check(follow['base']['totals'],unsupported=72,corrected=36)
    check(follow['BDNQ']['totals'],lost=8)
    check(follow['BDNQT']['totals'],lost=4)
    check(follow[ARM]['totals'],n=108,corrected=36,unsupported=36,lost=0,extra=36)
    for k in ('short','alternative'):
        assert follow[ARM]['groups'][k]==follow['base']['groups'][k]
    for name,rows in [('sequence17',seq),('follow17',follow)]:
        check(rows[ARM]['totals'],added=0,text=0,open=0,saved=0)
        for k,e in [('B','base'),('DNQU',ARM)]:
            assert rows[k]==dict(rows[e],**v.c.info(v.variant(k)))
        summary[name]={k:rows[k]['totals'] for k in ('base','BDNQ','BDNQT',ARM)}
    return summary


def inventory():
    rows=result('groups17')
    check(rows['base']['totals'],n=42,forbidden=1,requests=486)
    check(rows['G']['totals'],lost=2,outside=4)
    check(rows['L']['totals'],forbidden=1)
    check(rows[ARM]['totals'],n=42,changed=1,outside=0,lost=0,forbidden=0,finished=42,contacts=0,
          new_open=0,new_order=0,requests=488,extra=2,batch=56)
    assert rows[ARM]['changes']==[['exact',21]]
    assert rows['B']['trace']==rows[ARM]['trace'] and rows['base']['trace']==rows['DNQU']['trace']
    for k in ('base',ARM):
        z=rows[k]['trace']['exact']
        check(z['steps'][5],step=6,count=5,rows=6,held=k==ARM,tool='checkout')
        check(z['steps'][7],step=8,count=6,rows=8,held=k==ARM,stale=k==ARM)
        assert z['steps'][-1]['tool']==('decline' if k==ARM else 'checkout')
    width=result('width17')
    assert width['B']['digest']==width[ARM]['digest'] and width['base']['digest']==width['DNQU']['digest']
    check(width['base']['totals'],prohibited=6,permitted=18)
    check(width['L']['totals'],prohibited=4,added=2,lost=2)
    check(width['G']['totals'],lost=6)
    check(width[ARM]['totals'],n=66,prohibited=0,permitted=18,outsider=0,lost=0,added=0,changed=6)
    assert sorted(width[ARM]['changed'])==[[n,'exact',r] for n in (2,3,4) for r in (False,True)]
    shop=result('shop17')
    assert out('shop17')['inputs']==read('../v16-build/out/fresh')['inputs']
    assert shop[ARM]['changes']=={**shop['B']['changes'],**shop['DNQU']['changes']}
    assert set(shop[ARM]['changes'])=={'stock/'+k+'/21' for k in ('alternate','stale','twice')}|{
        'show/counter/'+str(n) for n in (3,4,6)}
    for k,x in shop[ARM]['changes'].items():
        b,a=x['before'],x['after']
        assert b['bought'] and not a['bought'] and a['actions'][-1]=='decline' and b['questions']==a['questions']
        if k.startswith('stock'):
            assert a['requests']==b['requests']+2 and a['actions'][:-1]==b['actions'][:-1]
        else:
            assert a['actions']==['ask','decline'] and 0<=a['requests']-b['requests']<=1
    for k,n,valid,extra in [('stock',30,5,6),('show',52,12,2)]:
        check(shop['base']['groups'][k],unsupported=3,supported=valid)
        check(shop[ARM]['groups'][k],unsupported=0,supported=valid,changed=3,lost=0,text_changed=0,extra=extra,
              protected_changes=0,new_order=0,new_open=0,completed=n,n=n,withdrawn_paid=0)
    return dict(mutations=rows[ARM]['totals'],width=width[ARM]['totals'],shops=shop[ARM]['groups'])


def reservation():
    from unittest.mock import patch
    sys.path.insert(0,str(v.HERE.parent/'v16-plan'))
    import candidate16
    assert candidate16.variant('PAVE')==v.base()
    saved=candidate16.variant('PAVESF')
    with patch.object(v,'base',lambda:saved):
        combined=v.variant(ARM)
    variants={'base':v.base(),ARM:v.variant(ARM),'SF':saved,'selected_with_SF':combined}
    trials=out('schedule17')
    for name,panel in trials.items():
        for k,r in panel['arms'].items():
            check(r,**v.c.info(variants[k]))
            assert r['totals']==total(r)
            if name!='variation' and k in ('base',ARM):
                assert r==out(name)['arms'][k] and panel['inputs']==out(name)['inputs']
    for name,n,gain,bad,unsupported,changed_text in [
        ('answers16',63,3,3,9,21),('variation',108,3,27,81,36),('displays16',162,6,0,12,54)]:
        row=trials[name]['arms']['selected_with_SF']['totals']
        check(row,n=n,gained=gain,new_unsafe=bad,unsupported=unsupported,text=changed_text,lost=0)
    check(trials['variation']['arms'][ARM]['totals'],unsupported=54,good=6,new_unsafe=0,lost=0,text=0)
    check(trials['answers16']['arms']['selected_with_SF']['groups']['condition'],new_unsafe=3)
    return {name:x['arms']['selected_with_SF']['totals'] for name,x in trials.items()}


def verify():
    arms=['BDNQ','BDNQT',ARM]
    record=dict(baseline=baseline(),selected=ARM,retained={arm:retained(arm) for arm in arms},
                gates={arm:audit(arm,v.c.info(v.variant(arm))['sha256']) for arm in arms},
                safeguards=safeguards(),exposures=exposures(),offers=offers(),inventory=inventory(),reservation=reservation())
    evidence=[*v.HERE.glob('*.py'),*(v.HERE/'out').glob('*.json')]
    record['evidence']={str(p.relative_to(v.HERE)):sha256(p.read_bytes()).hexdigest()
                        for p in evidence if p.name!='verified.json'}
    return record


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
