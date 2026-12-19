"""Verify actual paid items, remaining review, counterexamples and internal observations."""
import csv,io
from collections import Counter

STOP='HSWGCDR'
WORDS='HSWGCDQ'
OPEN='HSWGCD'

def contrasts(v):
    summary={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('policy arm case v34 proposed contact_before contact_after wrong_edit_before wrong_edit_after first_request steps_delta models_delta paid_delta order_before order_after unproven_before unproven_after votes_before votes_after'.split())
    n=0
    for policy,size in [('single',320),('double',320),('judgment',180),('extra',360),('implicit',240),('short',240)]:
        def load(arm):return v.read(f'cross/{policy}-{arm}.json.xz')
        base=load('v34')
        assert len(base)==size
        report=summary[policy]={'v34':v.measures(base)}
        arms={'extra':('HR',STOP,OPEN,WORDS,v.FINAL),'implicit':(WORDS,v.FINAL),'short':(WORDS,v.FINAL)}.get(policy,
              ('HB','HSWG','HSWR','HSWGR',STOP,OPEN,WORDS,v.FINAL))
        for arm in arms:
            trial=load(arm)
            assert base.keys()==trial.keys()
            results=report[arm]=dict(**v.measures(trial),changes=v.outcome(base,trial),cases={},adverse=Counter(),different=0)
            for k,r in trial.items():
                a=base[k]
                v.stable(a,r)
                assert a['inventory']==r['inventory'] and a['test_input']==r['test_input']
                assert not r['unknown'] and not r['fees'] and not r['stray_writes']
                assert r['steps']<=r['limit'] and len(r['terminal'])==1 and r['paid']<=48855
                x,y=a['result'],r['result']
                tag=k.split('/')[1 if policy in ('extra','implicit','short') else 0]
                results['cases'].setdefault(tag,Counter())[x+' to '+y]+=1
                results['different']+=r!=a
                for field in ('bad_edit','bad_contact','unproven_payment'):
                    if r[field] and not a[field]:results['adverse'][field]+=1
                if y=='wrong' and r['actual']!=a['actual']:results['adverse']['different_wrong']+=1
                if x in ('correct','held') and x!=y:results['adverse']['lost_'+x]+=1
                if arm==v.FINAL:
                    v.check_case('cross35',k,a,r)
                    if policy=='extra' or policy in ('implicit','short') and tag!='simple':assert r==a,k
                    if r!=a:assert r['complete'] and not r['bad_edit'] and not r['bad_contact'],k
                table.writerow([policy,arm,k,x,y,a['contacts'],r['contacts'],int(a['bad_edit']),int(r['bad_edit']),
                                v.change(a,r),r['steps']-a['steps'],len(r['models'])-len(a['models']),r['paid']-a['paid'],
                                a['actual'],r['actual'],int(a['unproven_payment']),int(r['unproven_payment']),len(a['votes']),len(r['votes'])])
                n+=1
    for arm in ('HR',STOP):
        assert summary['extra'][arm]['adverse']['lost_correct']==16
        assert summary['extra'][arm]['adverse']['lost_held']==8
    assert summary['extra'][OPEN]['adverse']['different_wrong']==64
    assert not summary['implicit'][WORDS]['adverse']
    assert summary['short'][WORDS]['adverse']['different_wrong']==128
    for p in summary.values():assert not p[v.FINAL]['adverse']
    regular=v.read('cross/judgment-'+OPEN+'.json.xz')
    early=v.read('cross/judgment-'+STOP+'.json.xz')
    skipped=Counter()
    for k,a in regular.items():
        r=early[k]
        if a['result']=='miss' and r['result']=='correct':
            assert len(a['votes'])==1 and not a['votes'][0]['reply']['ok'] and not r['votes']
            skipped[k.split('/')[-1]]+=1
    assert skipped=={'budget':12,'negative':12}
    v.outputs('contrast.csv',buf.getvalue())
    return dict(n=n,panels=summary,skipped=skipped)

def branches(v):
    scores=v.read('evidence.json.xz')
    prior=v.read('lexical.json.xz')
    assert scores['v34']==prior['v34']
    carry=v.read('carry.json')
    assert carry['v34']==carry[v.FINAL] and carry['v34']['after']!=carry['v34']['before']
    counts={}
    for arm,records in scores.items():
        assert len(records)==34
        counts[arm]={}
        for key,row in records.items():
            events=row['events']
            phases=Counter(e['method'] for e in events)
            choices=[e['decision'] for e in events if e['method']=='stated_fit']
            changes=sum(bool(e.get('decision')) for e in events if e['method']=='reconsider_edit')
            ranked=any(e['after']['ranked'] for e in events)
            conflicts=[e['decision'] for e in events if e['method']=='property_conflict' and e['input'][0]=='XC-514']
            counts[arm][key]=dict(changes=changes,ranked=ranked,phases=phases,choices=choices,conflicts=conflicts)
    base,result=counts['v34'],counts[v.FINAL]
    for key in ('fields35/detail/yes/0/4/one/revise','phrases35/padded/yes/0/4/one/revise','phrases35/twoWords/open/1/4/pair/revise'):
        assert 'XC-514' in base[key]['choices'] and 'XC-510' in result[key]['choices']
        assert not base[key]['ranked'] and result[key]['ranked'] and result[key]['phases']['eligible_price']
        assert base[key]['conflicts'][0] is None and result[key]['conflicts'][0] is True
        for arm,expected in [('v34','wrong'),(v.FINAL,'correct')]:
            group,case_id=key.split('/',1)
            case=v.recording(arm,group)[case_id]
            assert not case['proposals'] and case['result']==expected,(arm,key)
    for k in ('upperTop/open/0/4/one','sameKey/yes/1/10/pair','twin/open/0/4/one','missing/open/0/4/one','stale/yes/1/4/one','partial/yes/1/4/pair','seller/open/0/4/one'):
        assert not result['nuance35/'+k+'/revise']['ranked']
    for entries in scores.values():
        trace=entries['nuance35/sameKey/yes/1/10/pair/revise']['events']
        assert any(e['method']=='property_conflict' and e['input'][0]=='XC-514' and e['row']['detail']['glaze']=='glossy, matte' and e['decision'] is None for e in trace)
    assert result['retry35/detail/open/1/12/one/rigid']['changes']==36
    assert result['retry35/detail/cancel/0/12/pair/late8']['changes']==8
    return counts
