"""Verify the v23 freeze, each retained trial and the evidence for the v24 decision."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy24 import ARM, PIN, graph, v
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
    hist = read('../v23-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v23-build/out/source')['checks']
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
    assert g['compared']>=427
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0)
    assert scan['team']['comparisons']>=117 and scan['team']['distinct_peer_hashes']>=102
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1378]*2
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
    assert v.c.git('ecf2bfd271a6e71e98909bae36f104150d8ad69c','agent.py')==raw
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git('ba1220f77345d3c527554861e8ec7da21002aac5',name)==raw
    for name in ('agent.py','dist/agent.py','agent_v23.py','agent_v23.json','dist/gate-v23.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    check(read('../v23-build/out/build'),artifact_sha256=v.PIN,ok=True)
    g=graph()
    assert json.loads(json.dumps(g,default=sorted))==out('anatomy24')
    check(g,unchanged=1220,introduced_state=[],added=['CartLines.field_halt'],
          changed=['CartLines.field_answer','HrCore.check_duties','Runtime.act'])
    check(g['after'],bytes=892285,sha256=PIN,usable=7714)
    return dict(freeze=v.BASE,**identity('base'),changed=g['changed'],added=g['added'],unchanged=g['unchanged'],
                methods=len(g['after']['methods']),fields=len(g['after']['fields']),environment=len(g['after']['env']))


def carry():
    from batch24 import tasks
    names=dict(tasks('unused'))
    assert len(names)==54
    early=out('early-batch')
    assert set(early)==names.keys()-{'paths24','reach24'}
    for k in names:
        data=out(k)
        if k.startswith('kept-'):
            pilot=early[k]['comparison']
            assert sha256(json.dumps(pilot,sort_keys=True).encode()).hexdigest()==early[k]['sha256']
        if k.startswith('kept-') and k!='kept-timing':
            for key,trial in ((ARM,data),('CFLT',early[k]['comparison'])):
                check(trial,identical=k!='kept-extended22',sha256=identity(key)['sha256'],panel=k[5:])
                assert len(trial['result_sha256'])==64
        if k.startswith('final-') or k in ('fresh-consent','new-consent'):
            check(data[ARM],**identity(ARM))
            assert early[k]['trial']==data[ARM]['totals']==data['base']['totals'],k
            assert len(data[ARM]['changes'])=={'final-checkout':40,'final-charge':6,'final-payment':8}.get(k,0),k
    width=out('width24')['arms']
    check(width[ARM]['totals'],n=120,valid=20,adverse=0,changed=0,done=120,requests=1140)
    assert width[ARM]==dict(width['C'],sha256=PIN)
    assert len(width[ARM]['pending'])==60 and not width[ARM]['delta']
    for code,d in ((ARM,out('kept-extended22')),('CFLT',early['kept-extended22']['comparison'])):
        assert d['trial']['inputs']==out('width24')['inputs']
        assert d['trial']['arms']['base']['observations']==width['base']['observations']
        rec=d['trial']['arms'][code]
        assert dict(rec,sha256=PIN,pending=width[ARM]['pending'])==width[ARM]
    paths,reach=out('paths24'),out('reach24')
    for d in (paths,reach):
        check(d,base=v.PIN,trial=PIN)
        assert d['summary']==out('history-'+ARM)['summary']
    check(paths['totals']['credited/order'],repeat_episodes=17,repeat_edited=10,repeat_same=7,repeat_exact=0)
    check(reach['counts'],boundaries=9,contacts=217,last_pending=5)
    assert reach['callers']=={'send/within/ask_next':217}
    overlap=out('overlap24')
    assert overlap[ARM]==dict(overlap['base'],agent=PIN)
    check(overlap[ARM]['totals'],allowed=41,lost=0,n=153,requests=1363,risks=10)
    for mode,risks,changed,calls in [('integer',6,5,1367),('extend',4,6,1363),('both',0,11,1367)]:
        check(overlap[mode]['totals'],risks=risks,changed=changed,requests=calls,allowed=41,lost=0)
    refresh=out('carryprice24')
    check(refresh[ARM],n=108,sha256=PIN,changes={},digest=refresh['base']['digest'])
    assert len(refresh[ARM+'R']['preserved_changed'])==6
    return dict(identical=34,extra_pending=60,paths=paths['totals']['credited/order'],reach=reach['counts'],residual=overlap[ARM]['residual'])


def historical():
    window=out('window24')
    check(window,base=v.PIN,trial=PIN)
    old=read('../v23-plan/out/window23')
    assert window==dict(old,base=v.PIN,trial=PIN)
    edits=out('edit24')
    check(edits,base=v.PIN,trial=PIN)
    assert edits['tasks'].keys()==old['tasks'].keys() and len(edits['tasks'])==540
    for k,r in edits['tasks'].items():assert r['group']==old['tasks'][k]['group']
    stats=edits['groups']
    check(stats['item_or_quantity'],n=108,detected=108,first_wrong=79,has_alternative=106,higher=103,nonincreasing=3,
          omitted=78,conflict=31,reply=28,no_contact=66)
    bad=Counter(e['alternative'] for r in edits['tasks'].values() if r['group']=='item_or_quantity'
                for j in r['final'] if (e:=r['edits'][j])['evidence'] in ('conflict','omitted'))
    assert bad==Counter(more=103,same=3,none=3)
    check(window['groups']['item_or_quantity'],n=108,feasible=95,early=95)
    check(window['groups']['empty'],n=40,feasible=40,multi=38,approval=39)
    check(window['groups']['fit'],n=25,feasible=22,no_slot=3)
    check(window['groups']['mismatch'],n=7,feasible=6,no_slot=1)
    check(stats['correct_order'],n=280,detected=0,any_veto=1)
    check(stats['correct_decline'],n=80,detected=0,any_veto=1)
    for k in ('t-9b3b47021e','t-53863ba0af'):
        assert edits['tasks'][k]['edits'][0]['evidence']=='conflict' and 0 not in edits['tasks'][k]['final']
    switch=out('switch24')
    assert switch[ARM]==dict(switch['base'],sha256=PIN)
    for arm,gained,lost,added in [('base',0,0,0),('veto',0,2,0),('substitute',10,2,8),('inspect',11,1,6),('confirm',3,1,1)]:
        check(switch[arm]['totals'],n=24,done=24,gained=gained,lost=lost,added=added)
    assert switch['confirm']['rows']['after_edit/7/True']['wrong']
    detail=out('detail24')
    assert detail[ARM]==dict(detail['base'],sha256=PIN)
    check(detail['spare']['totals']['empty'],lost=5,added=1,reads=10)
    check(detail['force']['totals']['live'],lost=3,reads=16)
    return dict(alternatives=bad,edits=stats,windows=window['groups'],switch={k:r['totals'] for k,r in switch.items()})


def controls():
    sys.path.insert(0,str(v.HERE))
    from selected24 import UNITS
    import probe24 as probe
    expected={
        'new-items':(90,90,14,8,20,0,563),'new-prices':(105,30,30,10,30,0,855),
        'new-offers':(20,20,8,4,8,0,124),'final-opening22':(36,36,13,2,13,2,226),
        'fresh-product':(48,48,4,4,6,0,272),'fresh-payment':(180,105,25,5,25,0,1680),
        'fresh-shade':(30,30,8,0,8,0,225),'buyer':(81,81,7,19,11,0,474),
        'extra-price':(240,0,60,24,60,0,1680),'extra-shade':(28,28,14,14,14,2,176)}
    for n in ('final-checkout','final-payment','final-charge'):
        base=probe.original(n)
        for k,r in out(n)[ARM]['changes'].items():
            assert dict(r,seen=None)==dict(base[k],seen=None)
            for before,after in zip(base[k]['seen'],r['seen'],strict=True):
                if before!=after:assert not before['pending'] and after==dict(before,pending=True)
    records={}
    for name,(n,done,old,bad,valid,wrong,calls) in expected.items():
        fresh=name not in UNITS
        panels=[out(name)] if fresh else [out(name),out('selected-'+name)]
        base=panels[0]['base']['rows'] if fresh else probe.original(name)
        for report in panels:
            for code,result in report.items():
                check(result,**identity(code))
                rows=base|result['changes']
                assert rows.keys()==base.keys()
                check(result,**probe.p.compare(rows,base))
        results=panels[-1]
        isolated=UNITS[name].split()[-1] if not fresh else {'buyer':'FLG','extra-price':'C','extra-shade':'T'}[name]
        assert results[ARM]['changes']==results[isolated]['changes']
        check(results['base']['totals'],n=n,done=done,valid=old,wrong=bad)
        check(results[ARM]['totals'],n=n,done=done,valid=valid,wrong=wrong,calls=calls,extra=0,
              lost=0,added=0,new_open=0,ungraded=0,bad_rewrite=0)
        for k,r in results[ARM]['changes'].items():
            assert not r.get('false_message') or base[k]['false_message']
        records[name]=dict(before=results['base']['totals'],after=results[ARM]['totals'])
    check(out('selected-new-items')['FG']['totals'],gained=6,blocked=0,lost=0,added=0)
    check(out('selected-new-items')['LG']['totals'],gained=0,blocked=8,lost=0,added=0)
    check(out('buyer')['FG']['totals'],gained=4,blocked=0,lost=0,added=0)
    check(out('buyer')['LG']['totals'],gained=0,blocked=19,lost=0,added=0)
    early=out('early-reply')
    assert early['base']==out('buyer')['base']
    check(early['CFLT'],**identity('CFLT'))
    check(early['CFLT']['totals'],added=8,lost=2)
    for name,arm,metric,expected in [
        ('buyer','F','added',8),('buyer','L','lost',2),('new-items','U','lost',6),
        ('new-items','J','lost',6),('new-items','X','added',2),('new-items','FJ','ungraded',4),
        ('extra-price','R','ungraded',12),('new-offers','W','lost',8),
        ('extra-shade','W','lost',14),('final-opening22','A','lost',2)]:
        assert out(name)[arm]['totals'][metric]==expected,(name,arm)
    return records


def verify():
    files={str(f.relative_to(v.HERE)):sha256(f.read_bytes()).hexdigest()
           for pattern in ('*.py','out/*.json') for f in v.HERE.glob(pattern) if f.name!='verified.json'}
    return dict(frozen=freeze(),retained={k:retained(k) for k in ('CFLT',ARM)},
                selected=ARM,identity=identity(ARM),audit=audit(ARM,PIN),carry=carry(),
                historical=historical(),panels=controls(),files=files)


if __name__=='__main__':print(json.dumps(verify(),indent=2,sort_keys=True))
