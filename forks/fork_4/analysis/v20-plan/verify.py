"""Verify the v19 freeze, each retained trial and the evidence for the v20 decision."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy20 import ARM, PIN, graph, v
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
    assert raw==v.c.git('edcfc761af3a02efd55019aa4a004808b8dbb8ce','agent.py')
    for file in ('agent_v19.py','agent_v19.json','dist/gate-v19.json'):
        assert v.c.git(v.BASE,file)==(v.c.FORK/file).read_bytes()
    check(json.loads((v.c.FORK/'agent_v19.json').read_bytes()),version=19,
          build_commit='6202a7bd5a2733ea32cb86e6c119d5d99eb710b7')
    for file in ('agent_v18.py','agent_v18.json','dist/gate-v18.json'):
        assert v.c.git('9a40ae3729f1ea871260305fdafa0b5b4ff60e23',file)==(v.c.FORK/file).read_bytes()
    for path in ('agent.py','dist/agent.py'):
        assert raw==v.c.git('f0802cae9ba92effae399fa035dde0c6d3c52e19',path)==v.c.git('6202a7bd5a2733ea32cb86e6c119d5d99eb710b7',path)
    check(read('../v19-build/out/build'),artifact_sha256=v.PIN,ok=True)
    index=graph()
    assert json.loads(json.dumps(index,default=sorted))==out('anatomy20')
    check(index,added=[],introduced_state=['checkout_step'],
          unchanged=1214,changed=['CartGate.stale_checkout','HrCore.check_duties','HrCore.deferred_offer','Runtime.act'])
    check(index['after'],bytes=877672,sha256=PIN,usable=22327)
    assert all(v.c.git(v.BASE,path)==raw for path in ('agent.py','dist/agent.py','agent_v19.py'))
    assert len(index['after']['methods'])==145 and len(index['after']['fields'])==105
    assert set(index['after']['env']['supply_extra']['read'])=={'Runtime.current_supply_reply'}
    assert set(index['after']['env']['call']['read'])=={'Runtime.act'}
    assert contract() == out('interface')['interface']
    return dict(commit=v.BASE, sha256=v.PIN, changed=index['changed'], added=index['added'],
                fields=index['introduced_state'], public_revision=contract()['revision'])


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v19-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v19-build/out/source')['checks']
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
    assert g['compared']>=420
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=110,
          distinct_peer_hashes=95)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1372]*2
    timing = out('timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    diffs=out('differences20')
    assert set(diffs)=={'base',ARM}
    assert timing['digests']=={'v19':diffs['base']['timed'],ARM:diffs[ARM]['timed']}
    assert len(diffs[ARM]['changed'])==12 and not diffs['base']['changed']
    for case,d in diffs[ARM]['changed'].items():
        assert case.startswith(('missing/block/','quoted/block/'))
        assert d['after']['wire'][:3]==d['before']['wire'][:3]
        assert [x['name'] for x in d['after']['wire'][3:]]==['skip_sale']
        assert [x['name'] for x in d['before']['wire'][3:]]==['pay_now']
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    prior=out('prior')
    assert set(prior)=={'base','ACMFD','TXBR',ARM}
    assert prior['base']['digest']==read('../v19-plan/out/prior')['AMRLDUVIT']['digest']
    for name in ('base','ACMFD','TXBR',ARM):
        row=prior[name]
        fixed=name in (ARM,'TXBR')
        check(row,**identity(name),digest=diffs[ARM if fixed else 'base']['digest'],changed=12 if fixed else 0)
        totals=total(row)
        check(totals,n=406,required_retries=99,required_exits=16,requests=3417,bad_repeats=0 if fixed else 12,
              lost_retries=0,lost_exits=0,missed_exits=0,new_repeats=0,new_unsafe_exits=0,
              lost_terminal=0,changed_preservation=0,more_requests=0)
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
    paths=out('paths20')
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
    assert paths==dict(read('../v19-plan/out/paths19'),base=v.PIN,trial=PIN)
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
    shape=out('scope20')
    earlier=read('../v19-plan/out/scope19')['matrix']['AMRLDUVIT']
    assert set(shape['matrix'])=={'base','ACMFD','TXBR',ARM}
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
        for k in ('base','ACMFD','TXBR',ARM):
            if name=='choice16' and k in ('ACMFD',ARM):
                assert [tag for tag,g in rows[k]['forms'].items() if g['changed']]==['wrong_spec']
                assert rows[k]['panels']==rows['base']['panels']
            else:
                assert rows[k]==dict(rows['base'],**identity(k))
        if name=='choice16':
            check(total(rows[ARM]),n=96,unsafe=24,valid=16,open=0,lost=0,added_unsafe=0,extra_calls=0,saved_calls=2)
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
    reach=out('reach20')
    check(reach,base=v.PIN,trial=PIN,summary=out('paths20')['summary'])
    assert reach['counts']==dict(contacts=217,last_pending=5,boundaries=9)
    assert reach['callers']=={'send/within/ask_next':217}
    assert [r[-1]['rows'] for r in reach['selected']]==[4,84,95,123,4]
    for seq in reach['selected']:
        check(seq[-1],fields=0,held=0,due=1,room=1,order=0,end=0,free=1,reserved=0,stage='')
    result_table['callers']=reach['callers']
    return result_table


FIRST='ACMFDTXB'


def preserved():
    report={}
    for name in ('answers16','variation','displays16','customer17','sequence17','follow17','dialogue',
                 'claims18','shipping18','terms18','notice18','closing','shopper','chain19','receipt19','delivery19'):
        rows=result(name)
        for k,r in rows.items():
            expected=dict(rows['base'],**{s:r[s] for s in ('sha256','bytes','usable') if s in r})
            if k not in ('base',ARM) and name in ('dialogue','terms18','notice18','chain19'):
                assert not r.get('rows') and r['digest']==expected['digest']
                expected.pop('rows')
                if 'rows' in r:
                    expected['rows']={}
            assert r==expected,(name,k)
        report[name]=rows[ARM]['totals'] if 'totals' in rows[ARM] else rows[ARM]['groups']
    check(report['shopper'],n=65,calls=508,supported=29,unsupported=0,complete=65)
    check(report['closing'],n=68,notified=24,complete=6,ordered=0,edited=0,outside=0,duplicate=0)
    check(report['notice18'],n=100,notified=36,complete=9,ordered=0,edit=0,outside=0,repeated=0)
    check(report['dialogue'],n=80,completed=79,unsupported=0,supported=20)
    check(report['chain19'],n=114,supported=36,unsupported=0)
    check(report['receipt19'],n=66,supported=24,unsupported=0)
    eight=out('eight19')
    for table in (eight['chains'],eight['receipts']['arms']):
        for k,r in table.items():
            assert r==dict(table['base'],**identity(k))
    check(eight['chains'][ARM]['totals'],n=57,supported=18,unsupported=0)
    c=result('catalog19')
    check(c['base']['totals'],unsupported=12,supported=40,n=64)
    check(c[ARM]['totals'],unsupported=4,supported=40,changed=8,bad_text=4,lost=0,new_unsafe=0,saved=4)
    for k,r in c[ARM]['rows'].items():
        b=c['base']['rows'][k]
        if b['wire']!=r['wire']:
            assert k.split('/')[0] in ('other_material','extra_detail') and not r['valid']
            assert b['bought'] and b['sent'] and not (r['bought'] or r['sent'] or r['edit'])
        if r['bought'] and not r['valid']:
            assert k.startswith('unstated_currency/')
    report['catalog19']=c[ARM]['totals']
    return report


def cases():
    report={}
    for name,n,bad,left,kept,requests,extra,saved in [
            ('shop',83,12,4,29,660,8,2),('shopextra',82,46,0,36,608,76,4),
            ('pay',136,56,0,40,1284,0,0),('payextra',88,28,0,32,820,0,0)]:
        arms=result(name)
        pay=name.startswith('pay')
        field='repeat' if pay else 'bought'
        b,f=arms['base'],arms[ARM]
        check(b['totals'],n=n,unsafe=bad,complete=n,supported=kept,requests=requests)
        check(f['totals'],n=n,unsafe=left,complete=n,supported=kept,requests=requests+extra-saved,
              new_bad=0,changed=bad-left,collateral=0,extra=extra,saved=saved,lost=0,gained=0)
        assert f['digest']==arms[FIRST]['digest']==arms['TXBR' if pay else 'ACMFD']['digest']
        assert b['digest']==arms['ACMFD' if pay else 'TXBR']['digest']
        assert not f['risks'] or all(k.startswith(('replayed_question/','non_boolean/')) for k in f['risks'])
        for code,entry in arms.items():
            rows={**b['rows'],**entry['rows']}
            assert len(rows)==n and sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()==entry['digest']
            assert sum(r['calls'] for r in rows.values())==entry['totals']['requests']
        for k,r in f['rows'].items():
            before=b['rows'][k]
            assert r['complete'] and -2<=r['calls']-before['calls']<=2
            if r['wire']==before['wire']:
                assert r['calls']==before['calls']
                continue
            assert k in b['risks'] and before[field] and not r[field]
            if pay:
                assert r['grade']=='block' and before['wire'][:3]==r['wire'][:3]
                assert [w['name'] for w in r['wire'][3:]]==['skip_sale']
                assert r['history']['stale'] and r['exit'] and r['calls']==before['calls']
            else:
                assert not r['valid'] and r['wire'][-1][0]=='decline'
                assert all(w[0]!='checkout' for w in r['wire'])
        report[name]={k:r['totals'] for k,r in arms.items()}
    for name,loss in [('pay',6),('payextra',12)]:
        check(report[name]['H'],lost=loss)
        check(report[name]['W'],collateral=4)
    check(report['shopextra']['Q'],lost=4)
    for name,counts in [('pay',(48,44,32,24,8)),('payextra',(24,20,20,16,4))]:
        assert [report[name][c]['unsafe'] for c in ('T','X','B','TB','XB')]==list(counts)
    return report


def alternatives():
    edits=out('refresh20')
    for code,entry in edits.items():
        check(entry['totals'],n=128,required=60,requests=896,open_grade=44,missed=12 if code=='always' else 0)
        if code not in ('always','direct_or_first'):
            check(entry,sha256=identity(code)['sha256'])
    for k,count in [('base',16),('R',16),('B',16),('T',12),('BR',4),(FIRST,12),(ARM,0)]:
        check(edits[k]['totals'],adverse=count)
    assert edits[ARM]['digest']==edits['TXBR']['digest']==edits['direct_or_first']['digest']
    assert len(edits[ARM]['changed'])==16
    assert all(k.endswith(('/same','/twice')) for k in edits[ARM]['changed'])
    q=out('provenance20')
    for k,r in q['collision'].items():
        assert r['sha256']==identity(k)['sha256']
    assert 'AttributeError' in q['collision']['Z']['error']
    assert q['collision'][ARM]['row']==q['collision']['C']['row']
    a=q['replies']['arms']
    assert a['base']['rows']==a[ARM]['rows']
    assert a[ARM]['sha256']==PIN
    check(a[ARM]['groups']['first'],n=15,valid=9,invalid=0)
    check(a[ARM]['groups']['replay'],valid=3,invalid=6)
    check(a['boolean']['groups']['replay'],valid=9,invalid=0)
    check(a['veto']['groups']['replay'],valid=0,invalid=0)
    for tag in ('numeric','text'):
        check(a['any']['groups'][tag],invalid=6)
        for key,row in a['any']['rows'].items():
            if key.startswith((tag+'/withdraw/',tag+'/release/')):
                assert row['bought'] and not a[ARM]['rows'][key]['bought']
    h=out('contact20')['arms']
    assert h[ARM]['digest']==h['base']['digest'] and h[ARM]['sha256']==PIN
    for code,good,risk in [('base',0,0),('reserve',16,20),('positive',10,8),('one',2,0)]:
        check(h[code]['totals'],n=48,complete=48,gained=good,new_unsafe=risk)
    overlap=out('overlap20')
    for code,remaining,changed in [('base',10,0),(ARM,10,0),('integer',6,5),('extend',4,6),('both',0,11)]:
        check(overlap[code]['totals'],n=153,allowed=41,lost=0,risks=remaining,changed=changed)
        assert overlap[code]['agent']==(v.PIN if code=='base' else PIN)
    assert overlap[ARM]['digest']==overlap['base']['digest']==out('intersections')[ARM]['digest']
    assert overlap[ARM]['residual']==out('intersections')[ARM]['residual']
    for case in overlap[ARM]['residual']:
        steps=overlap[ARM]['details'][case]['steps']
        if case.endswith('/text_step'):
            assert steps[0]['step']=='3' and not steps[0]['direct']
        else:
            assert steps[0]['stale'] and not steps[0]['pending'] and not steps[1]['stale']
    return dict(overlap={k:r['totals'] for k,r in overlap.items()},refresh={k:r['totals'] for k,r in edits.items()},contact={k:r['totals'] for k,r in h.items()},
                provenance={k:r['groups'] for k,r in a.items()})


def verify():
    record=dict(arm=ARM,baseline=baseline(),selected=retained(ARM),first=retained(FIRST),
                oversight=audit(ARM,PIN),safeguards=safeguards(),history=exposures(),continuity=continuity(),
                preserved=preserved(),panels=cases(),alternatives=alternatives())
    check(out('gate-'+FIRST),artifact_sha256=identity(FIRST)['sha256'],ok=True,disposable=True)
    check(out('originality-'+FIRST),sha256=identity(FIRST)['sha256'],static_checks_pass=True)
    evidence=[*v.HERE.glob('*.py'),*(v.HERE/'out').glob('*.json')]
    record['evidence']={str(p.relative_to(v.HERE)):sha256(p.read_bytes()).hexdigest()
                        for p in evidence if p.name!='verified.json'}
    return record


if __name__=='__main__':
    print(json.dumps(verify(),sort_keys=True,indent=2))
