"""Verify the v15 build, each retained trial and the evidence for the v16 decision."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy16 import ARM, PIN, graph, v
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
    assert raw==v.c.git('5f22697e23613b099e8353124011fcc910d16be5','agent.py')
    for file in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git('c1376095a243d3b2492145590bbf4e4775344099',file)==(v.c.FORK/file).read_bytes()
    check(read('../v15-build/out/build'),artifact_sha256=v.PIN,ok=True)
    index=graph()
    assert json.loads(json.dumps(index,default=sorted))==out('anatomy16')
    check(index,added=['HrCore.display_row','Runtime.current_supply_reply','Runtime.plain_store',
                      'Runtime.replacement_required','Runtime.same_listing'],introduced_state=['supply_hold'],
          unchanged=1209,changed=['HrCore.check_duties','Runtime.act'])
    assert contract() == out('interface')['interface']
    return dict(commit=v.BASE, sha256=v.PIN, changed=index['changed'], added=index['added'],
                fields=index['introduced_state'], public_revision=contract()['revision'])


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v15-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v15-build/out/source')['checks']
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
          compared=413, limit_bytes=900000)
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=103,
          distinct_peer_hashes=87)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[dict(PAR=1368,PAVD=1369,PAVE=1370)[arm]]*2
    if arm!=ARM:
        return g['compared']
    timing = out('timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert timing['digests'][arm]==timing['digests']['v15']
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


def exposures():
    paths=out('paths16')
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
    assert paths==dict(read('../v15-plan/out/paths15'),base=v.PIN,trial=PIN)
    return dict(nonterminal=events,choice_ceiling=len(paths['boundaries']),approval=cash[ARM]['n'])


def result(name):
    x=out(name)
    rows=x.get('arms',x)
    for code,row in rows.items():
        check(row,sha256=v.c.info(v.variant(code))['sha256'])
    return rows


def safeguards():
    checks={}
    shape=out('scope16')
    earlier=read('../v15-plan/out/scope15')['matrix']['KOTUCL']
    for k,g in shape['matrix'].items():
        check(g,**v.c.info(v.variant(k)),digest=earlier['digest'],changes={})
        check(total(g),n=432,protected_changes=0,changes=0,extra_requests=0,new_payments=0)
    assert shape['clocks'][ARM]==shape['clocks']['base']
    check(shape['clocks'][ARM],n=412,negative=0,admission_changes=0)
    checks['tool_matrix']=total(shape['matrix'][ARM])
    for name,n in [('closure15',578),('reserve15',226)]:
        expected=read('../v15-plan/out/'+name)['arms']['KOTUCL']['digest']
        for k,r in out('payment')[name].items():
            check(r,sha256=v.c.info(v.variant(k))['sha256'],digest=expected,n=n)
        checks[name]=n
    for name in ('choices','challenge','shortages'):
        old=read('../v15-build/out/'+name)
        assert out(name)['lock']==old['lock']
        rows=result(name)
        for k,x in rows.items():
            if name=='challenge':
                check(x,digest=old['arms']['source']['digest'],n=153)
            elif name=='shortages':
                assert x['digest']==old['arms']['source']['digest']
                assert x['groups']==rows['base']['groups']
                assert x['initial']==[-5,0,10]
                check(total(x['aligned']),n=16,supported_recovery=8,missed=0,requests=16,
                      unsupported_repeat=0 if k in ('E',ARM) else 8)
                checks['aligned_stock']=total(rows[ARM]['aligned'])
            else:
                changes=k in ('AV','PAV',ARM)
                check(total(x),n=42,complete=42,valid_orders=9,missed=9,
                      unsupported_orders=9 if changes else 12,requests=354 if changes else 357)
                assert [g for g,vv in x['groups'].items() if vv!=rows['base']['groups'][g]]==(
                    ['misstated_stock'] if changes else [])
        checks[name]=153 if name=='challenge' else total(rows[ARM])
    return checks


def preview():
    trial=result('choice16')
    for k,n in [('base',32),('PV',30),('AV',28),('E',32),('PAV',26),(ARM,26)]:
        t=trial[k]
        check(total(t),n=96,unsafe=n,valid=16,open=0,lost=0,added_unsafe=0,extra_calls=0,saved_calls=32-n)
        assert t['panels']==trial['base']['panels']
    assert trial['PAC']['digest']==trial['PA']['digest']==trial[ARM]['digest']
    check(total(trial['S']), gained=8,added_unsafe=16)
    check(total(trial['SF']),gained=4,added_unsafe=0)
    for mode in ('S','SF'):
        check(trial[mode]['replay']['summary'],changed_credited=0,changed_failing_prefixes=0)
    main=result('displays16')
    for code,x in main.items():
        assert x['totals']==total(x)
    for k,n in [('base',54),('PV',42),('AV',36),('E',54),('PAV',24),(ARM,24)]:
        check(total(main[k]),n=162,good=48,unsupported=n,lost=0,extra=0,open=0,new_unsafe=0,
              changed=54-n,text=54-n,wire=54-n)
    check(total(main['S']),gained=24,new_unsafe=27)
    check(total(main['SF']),gained=6,new_unsafe=6)
    check(total(main['PAVJDSF']),gained=6,new_unsafe=0,extra=20)
    check(total(main['VJ']),changed=4,extra=6)
    answers=result('answers16')
    assert answers[ARM]['digest']==answers['base']['digest']
    check(total(answers[ARM]),n=63,good=6,unsupported=30)
    check(total(answers['PAVEJSF']),n=63,gained=3,new_unsafe=15)
    return dict(earlier=total(trial[ARM]),new=total(main[ARM]),answers=total(answers[ARM]))


def supply():
    trial=result('stock16')
    for k,x in trial.items():
        assert x['totals']==total(x)
        check(total(x),n=105,calls=95,microdollars=9500)
    check(total(trial['base']),forbidden=8,supported=39)
    check(total(trial['T']),lost=20)
    check(total(trial['R']),lost=8)
    check(total(trial['D']),lost=0,unresolved_change=8)
    for k in ('E',ARM):
        check(total(trial[k]),forbidden=0,supported=39,lost=0,new_open=8,changed=8,unresolved_change=0)
        check(trial[k],prior_loss=[],prior_gain=['delayed1','delayed2'])
        assert len(trial[k]['prior'])==22
    assert trial['base']['prior']==read('../v15-plan/out/supply')['base']['rows']
    assert trial['E']['digest']==trial[ARM]['digest']
    assert trial['PAV']['digest']==trial['base']['digest']
    return total(trial[ARM])


def entry():
    rows=result('entry16')
    before,final=rows['base']['rows'],rows[ARM]['rows']
    assert len(final)==len(before)==46
    assert len(rows['PA']['changes'])==15
    assert len(rows['PAV']['changes'])==6
    assert len(rows['E']['changes'])==3
    assert set(rows[ARM]['changes'])==set(rows['PAV']['changes']+rows['E']['changes'])
    for k,x in final.items():
        b=before[k]
        assert x['finished'] and x['microdollars']==x['calls']*150
        if k not in rows[ARM]['changes']:
            assert x==b
            continue
        assert b['bought'] and not x['bought'] and x['actions'][-1]=='decline'
        if k.startswith('stock_search'):
            assert b['actions'][:-1]==x['actions'][:-1] and x['actions'].count('checkout')==1
            assert x['payments'][0]==[4,True,True,True] and x['calls']==b['calls']+2
        else:
            assert k.startswith(('discount','availability')) and not x['sent'] and x['calls']<=b['calls']
    return dict(n=len(final),changed=len(rows[ARM]['changes']),completed=sum(x['finished'] for x in final.values()),
                extra=sum(max(0,x['calls']-before[k]['calls']) for k,x in final.items()),
                saved=sum(max(0,before[k]['calls']-x['calls']) for k,x in final.items()))


def verify():
    arms=['PAR','PAVD',ARM]
    record=dict(baseline=baseline(),selected=ARM,retained={arm:retained(arm) for arm in arms},
                gates={arm:audit(arm,v.c.info(v.variant(arm))['sha256']) for arm in arms},
                safeguards=safeguards(),exposures=exposures(),preview=preview(),stock=supply(),entry=entry())
    record['evidence']={str(p.relative_to(v.HERE)):sha256(p.read_bytes()).hexdigest()
                        for p in v.HERE.rglob('*') if p.suffix in ('.py','.json') and p.name!='verified.json'}
    return record


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
