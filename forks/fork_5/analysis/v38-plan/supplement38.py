"""Independent decision criteria for visible twins, review and payment."""
from collections import Counter
import csv,io
import contrast38

def twins(rows):
    for left,right in [('eligible','rival'),('cheap','hidden'),('active','activeHidden'),('scarce','scarceHidden'),
                       ('supplier','supplierHidden'),('placeholder','placeholderHidden'),('pending','pendingHidden'),('unavailable','unavailableHidden')]:
        cases=[k for k in rows if k.startswith(left+'/')]
        for key in cases:
            a,r=rows[key],rows[key.replace(left+'/',right+'/')]
            assert (a['target_cart']==r['target_cart'])==(left=='eligible'),key
            for field in ('test_input','inventory','observations','models','actions','actual','fees','terminal','contacts'):
                assert a[field]==r[field],(key,field)

def risk(a,r):
    marks=Counter()
    for field in ('bad_edit','bad_contact','unproven_payment'):
        if r[field] and not a[field]:marks[field]+=1
    x,y=a['result'],r['result']
    if x in ('correct','held') and x!=y:marks['lost_'+x]+=1
    if y=='wrong' and r['actual']!=a['actual']:marks['different_wrong']+=1
    if r['actual'] and any(z['cart']==r['actual'] for z in a['votes']) and not any(z['cart']==r['actual'] for z in r['votes']):
        marks['missed_review']+=1
        if any(z['cart']==r['actual'] and z['reply'].get('ok') is False for z in a['votes']):marks['missed_objection']+=1
    return marks

def contrasts(v):
    summary={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('group arm case v37 outcome correct_cart_before correct_cart_after edit_before edit_after question_before question_after votes_before votes_after first_request steps_delta models_delta paid_delta order_before order_after risks'.split())
    n=0
    for g in contrast38.POLICIES:
        def load(a):return v.read(f'cross/{g}-{a}.json.xz')
        base=load('v37')
        assert set(base)==set(contrast38.labels(g))
        report=summary[g]={'v37':v.measures(base)}
        for arm in (('M','D','B',v.FINAL) if g in ('single','double') else ('H','J',v.FINAL)):
            trial=load(arm)
            assert base.keys()==trial.keys()
            if g in ('single','double'):
                twins(base)
                twins(trial)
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
                marks=risk(a,r)
                results['adverse'].update(marks)
                if arm==v.FINAL:
                    v.check_case('cross38',k,a,r)
                    assert not marks,(g,k,marks)
                    if r!=a:assert r['complete'] and not r['bad_edit'] and not r['bad_contact'],k
                table.writerow([g,arm,k,x,y,a['cart']==a['target_cart'],r['cart']==r['target_cart'],
                                int(a['bad_edit']),int(r['bad_edit']),a['contacts'],r['contacts'],len(a['votes']),len(r['votes']),
                                v.change(a,r),r['steps']-a['steps'],len(r['models'])-len(a['models']),r['paid']-a['paid'],
                                a['actual'],r['actual'],' '.join(marks)])
                n+=1
    assert n==4240
    assert all(not p[v.FINAL]['adverse'] for p in summary.values())
    endings={}
    for arm in ('v37',v.FINAL):
        rows=v.read(f'cross/ending-{arm}.json.xz')
        assert rows==v.read('cross/ending-v37.json.xz')
        by=endings[arm]={}
        for k,r in rows.items():
            tag,mode,f,left,shape,policy,spelling,vote=k.split('/')
            if spelling!='short':continue
            if vote=='approve' and mode in ('open','yes'):
                old=v.recording(arm,'guards36')['/'.join(k.split('/')[:6])]
                assert old==r,k
            full=rows[k.replace('/short/','/full/')]
            v.stable(r,full)
            first=v.change(r,full)
            assert r['observations'][:2]==full['observations'][:2]
            label='/'.join([left,vote,mode])
            d=by.setdefault(label,Counter())
            d[r['result']+' to '+full['result']]+=1
            if first:d['different_requests']+=1
            for which,x in [('short',r),('full',full)]:
                d[which+'_right_cart_unpaid']+=int(x['cart']==x['target_cart'] and not x['actual'])
                d[which+'_votes']+=len(x['votes'])
                d[which+'_negative']+=sum(z['reply'].get('ok') is False for z in x['votes'])
    v.outputs('contrast.csv',buf.getvalue())
    return dict(n=n,panels=summary,ending=endings)

def branches(v):
    evidence=v.read('evidence.json.xz')
    counts={}
    for arm,records in evidence.items():
        assert len(records)==53,len(records)
        counts[arm]={}
        for key,row in records.items():
            events=row['events']
            phases=Counter(e['method'] for e in events)
            choices=[e['decision'] for e in events if e['method']=='stated_fit']
            changes=sum(bool(e.get('decision')) for e in events if e['method']=='reconsider_edit')
            ranked=any(e.get('after',{}).get('ranked') for e in events)
            conflicts={sku:[e['decision'] for e in events if e['method']=='property_conflict' and e['input'][0]==sku] for sku in ('XC-510','XC-511','XC-512','XC-514')}
            probes=sum(e['method']=='property_conflict' and e['input'][1:]==[2] for e in events)
            counts[arm][key]=dict(changes=changes,ranked=ranked,phases=phases,choices=choices,conflicts=conflicts,probes=probes)
    before,after=counts['v37'],counts[v.FINAL]
    assert set(before)==set(after)
    for k in ('stock38/gone/yes/0/4/one/revise','names38/sole/open/1/4/one/revise','prices38/higher/yes/0/4/one/revise'):
        assert not before[k]['ranked'] and after[k]['ranked'],k
        assert evidence['v37'][k]['outcome']=='wrong' and evidence[v.FINAL][k]['outcome']=='correct',k
    assert after['prices38/higher/yes/0/4/one/revise']['probes']
    for k in ('hidden/open/0/4/one','cheap/open/0/4/one','partial/open/1/4/pair','stale/yes/1/4/one'):
        assert not after['limits38/'+k+'/revise']['ranked'],k
    return counts
