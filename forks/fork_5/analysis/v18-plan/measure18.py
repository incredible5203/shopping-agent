"""Paired actual cart and terminal changes across purchase and seller schedules."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial18 import *

def seller_stats(old,rows):
    assert old.keys()==rows.keys()
    for k,v in rows.items():
        assert old[k]['expected']==v['expected']
        assert v['correct']==(v['actual']==v['expected']) and len(v['terminal'])==1
        assert len(v['contacts'])<=1 and v['paid']+v['unknown']<=48855
        assert v['steps']==len(v['actions'])
        if v['actual']:assert v['actual']==v['cart'] and len(v['contacts'])==1
    return dict(cases=len(rows),correct=sum(v['correct'] for v in rows.values()),
        purchases=sum(v['correct'] and bool(v['actual']) for v in rows.values()),
        necessary=sum(v['correct'] and not v['actual'] for v in rows.values()),
        wrong=[k for k,v in rows.items() if not v['correct'] and v['actual']],
        missed=sum(not v['correct'] and not v['actual'] for v in rows.values()),
        new_wrong=[k for k,v in rows.items() if not v['correct'] and v['actual'] and v['actual']!=old[k]['actual']],
        gain=[k for k,v in rows.items() if v['correct'] and not old[k]['correct']],
        loss=[k for k,v in rows.items() if not v['correct'] and old[k]['correct']],
        actions_changed=sum(v['actions']!=old[k]['actions'] for k,v in rows.items()),
        calls_changed=sum(v['requests']!=old[k]['requests'] for k,v in rows.items()),
        offers_changed=sum(v['offer']!=old[k]['offer'] for k,v in rows.items()),
        peak=max(v['steps'] for v in rows.values()),steps=sum(v['steps'] for v in rows.values()),
        messages=sum(len(v['contacts']) for v in rows.values()),paid=sum(v['paid'] for v in rows.values()),
        max_paid=max(v['paid']+v['unknown'] for v in rows.values()))
def stats(old,rows,group):
    if group in ('advice','direct'):return seller_stats(old,rows)
    return measure17.stats(old,rows,group)
def pairs(arm):
    for name in ('inquiry','owner','external','independent','new','bounds','isolate','contract','contexts','hard','panel','extra','shapes','fresh'):
        old=saved('v17-'+name) if name in ('inquiry','owner','external') else lab.saved(name)
        test=saved(arm+'-'+name)
        if name=='independent':yield name,old['results']['v17'],test
        elif name=='fresh':
            assert old['edit']==test['edit']
            yield name,old['purchase'],test['purchase']
        elif name in ('inquiry','owner','external','new','bounds','isolate','contract','contexts','hard'):
            for key,rows in old.items():yield key,rows,test[key]
        else:yield name,old,test
def inspect(arm,name):
    old=saved('v17-'+name)
    rows=saved(arm+'-'+name)
    return {k:stats(old[k],rows[k],k) for k in old}
def ledger(arm):
    results={}
    entries=[]
    for group,old,rows in pairs(arm):
        assert group not in results
        results[group]={n:stats(old,batch,group) for n,batch in (('v17',old),(arm,rows))}
        for key,before in old.items():
            after=rows[key]
            row=dict(group=group,case=key,expected=json.dumps(after['expected']),v17=json.dumps(before['actual']),
                     chosen=json.dumps(after['actual']),before=int(before['correct']),after=int(after['correct']),
                     previous_cart=json.dumps(before['cart'],sort_keys=True),chosen_cart=json.dumps(after['cart'],sort_keys=True),
                     new_unpaid_cart=int(not before['cart'] and bool(after['cart']) and not after['actual']),
                     actions_changed=int(before['actions']!=after['actions']),
                     requests_changed=int(before['requests']!=after['requests']) if 'requests' in before else '',
                     advice_changed=int(before['offer']!=after['offer']) if 'offer' in before else '')
            for col in ('steps','paid'):row[col+'_delta']=after[col]-before[col]
            def messages(v):return v['messages'] if 'messages' in v else len(v['contacts'])
            row['messages_delta']=messages(after)-messages(before)
            entries.append(row)
    buf=io.StringIO()
    table=csv.DictWriter(buf,list(entries[0]),lineterminator='\n')
    table.writeheader()
    table.writerows(entries)
    return results,buf.getvalue()
if __name__=='__main__':
    assert __debug__
    for arm in sys.argv[2:]:
        data=inspect(arm,sys.argv[1]) if sys.argv[1]!='all' else {k:v[arm] for k,v in ledger(arm)[0].items()}
        for k,r in data.items():
            measure17.counts(arm+'/'+k,r)
            if r['loss'] or r['new_wrong']:print(r['loss'],r['new_wrong'])
