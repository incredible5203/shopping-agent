"""Verify actual paid items, remaining review, counterexamples and internal observations."""
import csv,io,extra37
from collections import Counter

def contrasts(v):
    summary={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('policy arm case v36 proposed contact_before contact_after wrong_edit_before wrong_edit_after first_request steps_delta models_delta paid_delta order_before order_after unproven_before unproven_after votes_before votes_after'.split())
    n=0
    for policy,size in [('single',320),('double',320),('judgment',240),('extra',256),('delayed',100)]:
        def load(arm):return v.read(f'cross/{policy}-{arm}.json.xz')
        base=load('v36')
        assert len(base)==size
        report=summary[policy]={'v36':v.measures(base)}
        arms={'judgment':('R','T','XPSF',v.FINAL),'delayed':('T',v.FINAL),
            'extra':tuple(a for a in extra37.ARMS if a!='v36')}.get(policy,('M','D','E','XPSF',v.FINAL))
        if policy not in ('judgment','delayed'):twins(base,policy=='extra')
        for arm in arms:
            trial=load(arm)
            assert base.keys()==trial.keys()
            if policy not in ('judgment','delayed') and arm==v.FINAL:twins(trial,policy=='extra')
            results=report[arm]=dict(**v.measures(trial),changes=v.outcome(base,trial),cases={},adverse=Counter(),different=0)
            for k,r in trial.items():
                a=base[k]
                v.stable(a,r)
                assert a['inventory']==r['inventory'] and a['test_input']==r['test_input']
                assert not r['unknown'] and not r['fees'] and not r['stray_writes']
                assert r['steps']<=r['limit'] and len(r['terminal'])==1 and r['paid']<=48855
                x,y=a['result'],r['result']
                tag=k.split('/')[0]
                results['cases'].setdefault(tag,Counter())[x+' to '+y]+=1
                results['different']+=r!=a
                for field in ('bad_edit','bad_contact','unproven_payment'):
                    if r[field] and not a[field]:results['adverse'][field]+=1
                if y=='wrong' and r['actual']!=a['actual']:results['adverse']['different_wrong']+=1
                if x in ('correct','held') and x!=y:results['adverse']['lost_'+x]+=1
                if a['votes'] and not r['votes'] and r['actual'] and a['votes'][0]['cart']==r['actual']:
                    results['adverse']['review_not_requested']+=1
                    if a['votes'][0]['reply'].get('ok') is False:results['adverse']['skipped_negative']+=1
                if arm==v.FINAL:
                    v.check_case('cross37',k,a,r)
                    if r!=a:assert r['complete'] and not r['bad_edit'] and not r['bad_contact'],k
                table.writerow([policy,arm,k,x,y,a['contacts'],r['contacts'],int(a['bad_edit']),int(r['bad_edit']),
                                v.change(a,r),r['steps']-a['steps'],len(r['models'])-len(a['models']),r['paid']-a['paid'],
                                a['actual'],r['actual'],int(a['unproven_payment']),int(r['unproven_payment']),len(a['votes']),len(r['votes'])])
                n+=1
    assert n==6664
    for p in summary.values():assert not p[v.FINAL]['adverse']
    for policy,arm,metric,expected in [
        ('single','M','different_wrong',8),('double','D','different_wrong',8),
        ('extra','XPSF','lost_correct',8),('extra','XPSV','lost_correct',4),
        ('judgment','R','review_not_requested',20),('judgment','R','skipped_negative',8),
        ('delayed','T','review_not_requested',100),('delayed','T','skipped_negative',40)]:
        assert summary[policy][arm]['adverse'][metric]==expected
    assert v.read('cross/delayed-v36.json.xz')==v.read('cross/delayed-'+v.FINAL+'.json.xz')
    votes={}
    for arm in ('v36','R','T',v.FINAL):
        counts=votes[arm]=Counter()
        for k,r in v.read(f'cross/judgment-{arm}.json.xz').items():
            counts[k.split('/')[-1]+'/'+str(len(r['votes']))+'/'+r['result']]+=1
    v.outputs('contrast.csv',buf.getvalue())
    return dict(n=n,panels=summary,votes=votes)

def twins(rows,extra=False):
    for left,right in [('opaque','concealed'),('repeated','hidden')] if extra else [('missing','hidden'),('null','concealed'),('supplier','supplierHidden'),('placeholder','placeholderHidden')]:
        cases=[k for k in rows if k.startswith(left+'/')]
        assert cases
        for k in cases:
            a,r=rows[k],rows[k.replace(left+'/',right+'/')]
            assert a['target_cart']!=r['target_cart'],k
            for field in ('test_input','inventory','observations','models','actions','actual','fees','terminal','contacts'):
                assert a[field]==r[field],(k,field)

def branches(v):
    scores=v.read('evidence.json.xz')
    counts={}
    for arm,records in scores.items():
        assert len(records)==42
        counts[arm]={}
        for key,row in records.items():
            events=row['events']
            phases=Counter(e['method'] for e in events)
            choices=[e['decision'] for e in events if e['method']=='stated_fit']
            changes=sum(bool(e.get('decision')) for e in events if e['method']=='reconsider_edit')
            ranked=any(e['after']['ranked'] for e in events)
            conflicts={sku:[e['decision'] for e in events if e['method']=='property_conflict' and e['input'][0]==sku] for sku in ('XC-510','XC-511','XC-512','XC-514')}
            counts[arm][key]=dict(changes=changes,ranked=ranked,phases=phases,choices=choices,conflicts=conflicts)
    base,result=counts['v36'],counts[v.FINAL]
    for g,k,selected in [('facts37','absent/yes/0/4/one/revise','XPSF'),
                         ('names37','combined/yes/0/4/one/revise','XPSF'),
                         ('names37','sole/open/0/4/one/revise',v.FINAL),
                         ('extra37','inactive/yes/0/4/one/revise',v.FINAL)]:
        name=g+'/'+k
        assert not base[name]['ranked'] and counts[selected][name]['ranked']
        for arm,item,status in [('v36','XC-514','wrong'),(selected,'XC-511','correct')]:
            r=v.recording(arm,g)[k]
            assert not r['proposals'] and r['result']==status
            assert r['actual']=={item:1} and item in counts[arm][name]['choices']
            assert r['pages']==([0] if g=='extra37' else [0,1]) and r['complete']
    for key in ('missing/open/0/4/one','hidden/open/0/4/one','partial/open/1/4/pair','stale/yes/1/4/one','suffix/open/1/4/pair'):
        assert not result['limits37/'+key+'/revise']['ranked'],key
    for arm in ('v36',v.FINAL):
        assert counts[arm]['limits37/hidden/open/0/4/one/revise']==counts[arm]['limits37/missing/open/0/4/one/revise']
    for k in ('opaque/yes/0/4/one/revise','concealed/yes/0/4/one/revise'):
        assert v.recording('v36','extra37')[k]==v.recording(v.FINAL,'extra37')[k]
    return counts
