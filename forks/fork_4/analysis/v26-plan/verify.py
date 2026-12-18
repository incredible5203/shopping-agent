"""Verify the v25 freeze, each retained trial and the evidence for the v26 decision."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy26 import ARM, PIN, graph, v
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
    hist = read('../v25-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v25-build/out/source')['checks']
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
    assert g['compared']>=431
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0)
    assert scan['team']['comparisons']>=120 and scan['team']['distinct_peer_hashes']>=106
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1378]*2
    if arm!=ARM:
        return dict(compared=g['compared'],team=scan['team']['comparisons'],distinct=scan['team']['distinct_peer_hashes'])
    timing = out('kept-timing')['result']
    check(timing, baseline=v.PIN, sha256=pin, needs_review=False, cases=21)
    assert len(set(timing['digests'].values()))==1
    for key in ('cpu','elapsed'):
        data=timing['paired_ms_per_case'][key]
        assert len(data)==8 and round(median(data),4)==timing['medians'][key]<=20
    return dict(compared=g['compared'],team=scan['team']['comparisons'],distinct=scan['team']['distinct_peer_hashes'],
                functions=scan['delta']['reach']['candidate'],paired_ms=timing['medians'])


@cache
def identity(code):
    return v.c.info(v.variant(code))


def freeze():
    raw=v.base().encode()
    assert __debug__ and contract()==read('../v22-plan/out/interface')['interface']
    assert v.c.git('ba6716e1d598b50153d26c536961af3087b25665','agent.py')==raw
    record=read('../../agent_v25')
    check(record,version=25,build_commit='58fc8fcb192c135089b641e6065beca5b6da20dd')
    for commit in (v.BASE,record['build_commit']):
        for name in ('agent.py','dist/agent.py'):
            assert v.c.git(commit,name)==raw
    for name in ('agent.py','dist/agent.py','agent_v25.py','agent_v25.json','dist/gate-v25.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    check(read('../v25-build/out/build'),artifact_sha256=v.PIN,ok=True,compared=431)
    check(read('../../dist/gate-v25'),artifact_sha256=v.PIN,ok=True,compared=431)
    g=graph()
    assert json.loads(json.dumps(g,default=sorted))==out('anatomy26')
    check(g,unchanged=1221,introduced_state=[],added=[],
          changed=['CartGate.message_evidence','HrCore.check_duties','Runtime.act'])
    check(g['after'],bytes=896722,sha256=PIN,usable=3277)
    return dict(freeze=v.BASE,**identity('base'),changed=g['changed'],added=g['added'],unchanged=g['unchanged'],
                methods=len(g['after']['methods']),fields=len(g['after']['fields']),environment=len(g['after']['env']))


def carry():
    from batch26 import tasks
    names=dict(tasks('unused'))
    assert len(names)==95,len(names)
    same=0
    for k in names:
        data=out(k)
        if k.startswith('kept-') and k!='kept-timing':
            check(data,identical=k not in ('kept-extended22','kept-intersections'),sha256=PIN,panel=k[5:])
            same+=int(data['identical'])
            assert len(data['result_sha256'])==64
            if 'trial' in data:
                assert sha256(json.dumps(data['trial'],sort_keys=True).encode()).hexdigest()==data['result_sha256']
    width=out('width26')
    check(width['arms'][ARM]['totals'],n=120,valid=20,adverse=0,changed=0,done=120,requests=1140)
    assert width['arms'][ARM]==dict(width['arms']['base'],sha256=PIN)
    old=out('kept-extended22')['trial']
    assert old['inputs']==width['inputs']
    assert dict(old['arms'][ARM],pending={})==width['arms'][ARM]
    prev=read('../v25-plan/out/width25')['arms']['SPAGDBYKRNQHT']
    initial=read('../v24-plan/out/width24')['arms']['CFLTG']
    assert old['arms'][ARM]['observations']==prev['observations']==initial['observations']
    assert not prev['pending'] and len(initial['pending'])==60
    paths,reach=out('paths26'),out('reach26')
    for d in (paths,reach):
        check(d,base=v.PIN,trial=PIN)
        assert d['summary']==out('history-'+ARM)['summary']
    check(paths['totals']['credited/order'],repeat_episodes=17,repeat_edited=10,repeat_same=7,repeat_exact=0)
    check(reach['counts'],boundaries=9,contacts=217,last_pending=5)
    assert reach['callers']=={'send/within/ask_next':217}
    overlap=out('overlap26')
    check(overlap['base']['totals'],allowed=41,lost=0,n=153,requests=1363,risks=4)
    check(overlap[ARM]['totals'],allowed=41,lost=0,n=153,requests=1363,risks=4,changed=0)
    assert overlap[ARM]['agent']==PIN
    for code in ('integer','both'):
        check(overlap[code]['totals'],allowed=41,lost=0,n=153,requests=1367,risks=0,changed=5)
    assert overlap['extend']['totals']==overlap[ARM]['totals']
    old=out('kept-intersections')['trial']
    for code in (ARM,):
        assert old[code]['residual']==overlap[code]['residual']
        check(old[code]['totals'],n=153,requests=1363,permitted=41,changed_permitted=0,added_open=0,extra_calls=0)
    assert len(old[ARM]['changes'])==6
    for row in old[ARM]['changes']:
        assert row['before']==row['after']+['pay_now'] and not row['prior'] and not row['finished']
    assert {r['probe'] for r in old[ARM]['changes']}=={f'{k}/{edit}' for k in ('gone','exit','except') for edit in ('same','twice')}
    assert set(overlap[ARM]['residual'])=={k+'/text_step' for k in ('capture','accepted','identifier','gone')}
    refresh=out('carryprice26')
    check(refresh[ARM],n=108,sha256=PIN,changes={},digest=refresh['base']['digest'])
    return dict(identical=same,jobs=len(names),paths=paths['totals']['credited/order'],reach=reach['counts'],
                risks={k:r['totals'] for k,r in overlap.items()},residual=overlap[ARM]['residual'])


def historical():
    window,edits,stages=map(out,('window26','edit26','window26a'))
    for data in (window,edits,stages):
        check(data,base=v.PIN,trial=PIN)
        assert len(data['tasks'])==540 and data['tasks'].keys()==window['tasks'].keys()
    assert window==dict(read('../v25-plan/out/window25'),base=v.PIN,trial=PIN)
    assert edits==dict(read('../v25-plan/out/edit25'),base=v.PIN,trial=PIN)
    stats=edits['groups']
    check(stats['item_or_quantity'],n=108,detected=108,first_wrong=79,has_alternative=106,higher=103,nonincreasing=3,
          omitted=78,conflict=31,reply=28,no_contact=66)
    bad=Counter(e['alternative'] for r in edits['tasks'].values() if r['group']=='item_or_quantity'
                for j in r['final'] if (e:=r['edits'][j])['evidence'] in ('conflict','omitted'))
    assert bad==Counter(more=103,same=3,none=3)
    check(window['groups']['item_or_quantity'],n=108,feasible=95,early=95)
    check(window['groups']['empty'],n=40,feasible=40,multi=38,approval=39)
    check(stats['correct_order'],n=280,detected=0,any_veto=1)
    check(stats['correct_decline'],n=80,detected=0,any_veto=1)
    lost_slots=Counter()
    for key,r in stages['tasks'].items():
        old=edits['tasks'][key]
        assert r['group']==old['group']==window['tasks'][key]['group']
        assert [x['at'] for x in r['bad']]==[old['edits'][j]['at'] for j in old['final']
                                      if old['edits'][j]['evidence'] in ('conflict','omitted')]
        if r['group']!='item_or_quantity':continue
        first,last=r['bad'][0],r['terminal']
        assert first['at']<=last['at'] and first['grade']==last['grade']
        assert first['feasible']==last['exact']==('feasible' in window['tasks'][key])
        if first['feasible'] and not last['feasible']:
            assert first['renew'] and last['renew'] and not first['held'] and last['held']
            assert last['edits']==2 and last['slots']==0 and last['remaining']>=4
            lost_slots[first['slots']]+=1
    assert lost_slots==Counter({1:25,2:1})
    check(stages['groups']['item_or_quantity'],**{'first/complete':105,'first/exact':95,'first/feasible':95,
          'first/over':10,'first/needs_slot':0,'terminal/exact':95,'terminal/feasible':69,'terminal/needs_slot':26,
          'terminal/too_late':0})
    for group,n,eligible,slots in [('empty',40,40,0),('fit',25,16,9),('mismatch',7,2,5),
                                   ('correct_order',280,277,3),('correct_decline',80,0,0)]:
        check(stages['groups'][group],n=n,**{'terminal/feasible':eligible,'terminal/needs_slot':slots})
    post=out('post26')
    assert post[ARM]==dict(post['base'],sha256=PIN)
    for code,gained,added,extra,reads in [('base',0,0,0,0),('blind',14,8,48,0),('one',12,4,54,22),('two',8,1,47,33)]:
        check(post[code]['totals'],n=48,done=48,valid=7+gained,gained=gained,wrong=added,lost=0,added=added,actions=extra,reads=reads)
    one,two=[post['two']['rows']['delayed/9/'+k] for k in ('True','False')]
    assert one['wire']==two['wire'] and one['wrong'] and two['valid']
    detail=out('detail26')
    assert detail[ARM]==dict(detail['base'],sha256=PIN)
    check(detail['spare']['totals']['empty'],lost=5,added=1,reads=10)
    check(detail['force']['totals']['live'],lost=3,reads=16)
    return dict(alternatives=bad,edits=stats,windows=window['groups'],stages=stages['groups'],lost_by_slots=dict(lost_slots),
                post={k:r['totals'] for k,r in post.items()})

def protection():
    result={}
    for file,codes in [('pilot-protect',['D','F','DF','E']),('protected',[ARM])]:
        data=out(file)
        for k,n in [('closure15',578),('reserve15',226)]:
            report=data[k]
            assert set(report)=={'base',*codes}
            expected=read('../v15-plan/out/'+k)['arms']['KOTUCL']['digest']
            for code,r in report.items():
                check(r,n=n,sha256=identity(code)['sha256'])
                delta=set()
                if k=='closure15':
                    if 'D' in code:
                        delta.update('continuation/failed/first/8/pay_now/'+s for s in ('same','twice'))
                    if 'F' in code:delta.add('shape/failed/cached/8/standard/')
                else:
                    if 'E' in code:delta.add('timing/paid/typed/6/standard/')
                    if 'F' in code:delta.update('timing/'+s+'/cached/6/standard/' for s in ('paid','end_b'))
                assert set(r['delta'])==delta and (r['digest']==expected)==(not delta)
                for case,row in r['delta'].items():
                    b,t=row['before'],row['after']
                    assert b['prefix']==t['prefix'] and b['actions'][-1]=='pay_now'
                    assert t['actions']==b['actions'][:-1]+([] if 'continuation' in case else ['skip_sale'])
            result[k]=n
    return result


def authority():
    raw=out('cost26')
    check(raw,base=v.PIN,trial=PIN)
    for name,n,total in [('physical-authorization',8,24),('physical-duties',9,39),('extra-grants',12,36),('scope',20,60)]:
        row=raw['panels'][name]
        observed=out('pilot-'+name)['NJ']
        assert row['extra']['loop']==total and sum(abs(i) for i in row['extra'].values())==total
        assert set(row['details'])==set(observed['changes']) and len(row['details'])==n
        for key,pair in row['details'].items():
            before,after=pair['before'],pair['after']
            assert after==pair['denial'] and after['wire']==observed['changes'][key]['wire']
            assert before['done'] and after['done'] and before['wire'][-1]==['checkout',{}]
            assert after['wire']==before['wire'][:-1]+[['decline',{}]]
            delta=len(after['phases'])-len(before['phases'])
            assert delta in (3,6) and round(0.00015*delta,7)==round(after['usd']-before['usd'],7)
    return {k:x['extra'] for k,x in raw['panels'].items()}


def controls():
    sys.path.insert(0,str(v.HERE))
    from batch26 import units
    from screen26 import PILOTS
    import probe26 as probe
    records={}
    def compare(name,result,base):
        for code,r in result.items():
            check(r,**identity(code))
            rows=base|r['changes']
            assert rows.keys()==base.keys()
            check(r,**probe.compare(name,rows,base))
    def accept(name,data,unit):
        base=data['base'].get('rows') or probe.original(name)
        compare(name,data,base)
        r=data[ARM]
        if unit:
            assert r['changes']==data[unit]['changes'],name
        else:
            assert not r['changes'],(name,len(r['changes']))
        amounts=r['totals']
        extra=[]
        if name!='physical-owners':
            allowance={'physical-authorization':24,'physical-duties':39,'extra-grants':36,'scope':60}.get(name,0)
            check(amounts,lost=0,added=0,new_open=0,ungraded=0,extra=allowance)
            assert amounts['bad_rewrite']<=data['base']['totals']['bad_rewrite']
            for k,t in r['changes'].items():
                b=base[k]
                assert not t.get('false_message',t.get('bad_claim',False)) or b.get('false_message',b.get('bad_claim',False))
                if t.get('calls',t.get('requests',0))>b.get('calls',b.get('requests',0)):
                    extra.append(k)
                    assert allowance and b['wrong'] and not t['wrong'] and t['done']
                    assert t['wire']==b['wire'][:-1]+[['decline',{}]] and b['wire'][-1]==['checkout',{}]
            if allowance:assert sorted(extra)==sorted(out('cost26')['panels'][name]['details'])
        else:check(amounts,n=36,edited=4)
        records[name]=dict(before=data['base']['totals'],after=amounts,extra=extra)
        return base
    for name,unit in units():
        data=out(name)
        base=accept(name,data,unit)
        assert set(data)==({'base',ARM,unit} if unit else {'base',ARM})
        if name in PILOTS:
            pilot=out('pilot-'+name)
            assert set(pilot)=={'base',*PILOTS[name].split()}
            assert pilot['base']==data['base']
            compare(name,pilot,base)
            for code in data.keys() & pilot.keys():
                assert data[code]==pilot[code]
    assert set(PILOTS)<=records.keys()
    accept('scope',out('pilot-scope'),'NJ')
    for name,valid,old,new in [('physical-authorization',18,12,4),('physical-duties',9,36,27),
             ('extra-grants',12,12,0),('scope',0,20,0),('physical-materials',35,6,2),
             ('physical-questions',40,28,4),('extra-requests',37,32,0),
             ('physical-payments',85,40,35),('extra-receipts',110,51,46),
             ('physical-offers',12,4,0),('extra-tones',12,22,2),('physical-opening',23,4,4)]:
        check(records[name]['before'],valid=valid,wrong=old)
        check(records[name]['after'],valid=valid,wrong=new)
    for name,code,metric,n in [('physical-duties','K','new_open',9),('extra-grants','A','ungraded',12),
            ('extra-grants','R','ungraded',4),('scope','KJ','ungraded',8),('extra-requests','B','lost',12),
            ('extra-requests','QPLH','ungraded',2),('physical-offers','V','lost',12),
            ('extra-tones','M','ungraded',6),('extra-tones','V','lost',12),('receipts','W','ungraded',2)]:
        assert out('pilot-'+name)[code]['totals'][metric]==n,(name,code)
    for code,wrong in [('D',34),('F',28),('DF',22),('S',38),('U',37),('SU',35)]:
        check(out('pilot-physical-payments')[code]['totals'],wrong=wrong,valid=85)
    assert len(out('carryprice26')['W']['preserved_changed'])==6
    base=probe.original('physical-payments')
    edits=out('physical-payments')[ARM]['changes']
    assert len(edits)==10 and all(k.startswith('fatal/') and r['calls']==base[k]['calls'] for k,r in edits.items())
    assert {k for k,r in edits.items() if r['wire']!=base[k]['wire']}=={
        'fatal/'+shape+'/'+edit for shape in ('first4','cached_pay') for edit in ('identical','twice')
    }|{'fatal/cached_pay/direct'}
    remaining=[k.split('/') for k,r in (base|edits).items() if r['wrong']]
    assert Counter(k[0] for k in remaining)==Counter(discontinued=10,exit=8,waiting=8,paid=6,fatal=3)
    assert Counter(k[1] for k in remaining)==Counter(string_step=14,cached_pay=11,first4=6,missing=2,ordinary=2)
    opening=probe.original('physical-opening')
    for n in ('5','8','12','16'):
        absent,hidden=opening['absent/'+n],opening['withheld/'+n]
        assert absent['wire']==hidden['wire'] and absent['wrong'] and hidden['valid']
    for name,before,after,valid in [('final-questions',18,0,32),('prompt',14,4,40),('words',1,1,25),
            ('receipts',8,8,78),('offers',2,0,18),('final-opening22',2,2,13)]:
        check(records[name]['before'],wrong=before,valid=valid)
        check(records[name]['after'],wrong=after,valid=valid)
    assert all(r['before'].get('valid')==r['after'].get('valid') for r in records.values())
    for name,marker,conflicts,cached,left in [('physical-authorization','/stale/',8,4,0),('physical-duties','/stale',18,18,9)]:
        base=probe.original(name)
        after=base|out(name)[ARM]['changes']
        for d,expected in [(base,conflicts),(after,left)]:
            assert sum(r['wrong'] and marker not in k for k,r in d.items())==expected
            assert sum(r['wrong'] and marker in k for k,r in d.items())==cached
        assert all(k.startswith('False/') for k in out('physical-duties')[ARM]['changes'])
    return records

def branches():
    prep,sim=map(out,('before26','branch26'))
    stages=out('window26a')['tasks']
    for d in (prep,sim):
        check(d,base=v.PIN,trial=PIN)
        assert len(d['tasks'])==540 and d['tasks'].keys()==stages.keys()
    check(prep['groups']['lost_slot'],n=26,required=26,any_grant=26,complete=26,currently_valid=0,
          last_slot=26,visible=26,conflict=4,omitted=22,reply=7,dearer=24,alternative=26,enough=26)
    check(prep['groups']['other_window_loss'],n=3,any_grant=2)
    check(prep['groups']['correct_order'],n=280,any_grant=96,currently_valid=96,last_slot=95,visible=0)
    expected={'early':(95,4,30,96,285),'late':(69,0,0,68,209),'explicit':(26,1,5,27,73),
              'refreshed':(94,4,29,95,282),'same_cost':(3,0,2,0,9),'checked':(25,1,4,26,160)}
    cohorts={}
    sets={}
    assert sim['totals'].keys()==expected.keys()
    for mode,(a,b,m,c,d) in expected.items():
        check(sim['totals'][mode],success=a+b,wrong=0,prior_success=0,changed=a+b,messages=m,dearer=c,delta=d)
        keys=sets[mode]={k for k,t in sim['tasks'].items() if mode in t['branches']}
        counts=Counter(stages[k]['group'] for k in keys)
        assert counts==Counter(item_or_quantity=a,mismatch=b)
        cohorts[mode]=dict(counts)
        for k in keys:
            t=sim['tasks'][k]
            assert t['control'] in ('item_or_quantity','false_decline')
            x=t['branches'][mode]
            assert x['grade']=='correct_order' and x['steps']==len(x['wire']) and x['at']+x['steps']<=55
            actions=[w[0]['name'] for w in x['wire']]
            assert actions[-1]=='submit_purchase' and actions[-2-x['messages']]=='trolley_contents'
            assert actions.count('put_quantity')==x['edits']>=2 and actions.count('contact_customer')==x['messages']
            assert x['messages']==int(prep['tasks'][k]['required'])
            if x['messages']:
                assert actions[-2]=='contact_customer' and x['wire'][-2][1]['value'].startswith('Yes, I approve this basket.')
                assert str(x['alternative']) in x['wire'][-2][0]['args']['note_text']
            if mode=='checked':
                assert actions[0]==actions[-3-x['messages']]=='detail_product'
                assert actions.index('detail_product')<actions.index('put_quantity')
    assert sets['checked']<=sets['explicit']<=sets['early']
    lost={k for k,t in prep['tasks'].items() if t['blocked'] and t['group']=='item_or_quantity'}
    assert len(lost)==26
    assert sets['early']-sets['late']==lost|{k for k in sets['early'] if stages[k]['group']=='mismatch'}
    return dict(preapproval=prep['groups'],outcomes=sim['totals'],cohorts=cohorts)


def extended():
    prior,new=out('earlier26'),out('revision26')
    assert prior['base']==new['base']
    z=ARM+'ZG'
    assert set(prior)=={'base','KJ','NJ','KJSUQPIXHT',ARM}
    assert set(new)=={'base','NJZ','NJG','NJZG',z}
    for code,report in (prior|new).items():
        check(report,sha256=identity(code)['sha256'])
        for key,n,good in [('entry',62,54),('seeded',45,41),('ending',5,5)]:
            data=report['groups'][key]
            ref=prior['base']['groups'][key]
            causes=({'suspend'} if code.startswith('KJ') else set())
            if 'Z' in code:causes.update(['suspend','revocation'])
            if 'G' in code:causes.update(['stock','price'])
            changed=({k+'/'+str(i) for i in (3,7) for k in causes} if key=='entry' else
                     {'direct/'+k for k in causes} if key=='seeded' else set())
            check(data,n=n,passed=good+len(changed))
            assert set(data['changes'])==changed
            assert (data['digest']==ref['digest'])==bool(not changed)
            for k,row in data['changes'].items():
                b,t=row['before'],row['after']
                assert b==ref['rows'][k] and not b['passed'] and t['passed'] and b['purchased'] and not t['purchased']
                assert not b['allowed'] and not t['allowed'] and b['protocol'] and t['protocol']
    assert new[z]['groups']==new['NJZG']['groups']
    scope=out('revision-scope')
    assert scope['base']==out('pilot-scope')['base']
    for code,r in scope.items():
        check(r,**identity(code))
        if code!='base':
            check(r['totals'],wrong=0,lost=0,new_open=0,ungraded=0)
            assert r['changes']==out('pilot-scope')['NJ']['changes']
    assert out('history-KJSUQPIXHT')==dict(out('history-'+ARM),sha256=identity('KJSUQPIXHT')['sha256'])
    return {code:{k:d['passed'] for k,d in r['groups'].items()} for code,r in (prior|new).items()}


def ending():
    data=out('end26')
    assert data[ARM]['rows']==data['base']['rows']
    for name,closed in [('base',0),(ARM,0),('N',0),('N-reader',4),('N-reserve',0),('N-reserve-reader',6)]:
        row=data[name]
        assert len(row['rows'])==27 and row['sha256']==identity(name.split('-')[0])['sha256']
        check(row['totals']['direct'],n=9,bought=9,done=9,lost=0)
        check(row['totals']['wait'],n=9,bought=0,done=closed,notice=closed)
        buys=9 if name in ('base',ARM) else 0
        check(row['totals']['conflict'],n=9,bought=buys,done=closed+buys,notice=closed)
        for k,r in row['rows'].items():
            slots,limit,form=k.split('/')
            assert len(r['wire'])<=int(limit) and sum(x[0]=='ask' for x in r['wire'])<=int(slots)
            if r['notified']:
                assert r['done'] and not r['bought'] and r['wire'][-1]==['decline',{}]
            if name=='N-reserve-reader' and not r['done']:assert slots=='1'
    return {k:x['totals'] for k,x in data.items()}


def verify():
    files={str(f.relative_to(v.HERE)):sha256(f.read_bytes()).hexdigest()
           for pattern in ('*.py','out/*.json') for f in v.HERE.glob(pattern) if f.name!='verified.json'}
    pilot='KJSUQPIXHT'
    return dict(frozen=freeze(),retained=retained(ARM),selected=ARM,identity=identity(ARM),audit=audit(ARM,PIN),
                rejected=dict(changed=['approval'],audit=audit(pilot,identity(pilot)['sha256'])),
                expanded=extended(),ending=ending(),
                protected=protection(),panels=controls(),carry=carry(),historical=historical(),
                branches=branches(),costs=authority(),files=files)


if __name__=='__main__':print(json.dumps(verify(),indent=2,sort_keys=True))
