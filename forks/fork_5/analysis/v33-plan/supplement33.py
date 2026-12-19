"""Verify independent contrasts, retained feedback and explicit rejected cases."""
import csv,io
from collections import Counter

def contrasts(v):
    summary={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('policy arm case v32 proposed contact_before contact_after wrong_edit_before wrong_edit_after first_request steps_delta models_delta paid_delta order_before order_after'.split())
    n=0
    for policy in ('rigid','revise'):
        def load(arm):return v.read(f'cross/{policy}-{arm}.json.xz')
        base=load('v32')
        assert len(base)==224
        report=summary[policy]={'v32':v.measures(base)}
        for arm in ('XA','XB','XAB','XLAB','XAC','XBC','XABC',v.FINAL):
            trial=load(arm)
            assert base.keys()==trial.keys()
            results=report[arm]=dict(**v.measures(trial),changes=v.outcome(base,trial),cases={})
            for k,r in trial.items():
                a=base[k]
                v.stable(a,r)
                assert a['inventory']==r['inventory'] and a['test_input']==r['test_input']
                assert not r['unknown'] and not r['fees'] and not r['stray_writes']
                assert r['steps']<=r['limit'] and len(r['terminal'])==1 and r['paid']<=48855
                x,y=a['result'],r['result']
                results['cases'].setdefault(k.split('/')[0],Counter())[x+' to '+y]+=1
                if arm in ('XAC','XBC','XABC',v.FINAL):
                    assert x not in ('correct','held') or (x==y and r==a),(arm,k,x,y)
                    assert not r['bad_contact'] or a['bad_contact']
                    assert not r['bad_edit'] or a['bad_edit']
                    assert not r['declined'] or not r['actual']
                    assert not r['actual'] or r['actual']==a['actual'] or r['actual']==r['expected']
                    if y in ('correct','held') and x!=y:assert r['complete'] and r['contact_ok'] and not r['bad_edit']
                    assert y!='wrong' or x=='wrong'
                    if r['contacts'] and r['contacts']!=a['contacts']:assert r['contact_ok']
                table.writerow([policy,arm,k,x,y,a['contacts'],r['contacts'],int(a['bad_edit']),int(r['bad_edit']),
                                v.change(a,r),r['steps']-a['steps'],len(r['models'])-len(a['models']),r['paid']-a['paid'],
                                a['actual'],r['actual']])
                n+=1
        assert load('XABC')==load(v.FINAL)
    assert summary['revise']['XA']['changes']['correct to wrong']==12
    assert summary['rigid']['XB']['changes']['held to miss']>0
    v.outputs('contrast.csv',buf.getvalue())
    return dict(n=n,panels=summary)

def branches(v):
    scores=v.read('evidence.json.xz')
    counts={}
    for arm,records in scores.items():
        assert len(records)==32
        counts[arm]={}
        for key,row in records.items():
            events=row['events']
            phases=Counter(e['method'] for e in events)
            attempts=[e for e in events if e['method']=='act' and e['args'].get('cursor')]
            rejected=[e for e in attempts if not e['sent']]
            counts[arm][key]=dict(internal_denials=len(rejected),sent=len(attempts)-len(rejected),
                                  changes=sum(bool(e.get('decision')) for e in events if e['method']=='reconsider_edit'),
                                  phases=phases)
    base,result=counts['v32'],counts[v.FINAL]
    key='repeat33/lookup/1/0/pair'
    assert base[key]['internal_denials']>result[key]['internal_denials']>0 and result[key]['sent']==0
    key='facts33/exact/yes/1/one/revise/approve'
    assert base[key]['changes']==0 and result[key]['changes']==1
    return counts
