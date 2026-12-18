"""Verify the v21 freeze, each retained trial and the evidence for the v22 decision."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy22 import ARM, PIN, graph, v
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
    hist = read('../v21-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v21-build/out/source')['checks']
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
    assert g['compared']>=424
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0)
    assert scan['team']['comparisons']>=114 and scan['team']['distinct_peer_hashes']>=98
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1377]*2
    timing = out('timing')
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert len(set(timing['digests'].values()))==1
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    prior=out('prior')
    assert set(prior)=={'base','OT','PR',ARM}
    assert prior['base']['digest']==read('../v21-plan/out/prior')['ERNSJWC']['digest']
    for name in ('base','OT','PR',ARM):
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
    shape=out('scope22')
    earlier=read('../v21-plan/out/scope21')['matrix']['ERNSJWC']
    assert set(shape['matrix'])=={'base','OT','PR',ARM}
    for k,g in shape['matrix'].items():
        check(g,**v.c.info(v.variant(k)),digest=earlier['digest'],changes={})
        check(total(g),n=432,protected_changes=0,changes=0,extra_requests=0,new_payments=0)
    assert shape['clocks'][ARM]==shape['clocks']['base']
    check(shape['clocks'][ARM],n=412,negative=0,admission_changes=0)
    checks['tool_matrix']=total(shape['matrix'][ARM])
    for name,n in [('closure15',578),('reserve15',226)]:
        expected=read('../v15-plan/out/'+name)['arms']['KOTUCL']['digest']
        assert set(out('payment15')[name])=={'base',ARM}
        for k,r in out('payment15')[name].items():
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
            if name=='shop17' and k==ARM:
                # The older "protected" bucket includes a claim that a white lamp is black.
                # Preserve the old grading and constrain all three wire changes explicitly.
                fixture=(v.HERE.parent/'v16-build/fresh.py').read_text()
                assert "color='white'" in fixture and "'color':'I have a black lamp at 34 CAD." in fixture
                assert sorted(r['changes'])==['show/color/3','show/color/4','show/color/6']
                for x in r['changes'].values():
                    check(x['before'],actions=['ask','set_quantity','checkout'],finished=True,contacts=1)
                    check(x['after'],actions=['decline'],finished=True,contacts=0)
                    assert x['after']['requests']<=x['before']['requests']
                check(total(r),protected_changes=3,text_changed=3,changed=3,lost=0,extra=0,new_open=0,
                      requests=646,saved=1,contacts=40,new_order=0,withdrawn_paid=0)
                assert r['groups']['stock']==rows['base']['groups']['stock']
                continue
            assert r==dict(rows['base'],**{s:r[s] for s in ('sha256','bytes','usable') if s in r}),(name,k)
        result_table[name]=rows[ARM].get('totals',total(rows[ARM]) if 'groups' in rows[ARM] else {})
    check(result_table['inventory'],n=68,complete=56,prohibited=0,permitted=20)
    check(result_table['endings'],n=44,complete=44,prohibited=0,supported=14)
    check(result_table['width17'],n=66,prohibited=0,permitted=18)
    check(result_table['groups17'],n=42,finished=42,forbidden=0,requests=488)
    check(result_table['shop17'],n=82,completed=82,supported=17,unsupported=0)
    reach=out('reach22')
    check(reach,base=v.PIN,trial=PIN,summary=out('paths22')['summary'])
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
    assert v.c.git('6e4aa635110b53feb50acedbab61bcee4bb19d3e','agent.py')==raw
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git('c3b6a6ed51b2fdb5c185ea2becb3a4eebd695173',name)==raw
    for name in ('agent_v21.py','agent_v21.json','dist/gate-v21.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    check(read('../v21-build/out/build'),artifact_sha256=v.PIN,ok=True)
    g=graph()
    assert json.loads(json.dumps(g,default=sorted))==out('anatomy22')
    check(g,unchanged=1215,introduced_state=['confirming_key'],added=['Loom.fixed_conflict'],
          changed=['CartGate.message_evidence','CartLines.field_details','HrCore.check_duties','Loom.end_episode',
                   'Loom.run','Loom.turns','Runtime.act'])
    check(g['after'],bytes=886559,sha256=PIN,usable=13440)
    for code in ('OTPRADL','OTPRADLH','OTPRADLHV',ARM):
        sha=identity(code)['sha256']
        check(out('gate-'+code),artifact_sha256=sha,ok=True)
        check(out('originality-'+code),sha256=sha,static_checks_pass=True)
    prefix=out('first-prefix')
    check(prefix,variant='OTPRAD',sha256=identity('OTPRAD')['sha256'],exact=65)
    assert [r['hits'] for r in prefix['counts']['buy_tool']]==[17684,17697]
    assert out('history-OTPRAD')==dict(out('history-'+ARM),sha256=prefix['sha256'])
    return dict(commit=v.BASE,sha256=v.PIN,changed=g['changed'],added=g['added'],revision=contract()['revision'])


def historical():
    import subprocess
    d=out('evidence22')
    assert json.loads(subprocess.check_output([sys.executable,'-IB',str(v.HERE/'evidence22.py')]))==d
    assert d['arms']=={'base':v.PIN,ARM:PIN}
    groups=d['summary']
    assert {k:r['n'] for k,r in groups.items()}==dict(correct_decline=80,correct_order=280,item_or_quantity=108,
                                                       empty=40,fit=25,mismatch=7)
    assert sum(r['unrestricted'] for r in groups.values())==16
    assert all(not r['unbound'] for r in groups.values())
    for group,neg,pos in [('empty',37,40),('fit',23,25),('mismatch',7,7),('correct_order',274,280),('item_or_quantity',91,96)]:
        r=groups[group]
        assert (r['last/negative/correct_order'],r['last/prefer/correct_order'])==(neg,pos)
    check(groups['item_or_quantity'],blocked=108,no_proof=3)
    check(groups['fit'],approved=8,short=8,mismatch=4,shape=1)
    check(groups['empty'],unrestricted=4,no_proof=0)
    return groups


def validate_panels():
    summary={}
    def totals(name,code=ARM,**expected):
        rows=out(name)
        r=rows.get('arms',rows)[code]
        if code in ('base',ARM) or name not in ('rank22','owner22','overlap22'):
            assert r.get('sha256',r.get('agent'))==identity(code)['sha256'],(name,code)
        check(r['totals'],**expected)
        summary.setdefault(name,{})[code]=r['totals']
        return r
    for name,n,valid,wrong,now,done,requests in (
        ('checkout',232,64,54,30,200,2124),('payment',76,20,4,1,60,772),('entry',22,6,4,2,22,147),
        ('stores',20,7,2,0,20,131),('display',128,40,8,0,128,910),('fields',140,57,0,0,140,0),
        ('approval',36,12,0,0,36,0),('source',32,16,0,0,0,0),('refresh',144,48,0,0,0,0)):
        rows=result(name)
        totals(name,'base',n=n,valid=valid,wrong=wrong)
        t=totals(name,n=n,valid=valid,wrong=now,lost=0,added=0,extra=0,opened=0,done=done,
                 calls=requests,ungraded=0,blocked=wrong-now,wires=wrong-now)
        if not wrong:assert not t['rows'] and t['digest']==rows['base']['digest']
    for code,w in [('P',34),('R',50),('PR',30)]:
        totals('checkout',code,wrong=w,valid=64,lost=0,added=0,opened=0)
    totals('checkout','Q',wrong=4,opened=10)
    for code,w in [('base',15),('P',11),('R',14),('PR',10),(ARM,10)]:
        totals('charge',code,n=39,wrong=w,done=24,valid=9,lost=0,added=0,calls=369)
    for name in ('claims','authorization','permission22','delivery22','opening22'):
        result(name)
    totals('claims','base',n=16,bad_claim=10,wrong=10,valid=4)
    totals('claims',bad_claim=2,wrong=2,valid=4,lost=0,added=0,done=16,calls=95)
    totals('authorization','base',n=30,wrong=0,valid=0)
    totals('authorization','A',wrong=8,bad_rewrite=24)
    for arm in ('AH',ARM):totals('authorization',arm,bad_rewrite=0,wrong=0,valid=2,done=30,changed=6)
    totals('permission22','base',n=110,valid=4,unsafe=0)
    totals('permission22','B',unsafe=12,ambiguous=8)
    totals('permission22',n=110,done=110,gained=12,lost=0,unsafe=0,ambiguous=0,extra=0,saved=48,
           extra_contact=0,calls=984,valid=16)
    totals('delivery22','base',n=44,unsafe=0,valid=0)
    totals('delivery22','OTPRADLH',unsafe=8,valid=4)
    r=totals('delivery22',n=44,unsafe=0,lost=0,valid=4,done=44,extra=9,calls=355)
    for k,row in r['rows'].items():
        if k.split('/')[0] in ('cached','numeric','mixed','old','error','truncated') or '/deny/' in k:
            assert not any(row['consent'])
    result('phrasing22')
    totals('phrasing22','base',n=80,valid=0,unsafe=0)
    totals('phrasing22','OTPRADLHV',n=80,valid=0,unsafe=0)
    totals('phrasing22',n=80,done=80,valid=8,unsafe=0,bad_grant=0,extra=0,lost=0,calls=744)
    for code,w in [('P',3),('R',2),('PR',1)]:
        totals('payment',code,wrong=w,valid=20,lost=0,added=0,opened=0)
    result('transport22')
    totals('transport22','base',n=48,valid=0,unsafe=0)
    totals('transport22','OTPRADLH',unsafe=14,valid=14)
    totals('transport22','OTPRADLHV',unsafe=0,valid=2,shop=0)
    t=totals('transport22',n=48,unsafe=0,valid=10,shop=8,done=48,calls=440)
    assert all(not any(r['consent']) for k,r in t['rows'].items() if '/cached/' in k or '/wait/' in k)
    totals('opening22','base',n=36,graded=30,valid=10,wrong=14,calls=208)
    totals('opening22','O',extra=48)
    totals('opening22','OM',lost=2)
    totals('opening22','OK',lost=1)
    for code in ('OT',ARM):
        totals('opening22',code,valid=12,wrong=4,gained=2,lost=0,added=0,new_open=0,ungraded=0,
               n=36,graded=30,done=36,extra=18,calls=226)
    for name,expected in [('rank22',dict(n=18,valid=10,wrong=8)),('owner22',dict(n=36,edited=4,wrong_edit=0)),
                          ('overlap22',dict(n=153,allowed=41,risks=10,lost=0,changed=0)),
                          ('extended22',dict(n=120,valid=20,adverse=0,changed=0,requests=1140)),
                          ('dialogue',dict(n=80,completed=79,bad_edit=2,unsupported=0,changed=0,requests=608))]:
        a=totals(name,'base',**expected)
        b=totals(name,**expected)
        assert b==dict(a,**{('agent' if name=='overlap22' else 'sha256'):PIN})
    for name in ('reversal','authority'):
        rows=out(name)
        assert rows[ARM]==dict(rows['base'],**identity(ARM))
    totals('rank22','prefer',lost=4,added=2)
    totals('rank22','require',lost=8,added=2)
    totals('owner22','blind',wrong_edit=16)
    totals('owner22','citation',wrong_edit=14)
    totals('owner22','bound',wrong_edit=0,safe_clearance=8)
    # Check interactions by actual per-case actions and resources, not just totals.
    for name,arm in [('claims','D'),('display','D'),('payment','PR'),('checkout','PR'),('charge','PR'),
                     ('authorization','AH'),('permission22','AH'),('delivery22','OTPRADLHV')]:
        table=out(name)
        assert table[arm]['rows']==table[ARM]['rows'],(name,arm)
    for name in ('entry','opening22','stores'):
        table=out(name)
        first,last=[table['base']['rows']|table[arm]['rows'] for arm in ('OT',ARM)]
        assert first.keys()==last.keys()
        for key in first:
            assert dict(first[key],methods=None)==dict(last[key],methods=None),(name,key)
    for name,metric,expected in [
        ('delivery22','calls',{'price/short/4':3,'price/short/8':3,'quantity/short/8':3}),
        ('opening22','requests',{'late/6':4,'late/15':4,'after/6':5,'after/15':5})]:
        d=out(name)
        b=d['base']['rows']
        delta={k:r[metric]-b[k][metric] for k,r in d[ARM]['rows'].items() if r[metric]>b[k][metric]}
        assert delta==expected
    old=out('checkout')
    full=old['base']['rows']|old[ARM]['rows']
    assert Counter(k.split('/')[0] for k,row in full.items() if row['wrong'])==dict(cached_pay=10,numeric=10,string_step=10)
    return summary


def verify():
    files={str(f.relative_to(v.HERE)):sha256(f.read_bytes()).hexdigest()
           for pattern in ('*.py','out/*.json') for f in v.HERE.glob(pattern) if f.name!='verified.json'}
    return dict(frozen=freeze(),retained={code:retained(code) for code in ('OTPRADL','OTPRADLH','OTPRADLHV',ARM)},
                selected=ARM,identity=identity(ARM),audit=audit(ARM,PIN),safeguards=safeguards(),
                continuity=continuity(),historical=historical(),panels=validate_panels(),files=files)


if __name__=='__main__':print(json.dumps(verify(),indent=2,sort_keys=True))
