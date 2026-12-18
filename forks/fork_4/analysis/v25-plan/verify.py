"""Verify the v24 freeze, each retained trial and the evidence for the v25 decision."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy25 import ARM, PIN, graph, v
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
    hist = read('../v24-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v24-build/out/source')['checks']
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
    assert g['compared']>=429
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0)
    assert scan['team']['comparisons']>=118 and scan['team']['distinct_peer_hashes']>=104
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
    assert v.c.git('29c131c939dc5464a5ca5ce9f4262369358e5b8e','agent.py')==raw
    record=read('../../agent_v24')
    check(record,version=24,build_commit='5f06f186c6b77ca29ecfbdcfde1fc8d930ceaa4d')
    for commit in ('ffc3738d3172fdae9f739706f7d2ff21cec3fe26',record['build_commit']):
        for name in ('agent.py','dist/agent.py'):
            assert v.c.git(commit,name)==raw
    for name in ('agent.py','dist/agent.py','agent_v24.py','agent_v24.json','dist/gate-v24.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    check(read('../v24-build/out/build'),artifact_sha256=v.PIN,ok=True,compared=428)
    check(read('../../dist/gate-v24'),artifact_sha256=v.PIN,ok=True,compared=429)
    g=graph()
    assert json.loads(json.dumps(g,default=sorted))==out('anatomy25')
    check(g,unchanged=1220,introduced_state=[],added=[],
          changed=['CartGate.payment_warning','CartLines.field_answer','HrCore.check_duties','Runtime.act'])
    check(g['after'],bytes=894334,sha256=PIN,usable=5665)
    return dict(freeze=v.BASE,**identity('base'),changed=g['changed'],added=g['added'],unchanged=g['unchanged'],
                methods=len(g['after']['methods']),fields=len(g['after']['fields']),environment=len(g['after']['env']))


def protection():
    modes={'pilot-preserve':['S','P','E','SPE','SPEAGDBYKRNT'],'preserve':['SPAGDBYKRNQT'],'final-preserve':[ARM]}
    result={}
    for file,codes in modes.items():
        data=out(file)
        for k,n in [('closure15',578),('reserve15',226)]:
            report=data[k]
            assert set(report)=={'base',*codes}
            expected=read('../v15-plan/out/'+k)['arms']['KOTUCL']['digest']
            for code,r in report.items():
                check(r,n=n,sha256=identity(code)['sha256'])
                if k=='reserve15' and 'E' in code:
                    assert r['digest']!=expected and list(r['delta'])==['timing/paid/typed/6/standard/']
                    one=next(iter(r['delta'].values()))
                    assert one['before']['prefix']==one['after']['prefix']
                    assert one['before']['actions'][-1]=='pay_now' and one['after']['actions'][-1]=='skip_sale'
                else:
                    check(r,digest=expected,delta={})
            result[k]=n
    return result


def carry():
    from batch25 import tasks
    names=dict(tasks('unused'))
    assert len(names)==77,len(names)
    same=0
    for k in names:
        data=out(k)
        if k.startswith('kept-') and k!='kept-timing':
            check(data,identical=k not in ('kept-extended22','kept-intersections'),sha256=PIN,panel=k[5:])
            same+=int(data['identical'])
            assert len(data['result_sha256'])==64
            if 'trial' in data:
                assert sha256(json.dumps(data['trial'],sort_keys=True).encode()).hexdigest()==data['result_sha256']
    width=out('width25')
    check(width['arms'][ARM]['totals'],n=120,valid=20,adverse=0,changed=0,done=120,requests=1140)
    assert width['arms'][ARM]==dict(width['arms']['base'],sha256=PIN)
    old=out('kept-extended22')['trial']
    assert old['inputs']==width['inputs']
    assert dict(old['arms'][ARM],pending={})==width['arms'][ARM]
    prev=read('../v24-plan/out/width24')['arms']['CFLTG']
    assert old['arms'][ARM]['observations']==prev['observations'] and len(prev['pending'])==60
    paths,reach=out('paths25'),out('reach25')
    for d in (paths,reach):
        check(d,base=v.PIN,trial=PIN)
        assert d['summary']==out('history-'+ARM)['summary']
    check(paths['totals']['credited/order'],repeat_episodes=17,repeat_edited=10,repeat_same=7,repeat_exact=0)
    check(reach['counts'],boundaries=9,contacts=217,last_pending=5)
    assert reach['callers']=={'send/within/ask_next':217}
    overlap=out('overlap25')
    check(overlap['base']['totals'],allowed=41,lost=0,n=153,requests=1363,risks=10)
    check(overlap[ARM]['totals'],allowed=41,lost=0,n=153,requests=1363,risks=4,changed=6)
    assert overlap[ARM]['agent']==PIN
    for code in ('integer','both'):
        check(overlap[code]['totals'],allowed=41,lost=0,n=153,requests=1367,risks=0,changed=11)
    assert overlap['extend']['totals']==overlap[ARM]['totals']
    old=out('kept-intersections')['trial']
    for code in ('base',ARM):
        assert old[code]['residual']==overlap[code]['residual']
        check(old[code]['totals'],n=153,requests=1363,permitted=41,changed_permitted=0,added_open=0,extra_calls=0)
    assert len(old[ARM]['changes'])==6
    for row in old[ARM]['changes']:
        assert row['before']==row['after']+['pay_now'] and not row['prior'] and not row['finished']
    assert {r['probe'] for r in old[ARM]['changes']}=={f'{k}/{edit}' for k in ('gone','exit','except') for edit in ('same','twice')}
    assert set(overlap[ARM]['residual'])=={k+'/text_step' for k in ('capture','accepted','identifier','gone')}
    refresh=out('carryprice25')
    check(refresh[ARM],n=108,sha256=PIN,changes={},digest=refresh['base']['digest'])
    return dict(identical=same,jobs=len(names),paths=paths['totals']['credited/order'],reach=reach['counts'],
                risks={k:r['totals'] for k,r in overlap.items()},residual=overlap[ARM]['residual'])


def historical():
    window,edits,stages=map(out,('window25','edit25','window25a'))
    for data in (window,edits,stages):
        check(data,base=v.PIN,trial=PIN)
        assert len(data['tasks'])==540 and data['tasks'].keys()==window['tasks'].keys()
    assert window==dict(read('../v24-plan/out/window24'),base=v.PIN,trial=PIN)
    assert edits==dict(read('../v24-plan/out/edit24'),base=v.PIN,trial=PIN)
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
    post=out('post25')
    assert post[ARM]==dict(post['base'],sha256=PIN)
    for code,gained,added,extra,reads in [('base',0,0,0,0),('blind',14,8,48,0),('one',12,4,54,22),('two',8,1,47,33)]:
        check(post[code]['totals'],n=48,done=48,valid=7+gained,gained=gained,wrong=added,lost=0,added=added,actions=extra,reads=reads)
    one,two=[post['two']['rows']['delayed/9/'+k] for k in ('True','False')]
    assert one['wire']==two['wire'] and one['wrong'] and two['valid']
    detail=out('detail25')
    assert detail[ARM]==dict(detail['base'],sha256=PIN)
    check(detail['spare']['totals']['empty'],lost=5,added=1,reads=10)
    check(detail['force']['totals']['live'],lost=3,reads=16)
    return dict(alternatives=bad,edits=stats,windows=window['groups'],stages=stages['groups'],lost_by_slots=dict(lost_slots),
                post={k:r['totals'] for k,r in post.items()})


def controls():
    sys.path.insert(0,str(v.HERE))
    from batch25 import units
    import probe25 as probe
    from screen25 import PILOTS
    from counter25 import ARMS
    records={}
    def compare(result,base):
        for code,r in result.items():
            check(r,**identity(code))
            rows=base|r['changes']
            assert rows.keys()==base.keys()
            check(r,**probe.p.compare(rows,base))
    def accept(name,data,unit):
        base=data['base'].get('rows') or probe.original(name)
        compare(data,base)
        r=data[ARM]
        if unit:
            assert r['changes']==data[unit]['changes'],name
        else:
            assert not r['changes'],(name,len(r['changes']))
        amounts=r['totals']
        check(amounts,lost=0,added=0,new_open=0,ungraded=0,extra=3 if name=='words' else 0)
        assert amounts['bad_rewrite']<=data['base']['totals']['bad_rewrite']
        extra=[]
        for k,t in r['changes'].items():
            b=base[k]
            assert not t.get('false_message',t.get('bad_claim',False)) or b.get('false_message',b.get('bad_claim',False))
            if t.get('calls',t.get('requests',0))>b.get('calls',b.get('requests',0)):
                extra.append(k)
                assert t['calls']==b['calls']+1 and round(t['usd']-b['usd'],7)==0.00015
                assert b['wrong'] and not t['wrong'] and t['wire']==[b['wire'][0],['decline',{}]]
        assert sorted(extra)==(['defer/4','refuse/4','suspend/4'] if name=='words' else [])
        records[name]=dict(before=data['base']['totals'],after=amounts,extra=extra)
        return base
    for name,unit in units():
        data=out(name)
        base=accept(name,data,unit)
        assert set(data)=={'base',*probe.paired([x for x in (ARM,unit) if x])}
        if name in PILOTS or name in ARMS:
            pilot=out('pilot-'+name)
            assert set(pilot)=={'base',*(PILOTS|ARMS)[name].split()}
            assert pilot['base']==data['base']
            compare(pilot,base)
            for code in data.keys() & pilot.keys():
                assert data[code]==pilot[code]
    base=probe.original('new-prices')
    internal={k:r for k,r in out('new-prices')[ARM]['changes'].items() if r['wire']==base[k]['wire']}
    assert len(internal)==24
    flags=Counter()
    for k,t in internal.items():
        b=base[k]
        assert dict(t,seen=[])==dict(b,seen=[])
        for x,y in zip(b['seen'],t['seen'],strict=True):
            if x==y:continue
            diff=tuple(sorted(key for key in y if x[key]!=y[key]))
            flags[diff]+=1
            assert not x['pending'] and y['pending']
            if 'stale' in diff:
                assert k=='gone/ordinary/consent_lost' and not x['stale'] and y['stale']
            if 'block' in diff:
                assert x['block']=='required step pending' and y['block']=='order not verified'
    assert flags==Counter({('pending',):30,('pending','stale'):1,('block','pending','stale'):1})
    for name,pilots in [('final-questions',['pilot-questions','revised-questions','questions']),('prompt',['pilot-prompt'])]:
        target=out(name)
        base=accept(name,target,'AGDBYKRNQH')
        for label in pilots:
            pilot=out(label)
            compare(pilot,base)
            assert pilot['base']==target['base']
    for name,old,risks,valid,wrong in [
            ('new-items',20,8,28,0),('new-compounds',4,0,6,0),('additional',7,0,9,0),('buyer',11,0,13,0),
            ('words',11,20,25,1),('new-prices',84,12,84,0),('receipts',78,22,78,8),('extra-price',60,0,60,0),
            ('new-offers',7,3,7,0),('extra-shade',14,2,14,0),('offers',18,10,18,2),
            ('final-questions',32,48,32,18),('prompt',40,54,40,14)]:
        check(records[name]['before'],valid=old,wrong=risks)
        check(records[name]['after'],valid=valid,wrong=wrong)
    for name,code,metric,n in [
            ('new-items','U','lost',12),('new-items','X','added',2),('words','A','added',8),
            ('words','X','added',12),('questions','AGDBYKRN','lost',8),('prompt','SPAGDBYKRNQT','lost',12),
            ('questions','AGDBYKRN','ungraded',16),('prompt','SPAGDBYKRNQT','ungraded',4),
            ('new-prices','W','ungraded',12),('extra-price','W','ungraded',12),('receipts','W','ungraded',4),
            ('new-offers','V','lost',7),('extra-shade','V','lost',14),('offers','V','lost',18)]:
        assert out('pilot-'+name)[code]['totals'][metric]==n,(name,code)
    for code,wrong in [('S',18),('P',12),('E',14),('SP',8),('SPE',0)]:
        check(out('pilot-receipts')[code]['totals'],wrong=wrong,valid=78)
    assert len(out('carryprice25')['W']['preserved_changed'])==12
    return records


def verify():
    files={str(f.relative_to(v.HERE)):sha256(f.read_bytes()).hexdigest()
           for pattern in ('*.py','out/*.json') for f in v.HERE.glob(pattern) if f.name!='verified.json'}
    pilot='SPAGDBYKRNQT'
    return dict(frozen=freeze(),retained=retained(ARM),selected=ARM,identity=identity(ARM),audit=audit(ARM,PIN),
                rejected=dict(retained=retained(pilot),audit=audit(pilot,identity(pilot)['sha256'])),
                protected=protection(),panels=controls(),carry=carry(),historical=historical(),files=files)


if __name__=='__main__':print(json.dumps(verify(),indent=2,sort_keys=True))
