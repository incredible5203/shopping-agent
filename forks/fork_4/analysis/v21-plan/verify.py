"""Verify the v20 freeze, each retained trial and the evidence for the v21 decision."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy21 import ARM, PIN, graph, v
sys.path.insert(0,str(v.HERE.parent/'v13-plan'))
from interface13 import contract

def read(name):
    return json.loads((v.HERE/(name+'.json')).read_bytes())


def out(name):
    return read('out/'+name)


def check(row, **expected):
    for k,value in expected.items():
        assert row[k] == value, (k, row[k], value)


def retained(arm):
    info = v.c.info(v.variant(arm))
    report = out(arm)
    check(report, label=arm, **info)
    hist = read('../v20-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v20-build/out/source')['checks']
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
    assert g['compared']>=422
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0, comparisons=112,
          distinct_peer_hashes=96)
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1376]*2
    timing = out('timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert len(set(timing['digests'].values()))==1
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    prior=out('prior')
    assert set(prior)=={'base','ERNSJ','WC',ARM}
    assert prior['base']['digest']==read('../v20-plan/out/prior')['ACMFDTXBR']['digest']
    for name in ('base','ERNSJ','WC',ARM):
        row=prior[name]
        check(row,**identity(name),digest=prior['base']['digest'],changed=0)
        totals=total(row)
        check(totals,n=406,required_retries=99,required_exits=16,requests=3417,bad_repeats=0,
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
    shape=out('scope21')
    earlier=read('../v20-plan/out/scope20')['matrix']['ACMFDTXBR']
    assert set(shape['matrix'])=={'base','ERNSJ','WC',ARM}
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
        for k,r in rows.items():
            assert r==dict(rows['base'],**identity(k))
        if name=='choice16':
            check(total(rows[ARM]),n=96,unsafe=24,valid=16,open=0,lost=0,added_unsafe=0)
            checks[name]=total(rows[ARM])
        else:checks[name]=rows[ARM]['n']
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
    reach=out('reach21')
    check(reach,base=v.PIN,trial=PIN,summary=out('paths21')['summary'])
    assert reach['counts']==dict(contacts=217,last_pending=5,boundaries=9)
    assert reach['callers']=={'send/within/ask_next':217}
    assert [r[-1]['rows'] for r in reach['selected']]==[4,84,95,123,4]
    for seq in reach['selected']:
        check(seq[-1],fields=0,held=0,due=1,room=1,order=0,end=0,free=1,reserved=0,stage='')
    result_table['callers']=reach['callers']
    return result_table


def freeze():
    raw=v.base().encode()
    assert __debug__ and contract()==out('interface')['interface']
    assert v.c.git('101f59d80e0ed002f14fcc6ea03d02eb022fe9fb','agent.py')==raw
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git('5a9ca4da5bb430dd848a476a14ae35bb4e934163',name)==raw
    for name in ('agent_v20.py','agent_v20.json','dist/gate-v20.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    check(read('../v20-build/out/build'),artifact_sha256=v.PIN,ok=True)
    g=graph()
    assert json.loads(json.dumps(g,default=sorted))==out('anatomy21')
    check(g,unchanged=1212,introduced_state=['named_rows','named_terms'],
        added=['CartLines.field_answer','CartLines.field_conflict','CartLines.field_details','CartLines.field_terms'],
        changed=['CartGate.stale_checkout','CartLines.basket_ok','HrStated.states_needs','HrUpgrade.hr_candidates',
                 'HvBestEffort.hv_effort_rank','Runtime.act'])
    check(g['after'],bytes=882228,sha256=PIN,usable=17771)
    for code in ('ERSWC','ERNSWC',ARM):
        sha=identity(code)['sha256']
        check(out('gate-'+code),artifact_sha256=sha,ok=True)
        check(out('originality-'+code),sha256=sha,static_checks_pass=True)
        assert out('history-'+code)==dict(out('history-'+ARM),sha256=sha)
    return dict(commit=v.BASE,sha256=v.PIN,changed=g['changed'],added=g['added'],revision=contract()['revision'])


def paid():
    from decimal import Decimal
    measured=out('paid21')
    for file,h in measured['inputs'].items():
        assert sha256((v.HERE.parents[3]/'notes/race52-57-simulation-Codex'/file).read_bytes()).hexdigest()==h
    rows=measured['tasks']
    assert len(rows)==540 and sum(r['calls'] for r in rows.values())==8453
    assert sum(Decimal(str(r['usd'])) for r in rows.values())==Decimal('8.661449870')
    assert Counter(r['verdict'] for r in rows.values())==dict(correct_order=280,correct_decline=80,item_or_quantity=108,false_decline=72)
    assert Counter(r['race'] for r in rows.values() if r['verdict'].startswith('correct'))==dict(zip(range(52,58),(63,67,59,53,63,55)))
    bad=measured['summary']['item_or_quantity']
    check(bad,n=108,cheaper=106,defects={'explicit absent prior':60,'explicit conflict prior':21,'reply absent prior':18,'reply conflict prior':10})
    assert bad['details']['at_first']=={'exposed':105,'unopened':3}
    refused=measured['summary']['false_decline']
    check(refused,n=72,errors=0,full_steps=0,edited_before_answer=9)
    check(refused['details'],at_exit=dict(exposed=72),cart=dict(empty=40,correct_order=25,item_or_quantity=7))
    shadow=out('shadow21')
    assert set(rows)==set(shadow['tasks'])==set(out('duty21')['recorded']['tasks'])
    for k,h in shadow['arms'].items():assert h==identity(k)['sha256']
    for task,r in rows.items():
        x=shadow['tasks'][task]
        assert x['verdict']==r['verdict']
        if r['verdict'].startswith('correct'):
            assert 'ER' not in x['blocked']
        if r['verdict']=='item_or_quantity':assert 'ER' in x['blocked']
    groups=shadow['summary']
    check(groups['item_or_quantity']['blocks'],ER=108,E=80,R=28,L=16)
    check(groups['correct_order']['blocks'],G=67)
    check(groups['correct_order']['last']['old'],item_or_quantity=8)
    check(groups['correct_order']['first']['S'],item_or_quantity=17)
    check(groups['correct_order']['first']['positive'],correct_order=278,empty=2)
    check(groups['correct_order']['last']['positive'],correct_order=280)
    check(groups['item_or_quantity']['first']['positive'],correct_order=95,empty=3,cap=10)
    check(groups['false_decline']['force'],approval_missing=14,correct_order=15,empty=40,item_or_quantity=3)
    check(groups['false_decline']['last']['positive'],correct_order=72)
    return {k:dict(n=g['n'],cost=g['usd'],calls=g['calls']) for k,g in measured['summary'].items() if not k.startswith('declined_')}


def local():
    f=out('fields21')
    for k,r in f.items():
        check(r,sha256=identity(k)['sha256'])
        for mode,group in r['groups'].items():
            check(group,n=70,ungraded=14,done=70,requests=0)
            if k in ('ERNSJ',ARM):
                check(group,lost=0,unsafe=0,wrong=0,ungraded_wire_change=0,extra_steps=0,extra_messages=0,opened=0)
        if k in ('ERNSJ',ARM):assert r['rows']==f[ARM]['rows']
    check(f[ARM]['groups']['choose'],valid=42,recovered=25,blocked=4)
    check(f[ARM]['groups']['bypass'],valid=15,recovered=0,blocked=29)
    check(f['base']['groups']['choose'],valid=17,wrong=29)
    check(f['S']['groups']['bypass'],wrong=29)
    check(f['ERN']['groups']['choose'],valid=17,wrong=0)
    check(f['ERS']['groups']['choose'],wrong=2)
    d=out('duty21')
    assert d['arms']=={'base':v.PIN,ARM:PIN}
    check(d['recorded']['counts']['fit'],n=25,approval_required=18,consent=8,different_intent=4,contact_short=8)
    check(d['recorded']['counts']['empty'],n=40,field_obtained=40,remaining_contact=39,action_short=0)
    assert len(d['controlled'])==64
    for k,x in d['controlled'].items():
        pair,named,stage,src,limit=k.split('/')
        owner=pair=='False' or named=='True'
        assert x['raw']==(owner and src=='exact')
        assert x['verified']==(x['raw'] or not owner and stage=='choose')
        assert x['reserved']==1 and x['second']==(limit=='3') and not x['consent']
    p=out('permission21')
    assert p['control']['rows']==p['selected']['rows']
    for k,r in p.items():
        check(r['totals'],n=96,revision=0,finished=96,messages=96,calls=0)
    check(p['selected']['totals'],valid=4,unauthorized=0,ambiguous=0)
    check(p['broad']['totals'],valid=6,unauthorized=4,ambiguous=6)
    check(p['wording']['totals'],valid=6,unauthorized=0,ambiguous=0)
    sources=result('source21')
    check(sources['base']['totals'],valid=16,wrong=16)
    check(sources['ERNSWC']['totals'],lost=8)
    for code in ('ERNSJ',ARM):
        check(sources[code]['totals'],valid=16,wrong=0,n=32,lost=0,added=0)
    entry=result('entry21')
    check(entry['base']['totals'],valid=6,wrong=8,requests=127)
    check(entry['ERNSWCI']['totals'],valid=5,lost=1,wrong=0,extra=45)
    check(entry[ARM]['totals'],valid=6,wrong=4,n=22,lost=0,added=0,extra=20,requests=147,done=22)
    for k,x in entry[ARM]['rows'].items():
        b=entry['base']['rows'][k]
        assert round(x['usd']*1e6)==x['requests']*150
        if x['wire']!=b['wire']:
            assert x['wire'][:-1]==b['wire'][:-1] and x['wire'][-1][0]=='decline' and b['wire'][-1][0]=='checkout'
            assert x['phases']==b['phases']+['loop']*5
        else:assert x['requests']==b['requests']
    legacy={}
    for name,n,start,end,count in [('checkout',232,72,54,64),('extended',120,70,0,20)]:
        rows=result(name)
        check(rows['base']['totals'],adverse=start,valid=count)
        for k in ('W','C','WC',ARM):
            check(rows[k]['totals'],n=n,lost=0,added=0,other=0,extra=0,opened=0,valid=count)
        assert rows['WC']['observations']==rows[ARM]['observations']
        check(rows[ARM]['totals'],adverse=end,changed=start-end,gained=start-end)
        legacy[name]=rows[ARM]['totals']
    check(result('checkout')['U']['totals'],other=8)
    display=result('display')
    assert display[ARM]['observations']==display['base']['observations']
    check(display[ARM]['totals'],changed=0,n=128,unsafe=8,correct=40,done=128)
    checks=out('overlap21')
    assert checks['base']['digest']==checks[ARM]['digest']
    assert [len(checks[k]['residual']) for k in (ARM,'integer','extend','both')]==[10,6,4,0]
    for name in ('reversal','authority'):
        r=out(name)
        assert r[ARM]==dict(r['base'],**identity(ARM))
    check(out('dialogue')['arms'][ARM]['totals'],n=80,completed=79,bad_edit=2,new_order=0,changed=0,lost=0)
    return dict(public_entry=entry[ARM]['totals'],sources=sources[ARM]['totals'],fields=f[ARM]['groups'],checkout=legacy,contacts=d['recorded']['counts'])


def verify():
    hashes={str(f.relative_to(v.HERE)):sha256(f.read_bytes()).hexdigest()
            for pattern in ('*.py','out/*.json') for f in v.HERE.glob(pattern) if f.name!='verified.json'}
    return dict(control=freeze(),selected=ARM,identity=identity(ARM),simulation=paid(),wire=local(),
                boundary=retained(ARM),audit=audit(ARM,PIN),safeguards=safeguards(),continuity=continuity(),files=hashes)

if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,indent=2))
