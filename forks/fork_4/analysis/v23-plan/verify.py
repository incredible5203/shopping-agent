"""Verify the v22 freeze, each retained trial and the evidence for the v23 decision."""
from collections import Counter
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from anatomy23 import ARM, PIN, graph, v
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
    hist = read('../v22-build/out/history-source')
    assert out('history-'+arm) == dict(hist, sha256=info['sha256'])
    check(hist['summary'], replayed=74, exact=65, credited_exact=44, changed=0)
    old = read('../v22-build/out/source')['checks']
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
    assert g['compared']>=426
    assert g['similarity'] and 900000-info['bytes']-1==info['usable']>=0
    scan = out('originality-'+arm)
    check(scan, sha256=pin, bytes=info['bytes'], static_checks_pass=True)
    check(scan['team'], unique_unexplained_matches=0)
    assert scan['team']['comparisons']>=116 and scan['team']['distinct_peer_hashes']>=100
    check(scan['delta'], added_or_changed_without_static_path=[], new_self_method_collisions=[], newly_unreachable=[])
    assert scan['delta']['reach']['candidate']==[1377]*2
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
    assert v.c.git('0e1f59f1162fefcbc0d239f1750634307ff079a2','agent.py')==raw
    for name in ('agent.py','dist/agent.py'):
        assert v.c.git('a7fc97c79e0c0c3899c9cf3d1950e57c16d0cdfe',name)==raw
    for name in ('agent.py','dist/agent.py','agent_v22.py','agent_v22.json','dist/gate-v22.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    check(read('../v22-build/out/build'),artifact_sha256=v.PIN,ok=True)
    g=graph()
    assert json.loads(json.dumps(g,default=sorted))==out('anatomy23')
    check(g,unchanged=1218,introduced_state=['pending_key','waiting_field'],added=[],
          changed=['CartGate.message_evidence','CartGate.stale_checkout','HrCore.check_duties','Loom.run','Runtime.act'])
    check(g['after'],bytes=889890,sha256=PIN,usable=10109)
    return dict(freeze=v.BASE,**identity('base'),changed=g['changed'],unchanged=g['unchanged'],
                methods=len(g['after']['methods']),fields=len(g['after']['fields']),environment=len(g['after']['env']))


def carry():
    from batch23 import tasks
    names=dict(tasks('unused'))
    assert len(names)==50
    for k in names:
        data=out(k)
        if k.startswith('kept-') and k!='kept-timing':
            check(data,identical=True,control=v.PIN,sha256=PIN,panel=k[5:])
            assert len(data['result_sha256'])==64
    paths,reach=out('paths23'),out('reach23')
    for d in (paths,reach):
        check(d,base=v.PIN,trial=PIN)
        assert d['summary']==out('history-'+ARM)['summary']
    check(paths['totals']['credited/order'],repeat_episodes=17,repeat_edited=10,repeat_same=7,repeat_exact=0)
    check(reach['counts'],boundaries=9,contacts=217,last_pending=5)
    assert reach['callers']=={'send/within/ask_next':217}
    overlap=out('overlap23')
    assert overlap[ARM]==dict(overlap['base'],agent=PIN)
    check(overlap[ARM]['totals'],allowed=41,lost=0,n=153,requests=1363,risks=10)
    check(overlap['both']['totals'],risks=0,changed=11,requests=1367)
    return dict(identical=35,paths=paths['totals']['credited/order'],reach=reach['counts'],residual=overlap[ARM]['residual'])


def opportunities():
    w=out('window23')
    check(w,base=v.PIN,trial=PIN)
    old=read('../v22-plan/out/evidence22')['tasks']
    assert old.keys()==w['tasks'].keys() and len(old)==540
    for k,r in w['tasks'].items():
        check(old[k],group=r['group'],approval=r['approval'],lines=r['lines'])
        if r['group']=='empty' and r['approval']:check(old[k],remaining=1,edited=False,consent=False)
        if 'feasible' in r:
            win=r['feasible']
            assert win['i']+win['left']==55 and win['left']>=win['edits']+win['ask']+1
            assert win['messages']>=win['ask'] and win['i']>=r['proved']['i']
    for group,n,proof,room,early in [('correct_order',280,280,280,278),('correct_decline',80,0,0,0),
            ('empty',40,40,40,40),('fit',25,25,22,15),('mismatch',7,7,6,4),('item_or_quantity',108,95,95,95)]:
        check(w['groups'][group],n=n,proved=proof,feasible=room,early=early,short=0)
    check(w['groups']['empty'],multi=38,approval=39)
    detail=out('detail23')
    assert detail[ARM]==dict(detail['base'],sha256=PIN)
    for code,row in detail.items():
        check(row,sha256=v.PIN if code=='base' else PIN)
        assert all(t['n']==t['done']==18 for t in row['totals'].values())
    check(detail['spare']['totals']['live'],lost=0,wrong=3,gained=1,reads=10)
    check(detail['spare']['totals']['empty'],lost=5,added=1,reads=10)
    check(detail['spare']['totals']['cached'],lost=0,added=0,valid=10,wrong=8,reads=10)
    check(detail['force']['totals']['live'],lost=3,reads=16)
    return w['groups']


def controls():
    import probe23 as probe
    data={}
    # n, completions, initial successes and errors, final successes and errors, calls, gross extra calls.
    expected={
        'final-checkout':(232,200,64,30,64,0,2124,0),
        'final-payment':(76,60,20,1,20,0,772,0),
        'final-charge':(39,24,9,10,9,0,369,0),
        'final-new-payments':(42,32,10,8,10,0,374,0),
        'final-authorization':(30,30,2,0,2,0,252,0),
        'final-new-permission':(30,28,4,0,6,0,284,0),
        'final-claims':(16,16,4,2,4,0,94,0),
        'final-opening22':(36,36,12,4,13,2,226,0),
        'final-new-products':(22,22,11,0,11,0,130,0),
        'final-new-offers':(8,8,1,0,1,0,58,0),
        'fresh-payment':(180,105,25,71,25,5,1680,0),
        'fresh-product':(48,48,2,28,4,4,273,14),
        'fresh-shade':(30,30,8,6,8,0,225,0),
        'fresh-consent':(66,66,4,0,12,0,623,9),
    }
    for name in list(expected)+['checkout','payment','charge','new-payments','authorization','new-permission','claims','opening22','opening-guard']:
        results=out(name)
        fresh=name.startswith('fresh-')
        base=results['base']['rows'] if fresh else probe.original('opening22' if name=='opening-guard' else name.removeprefix('final-'))
        for code,result in results.items():
            check(result,**({'sha256':identity(code)['sha256']} if fresh else identity(code)))
            rows=base|result['changes']
            assert rows.keys()==base.keys()
            check(result,**probe.compare(rows,base))
        if name not in expected:continue
        n,done,old,bad,valid,wrong,calls,extra=expected[name]
        check(results['base']['totals'],n=n,valid=old,wrong=bad,done=done)
        final=results[ARM]
        check(final['totals'],n=n,done=done,valid=valid,wrong=wrong,calls=calls,extra=extra,
              lost=0,added=0,new_open=0,ungraded=0,false_message=0,bad_rewrite=0)
        data[name]=dict(before=results['base']['totals'],after=final['totals'])
        if fresh:
            isolated={'fresh-payment':'CNSEL','fresh-product':'FHIK','fresh-shade':'T','fresh-consent':'Y'}[name]
            assert results[isolated]['changes']==final['changes']
            for k,row in final['changes'].items():
                inc=row['calls']-base[k]['calls']
                if inc<=0:continue
                if name=='fresh-product':
                    assert inc==1 and base[k]['wrong'] and not row['edit'] and row['wire'][-1][0]=='decline'
                else:
                    assert name=='fresh-consent' and k in ('price/plain/4','price/plain/9','quantity/plain/9') and inc==3
                    assert not any(w[0]=='checkout' for w in row['wire'])
    for name,arm,metric,expected in [
        ('checkout','N','wrong',10),('checkout','S','wrong',20),('checkout','E','wrong',30),
        ('checkout','NS','wrong',0),('checkout','U','new_open',10),('charge','NS','wrong',4),
        ('charge','NSE','wrong',0),('new-permission','G','added',2),('fresh-consent','A','added',8),
        ('fresh-consent','D','added',4),('fresh-product','F','wrong',20),('fresh-product','JHI','lost',1),
        ('fresh-shade','W','lost',7),('fresh-payment','X','ungraded',12),('fresh-payment','CNSE','wrong',8),
        ('fresh-payment','CNSER','wrong',6)]:
        assert out(name)[arm]['totals'][metric]==expected,(name,arm)
    d=out('carryprice23')
    for k,r in d.items():check(r,n=108,sha256=identity(k)['sha256'])
    check(d[ARM],changes={},digest=d['base']['digest'])
    assert len(d[ARM+'R']['preserved_changed'])==len(d[ARM+'R']['changes'])==6
    return data


def verify():
    files={str(f.relative_to(v.HERE)):sha256(f.read_bytes()).hexdigest()
           for pattern in ('*.py','out/*.json') for f in v.HERE.glob(pattern) if f.name!='verified.json'}
    return dict(frozen=freeze(),retained={k:retained(k) for k in ('CNSEDTFHI',ARM)},
                selected=ARM,identity=identity(ARM),audit=audit(ARM,PIN),carry=carry(),
                historical=opportunities(),panels=controls(),files=files)


if __name__=='__main__':print(json.dumps(verify(),indent=2,sort_keys=True))
