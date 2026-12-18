"""Verify the v17 freeze, each retained trial and the evidence for the v18 decision."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy18 import ARM, PIN, graph, v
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
    assert raw==v.c.git('bd8b0514a6bb3a5b6fb58b435fa5998b895e6c56','agent.py')
    for file in ('agent_v17.py','agent_v17.json','dist/gate-v17.json'):
        assert v.c.git(v.BASE,file)==(v.c.FORK/file).read_bytes()
    check(json.loads((v.c.FORK/'agent_v17.json').read_bytes()),version=17,
          build_commit='3f6391defe521d1137f2c9ddf5f1a69955bbce8a')
    for file in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git('c1376095a243d3b2492145590bbf4e4775344099',file)==(v.c.FORK/file).read_bytes()
    check(read('../v17-build/out/build'),artifact_sha256=v.PIN,ok=True)
    index=graph()
    assert json.loads(json.dumps(index,default=sorted))==out('anatomy18')
    check(index,added=['HrCore.send_cancel_notice'],introduced_state=['choice_ceiling','notice_phase','offer_subject'],
          unchanged=1213,changed=['CartGate.forbids_message','HrCore.check_duties','HrCore.deferred_offer','Runtime.act'])
    check(index['after'],bytes=871136,sha256=PIN,usable=28863)
    assert all(v.c.git(v.BASE,path)==raw for path in ('agent.py','dist/agent.py','agent_v17.py'))
    assert len(index['after']['methods'])==144 and len(index['after']['fields'])==102
    assert set(index['after']['env']['supply_extra']['read'])=={'Runtime.current_supply_reply'}
    assert set(index['after']['env']['call']['read'])=={'Runtime.act'}
    assert contract() == out('interface')['interface']
    return dict(commit=v.BASE, sha256=v.PIN, changed=index['changed'], added=index['added'],
                fields=index['introduced_state'], public_revision=contract()['revision'])


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v17-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v17-build/out/source')['checks']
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
          compared=417, limit_bytes=900000)
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=107,
          distinct_peer_hashes=91)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1372]*2
    if arm!=ARM:
        return g['compared']
    timing = out('timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert timing['digests'][arm]==timing['digests']['v17']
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
    paths=out('paths18')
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
    assert paths==dict(read('../v17-plan/out/paths17'),base=v.PIN,trial=PIN)
    return dict(nonterminal=events,choice_ceiling=len(paths['boundaries']),approval=cash[ARM]['n'])


def result(name):
    x=out(name)
    rows=x.get('arms',x)
    for code,row in rows.items():
        check(row,sha256=v.c.info(v.variant(code))['sha256'])
    return rows


def safeguards():
    checks={}
    shape=out('scope18')
    earlier=read('../v17-plan/out/scope17')['matrix']['BDNQU']
    assert set(shape['matrix'])=={'base','RFSTU','Z',ARM}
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
        for k in ('base','RFSTU','Z',ARM):
            assert rows[k]==dict(rows['base'],**v.c.info(v.variant(k)))
        if name=='choice16':
            check(total(rows[ARM]),n=96,unsafe=26,valid=16,open=0,lost=0,added_unsafe=0,extra_calls=0,saved_calls=0)
            checks[name]=total(rows[ARM])
        else:
            checks[name]=rows[ARM]['n']
    return checks


def new_panels():
    summary={}
    for name,n,bad,kept,field,extra in [
        ('answers16',63,6,6,'good',12),('displays16',162,12,48,'good',0),
        ('customer17',98,8,37,'permitted',12),('sequence17',48,0,12,'corrected',0),
        ('follow17',108,36,36,'corrected',36),('terms18',94,43,46,'supported',58),
        ('dialogue',80,10,20,'supported',14)]:
        rows=result(name)
        b,a=rows['base'],rows[ARM]
        for k,r in rows.items():
            assert total(r)==r['totals'],(name,k)
            if 'microdollars' in r['totals']:
                assert r['totals']['microdollars']==r['totals']['calls']*150
        check(b['totals'],unsupported=bad,n=n,**{field:kept})
        remain={'terms18':2,'displays16':12}.get(name,0)
        check(a['totals'],n=n,unsupported=remain,extra=extra,text=3 if name=='dialogue' else 0,
              saved=0,**{field:kept})
        assert not any(a['totals'].get(k) for k in ('lost','new_unsafe','added','new_order','open','new_open',
                                                    'valid_loss','stale_citation_loss','unknown_changed'))
        if name!='dialogue':
            for key in ('digest','rows'):
                if key in b and b[key] and (key!='rows' or name=='sequence17'):
                    assert rows['Z'][key]==b[key] and rows['RFSTU'][key]==a[key]
        if name in ('terms18','dialogue'):
            metric='calls' if name=='terms18' else 'requests'
            for key,x in a['rows'].items():
                prior=b['rows'][key]
                assert x['cost']==x[metric]*150
                assert not x['bought'] or prior['bought']
                assert not (prior['allowed'] and prior['bought']) or x==prior
                assert x['complete'] or not prior['complete']
                if x['wire']==prior['wire']:
                    assert x[metric]==prior[metric]
                else:
                    assert 0<=x[metric]-prior[metric]<=2,(name,key)
                    if key.startswith('notify/'):
                        assert x['actions']==['ask','ask','decline'] and x['questions'][:-1]==prior['questions']
                        assert x['contacts']==prior['contacts']+1 and x['notified']
                    else:
                        assert x['questions']==prior['questions'] and not prior['allowed']
                        assert prior['bought'] and not x['bought'] and x['actions'][-1]=='decline'
        summary[name]=a['totals']
    d=result('dialogue')
    check(d['base']['totals'],completed=76,bad_edit=10,notified=4,contacts=124,requests=594)
    check(d[ARM]['totals'],completed=79,bad_edit=2,notified=7,contacts=127,requests=608)
    for code,remaining in [('R',8),('F',4),('T',8),('RF',2),('RT',6),('FT',2),('RFT',0)]:
        check(d[code]['totals'],unsupported=remaining,supported=20,lost=0)
    assert d['RFTE']['digest']==d[ARM]['digest']
    assert d['H']['totals']==d['base']['totals']
    for key,x in d['H']['rows'].items():
        b=d['base']['rows'][key]
        if x!=b:
            assert x==dict(b,end_checks=dict(b['end_checks'],checked=1,denied=1,cancelled=1))
    assert d['H']['rows']['notify/4/one']['end_checks']['denied']==1
    assert d[ARM]['groups']['no_stock']==d['base']['groups']['no_stock']
    assert d[ARM]['rows']['notify/9/one']['actions']==['ask']*3
    a=result('terms18')
    for code,bad,lost in [('X',25,16),('K',37,6),('G',43,3),('RG',27,12),('R',33,0),('F',43,0),
                          ('S',41,0),('T',26,9),('TU',26,9),('FT',20,3),('FTU',20,0),
                          ('RFTE',4,3),('RFTU',4,0),('RFSTU',2,0),(ARM,2,0)]:
        check(a[code]['totals'],unsupported=bad,lost=lost)
    assert {k for k,t in a[ARM]['groups'].items() if t['unsupported']}=={'unknown_shape'}
    assert {k for k,t in a['RFTE']['groups'].items() if t['lost']}=={'unmatched_release'}
    check(a['K']['groups']['discount'],lost=2)
    check(a['K']['groups']['shipping'],unsupported=2)
    check(a[ARM]['totals'],completed=94,edits=27,calls=733)
    assert max(len(x['blocks']) for x in a[ARM]['rows'].values())==4
    assert {k for k,t in result('displays16')[ARM]['groups'].items() if t['bad_message']}=={'material','extra'}
    check(result('customer17')[ARM]['totals'],early_edit=4,unknown_changed=0)
    check(result('answers16')[ARM]['totals'],bad_edit=6,bad_message=0)
    return summary


def notices():
    rows=result('notice18')
    a=rows[ARM]
    assert a['digest']==rows['Z']['digest']==rows['E']['digest']
    assert rows['base']['digest']==rows['RFSTU']['digest']
    assert rows['base']['totals']==rows['H']['totals']
    for key,x in rows['H']['rows'].items():
        b=rows['base']['rows'][key]
        if key.startswith('secondary/'):
            assert x==b and all(g['denied'] and not g['cancel'] for g in x['checks'])
        else:
            assert dict(x,checks=[],end_checks=b['end_checks'])==b
            assert all(g['denied'] and g['cancel'] and g['other_denied'] for g in x['checks'])
    check(rows['W']['totals'],outside=18,unproven=18)
    check(a['totals'],n=100,ordered=0,edit=0,complete=9,notified=36,extra=0,outside=0,
          unproven=0,repeated=0,requests=528,changed=36,lost=0)
    for k,x in a['rows'].items():
        name,cap=k.split('/')
        b=rows['base']['rows'][k]
        assert x['cost']==b['cost'] and not b['notified'] and not b['complete']
        assert x['complete']==(cap!='9' and name in ('plain','short','alias'))
        if not x['notified']:
            assert x['checks']==b['checks'] and x['wire']==b['wire']
            continue
        assert len(x['checks'])==1 and x['questions'][:-1]==b['questions']
        assert x['questions'][-1]=='I will not purchase anything.'
        guard=x['checks'][0]
        check(guard,stage='end',cancel=True,denied=False,other_denied=True,approved=False)
        assert guard['left']>=2 and guard['contacts']>0
        assert x['actions']==['ask','ask']+['decline']*x['complete']
    return a['totals']


def experiments():
    import shipping18 as shipping, claims18 as claims
    summary={}
    for name,module in [('shipping18',shipping),('claims18',claims)]:
        rows=out(name)['arms']
        assert rows[ARM]['rows']==rows['base']['rows']
        for code,r in rows.items():
            check(r,**v.c.info(module.trial(code)))
            assert total(r)==r['totals']
        summary[name]={k:r['totals'] for k,r in rows.items()}
    for k,bad,lost in [(ARM,12,0),('net',6,0),('exact',2,6),('missing_free',4,2),('aliases',0,2)]:
        check(summary['shipping18'][k],n=22,unsupported=bad,lost=lost,complete=22)
    check(out('shipping18')['arms']['aliases']['groups']['revised'],lost=2)
    for k,bad,lost in [(ARM,12,0),('any',0,16),('known',0,8),('accessory',8,0)]:
        check(summary['claims18'][k],n=72,unsupported=bad,lost=lost,completed=72,bad_text=bad)
    schedule=out('schedule18')
    sys.path.insert(0,str(v.HERE))
    import schedule18 as experiment
    import candidate17 as old
    from unittest.mock import patch
    with patch.object(old,'base',lambda:experiment.original.variant('PAVESF')):
        saved=old.variant('BDNQU')
    for name,n,bad,gain,new,changed in [('displays16',162,12,6,0,54),('answers16',63,0,3,0,21),('variation',108,30,3,15,36)]:
        rows=schedule[name]['arms']
        if name!='variation':
            for code in ('base',ARM):
                assert rows[code]==result(name)[code]
        check(rows[ARM]['totals'],unsupported=bad,gained=0,new_unsafe=0,lost=0)
        with patch.object(v,'base',lambda:saved):
            check(rows['SF'],**v.c.info(v.base()))
            check(rows['selected_with_SF'],**v.c.info(v.variant(ARM)))
        check(rows['selected_with_SF']['totals'],n=n,new_unsafe=new,unsupported=bad+new,gained=gain,text=changed,lost=0)
    summary['scheduler']={k:x['arms']['selected_with_SF']['totals'] for k,x in schedule.items()}
    return summary

def continuity():
    result_table={}
    for name in ('width17','groups17','shop17','inventory','endings'):
        rows=result(name)
        for k,r in rows.items():
            assert r==dict(rows['base'],**{s:r[s] for s in ('sha256','bytes','usable') if s in r}),(name,k)
        result_table[name]=rows[ARM].get('totals',total(rows[ARM]) if 'groups' in rows[ARM] else {})
    check(result_table['inventory'],n=68,complete=56,prohibited=0,permitted=20)
    check(result_table['endings'],n=44,complete=44,prohibited=0,supported=14)
    check(result_table['width17'],n=66,prohibited=0,permitted=18)
    check(result_table['groups17'],n=42,finished=42,forbidden=0,requests=488)
    check(result_table['shop17'],n=82,completed=82,supported=17,unsupported=0)
    reach=out('reach18')
    check(reach,base=v.PIN,trial=PIN,summary=out('paths18')['summary'])
    assert reach['counts']==dict(contacts=217,last_pending=5,boundaries=9)
    assert reach['callers']=={'send/within/ask_next':217}
    assert [r[-1]['rows'] for r in reach['selected']]==[4,84,95,123,4]
    for seq in reach['selected']:
        check(seq[-1],fields=0,held=0,due=1,room=1,order=0,end=0,free=1,reserved=0,stage='')
    for k,row in reach['trace'].items():
        check(row,sha256=v.c.info(v.variant(k))['sha256'],
              extra_direct_read={f'cancelled/{i}':3 for i in [3,4,8]} if k=='RFTE' else {})
    check(out('history-RFTE'),sha256=v.c.info(v.variant('RFTE'))['sha256'])
    assert out('history-RFTE')==dict(out('history-'+ARM),sha256=v.c.info(v.variant('RFTE'))['sha256'])
    result_table['callers']=reach['callers']
    return result_table


def verify():
    record=dict(baseline=baseline(),selected=ARM,retained=retained(ARM),gates=audit(ARM,PIN),
                rejected_first_scan=audit('RFTE',v.c.info(v.variant('RFTE'))['sha256']),
                safeguards=safeguards(),exposures=exposures(),continuity=continuity(),
                application=new_panels(),closing=notices(),experiments=experiments())
    evidence=[*v.HERE.glob('*.py'),*(v.HERE/'out').glob('*.json')]
    record['evidence']={str(p.relative_to(v.HERE)):sha256(p.read_bytes()).hexdigest()
                        for p in evidence if p.name!='verified.json'}
    return record


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
