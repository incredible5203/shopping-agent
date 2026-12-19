"""Paired shop actions and recorded resource differences. Never combine overlapping schedules."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial17 import *

def stats(old,group,kind):
    assert old.keys()==group.keys()
    if kind=='modifiers':
        label=lambda k:('plain/' if k.split('/')[1]=='0' else 'duty/')+k
        old,group=({label(k):v for k,v in batch.items()} for batch in (old,group))
    result=verify16.outcome(old,group,kind)
    result['max_paid']=max(v['paid'] for v in group.values())
    result['max_messages']=max(v['messages'] for v in group.values())
    result['saved_wrong']=sum(bool(v['actual']) and not v['correct'] and group[k]['correct'] for k,v in old.items())
    result['recovered']=sum(not v['actual'] and not v['correct'] and group[k]['correct'] for k,v in old.items())
    result['blocked']=sum(bool(v['actual']) and not v['correct'] and not group[k]['actual'] and not group[k]['correct'] for k,v in old.items())
    return result

def counts(label,d):
    print(label,'correct',d['correct'],'of',d['cases'],'wrong',len(d['wrong']),'miss',d['missed'],
          'gain',len(d['gain']),'loss',len(d['loss']),'newwrong',len(d['new_wrong']))

def display(name,arms,verbose=False):
    old=saved('v16-'+name)
    for arm in arms:
        current=saved(arm+'-'+name)
        for label,rows in current.items():
            summary=stats(old[label],rows,label)
            counts(arm+'/'+label,summary)
            if verbose:
                print('wrong',summary['wrong'],'loss',summary['loss'],'new',summary['new_wrong'])
                print('missed',[k for k,v in rows.items() if not v['correct'] and not v['actual']])
def pairs(arm):
    for name in ('new','bounds','isolate','contract','contexts','hard','panel','extra','shapes','fresh'):
        old=saved('v16-'+name) if name in ('new','bounds','isolate','contract') else lab.saved(name)
        test=saved(arm+'-'+name)
        if name=='fresh':
            old=old['results']['v16']
            assert old['edit']==test['edit']
            yield name,old['purchase'],test['purchase']
        elif name in ('new','bounds','isolate','contract','contexts','hard'):
            for key,rows in old.items():yield key,rows,test[key]
        else:yield name,old,test

def ledger(arm):
    entries=[]
    results={}
    for group,old,rows in pairs(arm):
        assert group not in results
        results[group]={n:stats(old,batch,group) for n,batch in (('v16',old),(arm,rows))}
        for key,before in old.items():
            after=rows[key]
            row=dict(group=group,case=key,expected=json.dumps(after['expected']),v16=json.dumps(before['actual']),
                     chosen=json.dumps(after['actual']),before=int(before['correct']),after=int(after['correct']),
                     actions_changed=int(before['actions']!=after['actions']),
                     requests_changed=int(before['requests']!=after['requests']))
            for col in ('steps','messages','paid'):row[col+'_delta']=after[col]-before[col]
            entries.append(row)
    buf=io.StringIO()
    table=csv.DictWriter(buf,list(entries[0]),lineterminator='\n')
    table.writeheader()
    table.writerows(entries)
    return results,buf.getvalue()

if __name__=='__main__':
    assert __debug__
    args=sys.argv[1:]
    if args[0]=='pairs':
        for name,old,rows in pairs(args[1]):counts(name,stats(old,rows,name))
    else:display(args[0],args[1:],len(args)<4)
