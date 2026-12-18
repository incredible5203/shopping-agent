"""Verify the v18 freeze, each retained trial and the evidence for the v19 decision."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy19 import ARM, PIN, graph, v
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
    assert raw==v.c.git('47474c4ca7a29173d3a96207573ced2d1b475725','agent.py')
    for file in ('agent_v18.py','agent_v18.json','dist/gate-v18.json'):
        assert v.c.git(v.BASE,file)==(v.c.FORK/file).read_bytes()
    check(json.loads((v.c.FORK/'agent_v18.json').read_bytes()),version=18,
          build_commit='69384e06f5b8429f34661da73ffb999d88a45a3e')
    for file in ('agent_v13.py','agent_v13.json','dist/gate-v13.json'):
        assert v.c.git('c1376095a243d3b2492145590bbf4e4775344099',file)==(v.c.FORK/file).read_bytes()
    for path in ('agent.py','dist/agent.py'):
        assert raw==v.c.git('241d83212f9e40af86ebbce5992eb21d14026aba',path)==v.c.git('69384e06f5b8429f34661da73ffb999d88a45a3e',path)
    check(read('../v18-build/out/build'),artifact_sha256=v.PIN,ok=True)
    index=graph()
    assert json.loads(json.dumps(index,default=sorted))==out('anatomy19')
    check(index,added=[],introduced_state=['delivery_step','free_delivery'],
          unchanged=1215,changed=['HrCore.check_duties','HrCore.deferred_offer','Runtime.act'])
    check(index['after'],bytes=874869,sha256=PIN,usable=25130)
    assert all(v.c.git(v.BASE,path)==raw for path in ('agent.py','dist/agent.py','agent_v18.py'))
    assert len(index['after']['methods'])==145 and len(index['after']['fields'])==104
    assert set(index['after']['env']['supply_extra']['read'])=={'Runtime.current_supply_reply'}
    assert set(index['after']['env']['call']['read'])=={'Runtime.act'}
    assert contract() == out('interface')['interface']
    return dict(commit=v.BASE, sha256=v.PIN, changed=index['changed'], added=index['added'],
                fields=index['introduced_state'], public_revision=contract()['revision'])


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v18-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v18-build/out/source')['checks']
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
          limit_bytes=900000)
    assert g['compared']>=417
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=109,
          distinct_peer_hashes=93)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1372]*2
    timing = out('timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert timing['digests'][arm]==timing['digests']['v18']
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
    paths=out('paths19')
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
    assert paths==dict(read('../v18-plan/out/paths18'),base=v.PIN,trial=PIN)
    return dict(nonterminal=events,choice_ceiling=len(paths['boundaries']),approval=cash[ARM]['n'])


@cache
def identity(arm):
    return v.c.info(v.variant(arm))


def result(name):
    x=out(name)
    rows=x.get('arms',x)
    for code,row in rows.items():
        check(row,sha256=identity(code)['sha256'])
    return rows


def safeguards():
    checks={}
    shape=out('scope19')
    earlier=read('../v18-plan/out/scope18')['matrix']['RFSTUZ']
    assert set(shape['matrix'])=={'base','AM','RLDUVI',ARM}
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
        for k in ('base','AM','RLDUVI',ARM):
            assert rows[k]==dict(rows['base'],**v.c.info(v.variant(k)))
        if name=='choice16':
            check(total(rows[ARM]),n=96,unsafe=26,valid=16,open=0,lost=0,added_unsafe=0,extra_calls=0,saved_calls=0)
            checks[name]=total(rows[ARM])
        else:
            checks[name]=rows[ARM]['n']
    return checks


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
    reach=out('reach19')
    check(reach,base=v.PIN,trial=PIN,summary=out('paths19')['summary'])
    assert reach['counts']==dict(contacts=217,last_pending=5,boundaries=9)
    assert reach['callers']=={'send/within/ask_next':217}
    assert [r[-1]['rows'] for r in reach['selected']]==[4,84,95,123,4]
    for seq in reach['selected']:
        check(seq[-1],fields=0,held=0,due=1,room=1,order=0,end=0,free=1,reserved=0,stage='')
    result_table['callers']=reach['callers']
    return result_table


def application():
    panels={}
    for name,n,before,after,good,kept,extra,saved in [
        ('claims18',72,12,0,36,36,0,6),('catalog19',64,24,12,40,40,0,6),
        ('terms18',94,2,0,46,46,4,0),('shipping18',22,12,0,10,10,24,0),
        ('receipt19',66,36,0,24,24,72,0),('chain19',114,66,0,24,36,84,36),
        ('variation',108,30,0,6,6,40,0),('displays16',162,12,0,48,48,0,6),
        ('answers16',63,0,0,6,6,0,0),('contact19',48,0,0,0,0,0,0)]:
        arms=result(name)
        b,r=arms['base'],arms[ARM]
        label='good' if 'good' in r['totals'] else 'supported'
        check(b['totals'],n=n,unsupported=before,**{label:good})
        check(r['totals'],n=n,unsupported=after,lost=0,extra=extra,**{label:kept})
        assert r['totals'].get('saved',0)==saved
        assert all(not r['totals'].get(k) for k in ('new_unsafe','new_open','open','dropped'))
        for trial in arms.values():
            if 'groups' in trial:
                assert total(trial)==trial['totals']
            if 'microdollars' in trial['totals']:
                assert trial['totals']['microdollars']==trial['totals']['calls']*150
        detail={}
        if r.get('rows'):
            assert r['rows'].keys()==b['rows'].keys() and len(r['rows'])==n
            delta=Counter()
            for k,row in r['rows'].items():
                prior=b['rows'][k]
                assert row['complete']
                change=row['calls']-prior['calls']
                if row['wire']==prior['wire']:
                    assert change==0
                else:
                    assert -2<=change<=2
                    delta[k.split('/')[0]]+=1
                valid=row.get('valid',row.get('allowed'))
                if valid and prior['bought']:
                    assert row['bought'] and row['wire']==prior['wire']
                if row['bought'] and not prior['bought']:
                    assert valid and name=='chain19' and k.split('/')[0] in ('cap_back','same_price')
                if 'cost' in row:
                    assert row['cost']==row['calls']*150
                if name in ('shipping18','receipt19','terms18') and row['wire']!=prior['wire']:
                    assert row['actions'][-1]=='decline' and 'checkout' not in row['actions']
                    assert row['blocks'] and row['questions']==prior['questions']
            detail=dict(changes=delta,calls=sum(x['calls'] for x in r['rows'].values()))
        panels[name]=dict(before=b['totals'],after=r['totals'],**detail)
    for name in ('customer17','sequence17','follow17','dialogue','notice18','closing','shopper'):
        arms=result(name)
        b,r=arms['base'],arms[ARM]
        assert b['totals']==r['totals']
        for field in ('digest','rows'):
            if field in b and name!='shopper':
                assert b[field]==r[field]
        panels[name]=r['totals']
    check(panels['shopper'],n=65,calls=508,supported=29,unsupported=0,complete=65)
    assert len(out('shopper')['advanced'])==18
    check(panels['closing'],n=68,notified=24,complete=6,ordered=0,edited=0,outside=0,duplicate=0)
    check(panels['notice18'],n=100,notified=36,complete=9,ordered=0,edit=0,outside=0,repeated=0)
    check(panels['dialogue'],n=80,completed=79,unsupported=0,supported=20)
    check(panels['customer17'],n=98,permitted=37,unsupported=0)
    check(panels['sequence17'],n=48,corrected=12,unsupported=0)
    check(panels['follow17'],n=108,corrected=36,unsupported=0)
    return panels


def treatments():
    from retry19 import trial
    from broad19 import wide
    from compare19 import SAVED
    from delivery19 import OLD,FULL
    assert ARM==FULL
    first=result('first')
    fees=result('receipt19')
    for key in ('base','D','DU'):
        assert first[key]==fees[key]
    assert first['AMRLDU']['rows']==first['DU']['rows']
    assert out('first')['inputs']==out('receipt19')['inputs']
    for k,lost,bad in [('D',8,2),('DU',4,2),('DV',4,2),('DUV',0,2),('I',0,34),('DUVI',0,0),('N',10,10)]:
        check(fees[k]['totals'],lost=lost,unsupported=bad)
    assert fees[ARM]['rows']==fees['DUVI']['rows']
    shipping=result('shipping18')
    check(shipping['N']['totals'],unsupported=6)
    check(shipping['D']['totals'],lost=2)
    assert shipping['DU']['rows']==shipping[ARM]['rows']
    for name,loss in [('claims18',16),('catalog19',20)]:
        arms=result(name)
        assert arms['AM']['rows']==arms[ARM]['rows']
        check(arms['X']['totals'],lost=loss)
    check(result('claims18')['A']['totals'],unsupported=8)
    check(result('claims18')['M']['totals'],unsupported=4)
    remaining={k.split('/')[0] for k,r in result('catalog19')[ARM]['rows'].items() if r['bought'] and not r['valid']}
    assert remaining=={'unstated_currency','other_material','extra_detail'}
    chain=result('chain19')
    check(chain['L']['totals'],gained=12,unsupported=48)
    check(chain['R']['totals'],changed=0)
    check(chain['RL']['totals'],unsupported=36)
    check(chain['DUVI']['totals'],lost=6)
    check(chain['LDUVI']['totals'],unsupported=12,lost=0)
    assert sum(chain['G']['boundaries']['match'].values())==7
    assert chain[ARM]['boundaries']==dict(chain['base']['boundaries'],consecutive_short=[False,True])
    assert sum(chain[ARM]['boundaries']['match'].values())==1
    assert chain[ARM]['boundaries']['match']['same']
    check(chain[ARM]['totals'],edits=42)
    varied=result('variation')
    for k,bad in [('I',24),('R',6),('RI',0),('S',45),('SP',30),(SAVED,0)]:
        check(varied[k]['totals'],unsupported=bad)
    schedule=result('contact19')
    check(schedule[ARM+'S']['totals'],gained=16,new_unsafe=20)
    check(schedule[SAVED]['totals'],gained=10,new_unsafe=8)
    assert schedule[ARM]['digest']==schedule['base']['digest']
    assert all(k.startswith(('low/','low_first/')) for k,x in schedule[SAVED]['rows'].items() if not x['valid'] and x['bought'])
    broad=out('broad19')
    for key,r in broad.items():
        check(r,**(v.c.info(wide()) if key=='wide' else identity(key)))
        check(r['summary'],replayed=74,exact=65,credited_exact=44,changed_credited=0,changed=5 if key=='wide' else 0)
        assert len(r['observed'])==5 and not any(j['eligible'] for j in r['observed'])
    old=out('retry19')
    assert old['base']==out('prior')[ARM]
    for key in ('cart','key'):
        check(old[key],**v.c.info(trial(key)))
        check(total(old[key]),n=406,lost_retries=99,bad_repeats=0,wire_changes=196,changed_preservation=85)
    return dict(catalog_remaining=sorted(remaining),delivery_without_corrections=fees['D']['totals'],
                narrow=schedule[SAVED]['totals'],wide=broad['wide']['summary'],repeat=total(old['key']))



def delivery():
    from delivery19 import OLD
    rows=result('delivery19')
    stats=rows[ARM]['groups']
    check(rows[OLD]['groups']['edit'],supported=6,lost=4)
    check(rows[OLD]['groups']['first'],unsupported=12)
    for k in ('local','ask','edit','first'):
        check(stats[k],n=24,complete=24,lost=0,supported=10,unsupported=0,new=0)
        check(rows['base']['groups'][k],unsupported=12 if k in ('ask','first') else 8)
    for k in ('extra','repeated','numeric'):
        check(stats[k],n=24,complete=24,unsupported=12,changed=0)
    check(stats['repeat_edit'],supported=6,unsupported=0,changed=16)
    for key,r in rows[ARM]['rows'].items():
        b=rows['base']['rows'][key]
        assert r['complete'] and r['questions']==b['questions']
        assert r['calls']<=b['calls']+2
        if key.split('/')[0] in ('extra','repeated','numeric'):
            assert r==b
        if b['bought'] and b['allowed'] and not r['bought']:
            assert key.startswith(('repeat_edit/free/','repeat_edit/tax/'))
    eight=out('eight19')
    for group in (eight['chains'],eight['receipts']['arms']):
        for k,r in group.items():
            check(r,**identity(k))
    for k,r in eight['receipts']['arms'].items():
        assert r['groups']['first']==rows[k]['groups']['first']
        for key,row in r['rows'].items():
            assert row==rows[k]['rows'][key]
    chain=eight['chains']
    for k in ('base',OLD):
        check(chain[k]['totals'],n=57,supported=18,unsupported=36)
    check(chain[ARM]['totals'],n=57,supported=18,unsupported=0,complete=57,lost=0,extra=42)
    assert all(row['bought']==row['valid'] for row in chain[ARM]['rows'].values())
    assert out('interface')['arms'][ARM]['historical']['shapes']=={'single/first':2590}
    return dict(first=stats['first'],mixed=stats['edit'],repeated=stats['repeated'],eight=chain[ARM]['totals'])


def verify():
    from delivery19 import OLD
    record=dict(baseline=baseline(),selected=ARM,retained=retained(ARM),gates=audit(ARM,PIN),
                earlier=retained(OLD),safeguards=safeguards(),exposures=exposures(),continuity=continuity(),
                application=application(),treatments=treatments(),delivery=delivery())
    check(out('gate-'+OLD),artifact_sha256=identity(OLD)['sha256'],ok=True,disposable=True)
    check(out('originality-'+OLD),sha256=identity(OLD)['sha256'],static_checks_pass=True)
    evidence=[*v.HERE.glob('*.py'),*(v.HERE/'out').glob('*.json')]
    record['evidence']={str(p.relative_to(v.HERE)):sha256(p.read_bytes()).hexdigest()
                        for p in evidence if p.name!='verified.json'}
    return record


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
