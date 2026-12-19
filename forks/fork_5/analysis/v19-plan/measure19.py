"""Pair the expected and executed lines, requests, messages, debit and cart."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial19 import *

def stats(old,rows,kind):
    if kind.startswith('owner_'):kind=kind[6:]
    d=measure18.stats(old,rows,kind)
    d['misses']=[k for k,v in rows.items() if not v['correct'] and not v['actual']]
    d['unpaid']=[k for k,v in rows.items() if v['cart'] and not v['actual']]
    d['extra_cart']=[k for k,v in rows.items() if v['cart'] and not v['actual'] and not old[k]['cart']]
    d['cleanup']=[k for k,v in rows.items() if v.get('cleanup')]
    return d

def grouped(name,data):
    if name in ('panel','extra','shapes','independent'):return {name:data}
    if name=='fresh':return {name:data['purchase']}
    if name=='newcases':return {'additional':data['additional']}
    if name=='seller':return {'owner_'+key:v for key,v in data.items()}
    if name=='probe':return {'new_'+key:v for key,v in data.items()}
    return data

PAIRED=('probe','seller','edge','fresh19','newcases','blind','inquiry','owner','external','independent','new','bounds',
        'isolate','contract','contexts','hard','panel','extra','shapes','fresh')
def control(name):
    if name in ('probe','seller','edge','fresh19','last','newcases'):return saved('v18-'+name)
    return lab.saved(name)
def pairs(arm,names=PAIRED):
    for name in names:
        old=grouped(name,control(name))
        test=old if arm=='v18' else grouped(name,saved(arm+'-'+name))
        assert old.keys()==test.keys()
        for k,r in old.items():yield k,r,test[k]
def ledger(arm,names=PAIRED):
    results={}
    entries=[]
    for group,old,rows in pairs(arm,names):
        assert group not in results
        results[group]=stats(old,rows,group)
        for k,before in old.items():
            after=rows[k]
            row=dict(group=group,case=k,expected=json.dumps(after['expected']),v18=json.dumps(before['actual']),
                selected=json.dumps(after['actual']),before=int(before['correct']),after=int(after['correct']),
                old_cart=json.dumps(before['cart']),final_cart=json.dumps(after['cart']),
                actions_changed=int(before['actions']!=after['actions']),
                requests_changed=int(before['requests']!=after['requests']),
                offer_changed=int(before['offer']!=after['offer']) if 'offer' in before else '',
                cleanup_failure=int(after.get('cleanup',False)))
            for col in ('steps','paid'):row[col+'_delta']=after[col]-before[col]
            def messages(v):return v['messages'] if 'messages' in v else len(v['contacts'])
            row['messages_delta']=messages(after)-messages(before)
            entries.append(row)
    buf=io.StringIO()
    table=csv.DictWriter(buf,list(entries[0]),lineterminator='\n')
    table.writeheader()
    table.writerows(entries)
    return results,buf.getvalue()

def totals(data):
    return {k:sum(len(v[k]) if isinstance(v[k],list) else v[k] for v in data.values())
            for k in ('cases','correct','wrong','missed','purchases','necessary','gain','loss','new_wrong',
                      'unpaid','extra_cart','cleanup','actions_changed','calls_changed','messages','paid','steps')}
if __name__=='__main__':
    for arm in sys.argv[2:]:
        data,_=ledger(arm,PAIRED if sys.argv[1]=='all' else sys.argv[1].split(','))
        for label,r in data.items():
            print(arm,label,r['correct'],len(r['wrong']),r['missed'],'lost',r['loss'],'new',r['new_wrong'],'cart',len(r['unpaid']),'cost',r['paid'])
        if len(data)>3:print(totals(data))
