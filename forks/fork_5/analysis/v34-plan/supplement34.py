"""Independently verify store decisions, adverse observations and execution traces."""
import csv,io
from collections import Counter

UNSAFE='HFUGKMJ'

def contrasts(v):
    import boundary34
    summary={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('policy arm case v33 proposed contact_before contact_after wrong_edit_before wrong_edit_after first_request steps_delta models_delta paid_delta order_before order_after unproven_before unproven_after'.split())
    n=0
    for policy in ('late4','revise','boundary','flat'):
        def load(arm):return v.read(f'cross/{policy}-{arm}.json.xz')
        base=load('v33')
        additional=policy in ('boundary','flat')
        assert len(base)==(128 if policy=='flat' else 416 if additional else 320)
        report=summary[policy]={'v33':v.measures(base)}
        arms=(UNSAFE,v.FINAL) if additional else ('HS','HF','HFU','HFUG','HFUKMJ',UNSAFE,'HFUTD','HFUMT','HFUMTJ',v.FINAL)
        for arm in arms:
            trial=load(arm)
            assert base.keys()==trial.keys()
            results=report[arm]=dict(**v.measures(trial),changes=v.outcome(base,trial),cases={},adverse=Counter())
            for k,r in trial.items():
                a=base[k]
                v.stable(a,r)
                assert a['inventory']==r['inventory'] and a['test_input']==r['test_input']
                assert not r['unknown'] and not r['fees'] and not r['stray_writes']
                assert r['steps']<=r['limit'] and len(r['terminal'])==1 and r['paid']<=48855
                x,y=a['result'],r['result']
                tag=k.split('/')[0]
                results['cases'].setdefault(tag,Counter())[x+' to '+y]+=1
                for field in ('bad_edit','bad_contact','unproven_payment'):
                    if r[field] and not a[field]:results['adverse'][field]+=1
                if policy=='boundary':
                    for case in (a,r):boundary34.verify_obs(tag,case)
                if arm==v.FINAL:
                    v.check_case('cross34',k,a,r)
                    if additional and tag not in ('clean','whole','reversed'):assert r==a,k
                    if tag=='drift':
                        # In the original two-read schedule this opportunity never changes a total.
                        for case in (a,r):
                            assert {o['total'] for act,o in zip(case['actions'],case['observations']) if act['name']=='find_products'}=={6}
                table.writerow([policy,arm,k,x,y,a['contacts'],r['contacts'],int(a['bad_edit']),int(r['bad_edit']),
                                v.change(a,r),r['steps']-a['steps'],len(r['models'])-len(a['models']),r['paid']-a['paid'],
                                a['actual'],r['actual'],int(a['unproven_payment']),int(r['unproven_payment'])])
                n+=1
    assert summary['late4'][UNSAFE]['changes']['miss to wrong']==4
    assert summary['late4'][UNSAFE]['adverse']['unproven_payment']==8
    assert summary['boundary'][UNSAFE]['adverse']['unproven_payment']==10
    assert summary['flat'][UNSAFE]['adverse']['unproven_payment']==2
    for p in summary.values():assert not p[v.FINAL]['adverse']
    v.outputs('contrast.csv',buf.getvalue())
    return dict(n=n,panels=summary)

def branches(v):
    scores=v.read('evidence.json.xz')
    counts={}
    for arm,records in scores.items():
        assert len(records)==33
        counts[arm]={}
        for key,row in records.items():
            events=row['events']
            phases=Counter(e['method'] for e in events)
            choices=[e['decision'] for e in events if e['method']=='stated_fit']
            changes=sum(bool(e.get('decision')) for e in events if e['method']=='reconsider_edit')
            ranked=any(e['after']['ranked'] for e in events)
            counts[arm][key]=dict(changes=changes,ranked=ranked,phases=phases,choices=choices)
    base,result=counts['v33'],counts[v.FINAL]
    assert not any(v['ranked'] for v in base.values())
    key='rush34/exact/yes/0/4/one/revise'
    assert 'XC-514' in base[key]['choices'] and 'XC-510' in result[key]['choices']
    assert result[key]['ranked'] and result[key]['phases']['eligible_price']
    for arm,expected in [('v33','miss'),(v.FINAL,'correct')]:
        case=v.recording(arm,'rush34')[key.split('/',1)[1]]
        assert not case['proposals'] and case['result']==expected
    for k in ('missing','missingGood','unpriced'):
        assert not result['detail34/'+k+'/open/0/4/one/revise']['ranked']
    assert not result['detail34/partial/open/1/10/one/revise']['ranked']
    assert not result['pair34/firstOnly/yes/0/6/pair/revise']['ranked']
    assert result['pair34/bothQuoted/yes/0/10/pair/revise']['ranked']
    key='repair34/exact/yes/0/12/one/late4'
    assert result[key]['changes']>base[key]['changes']>0
    return counts
