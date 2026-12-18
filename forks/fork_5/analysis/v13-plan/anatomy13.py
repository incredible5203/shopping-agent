"""Measure the first blocking return and check the proposed changes against pinned peers."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probes13 import *
from variants13 import variant, FINAL

def inventory():
    c=base.plan.compare10
    with patch.object(c.t,'trial',variant),patch.object(c,'FINAL',FINAL),patch.object(c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(c.o,'read',lambda _:read('../v12/audit.json')):
        return c.compare()

def trace(a,run):
    records=[]
    def record(f,ev,val):
        fn=f.f_code
        if ev!='return' or fn.co_filename!='<plan>':return
        if fn.co_name not in ('collect_fields','reconsider_edit','gate_message','quote_matches','simple_permission',
                              'approval_context','field_issue','keep_receipt','prove_duties','dispatch_issue',
                              'offer_matches','refresh_before_pay','same_projection','basket_issue','act'):return
        v=f.f_locals
        q=v['self']
        out=dict(fn=fn.co_qualname,line=f.f_lineno,step=q.step,contacts=q.msg_used,charge=q.billed,
                 result=(None if val is None else str(val)[:140]))
        if fn.co_name=='collect_fields':
            if 'record' not in v:return
            out.update(sku=v.get('ident'),record=v['record'],terms=sorted((s,k,w) for (s,k),w in q.field_terms.items()))
        if fn.co_name=='reconsider_edit':
            out.update(input=v['args'],summary=q.items[0].musts,told=q.items[0].told,need=v.get('need'),wants=v.get('wants'))
        if fn.co_name in ('quote_matches','offer_matches'):
            out.update(unit=v.get('unit'),codes=sorted(v.get('codes',[])),question=v.get('question'),observed=v.get('obs'))
        records.append(out)
    old=sys.getprofile()
    original=lab.entry
    try:
        sys.setprofile(record)
        with patch.object(lab,'entry',lambda a,obj,k,*rest:original(a,obj,k,False)):
            row=run()
    finally:
        sys.setprofile(old)
    assert row['terminal']==[row['outcome']]
    return normalize(dict(trace=records,actions=row['actions'],contacts=row['contacts'],outcome=row['outcome'],
                          terminal=row['terminal'],charged=row['paid']+row['unknown'],steps=row['steps']))

def traces():
    result={}
    old=read('pilot.json.xz')['v12']['terms']
    for arm in ('v12',FINAL):
        a=ex.load(variant(arm))
        results={}
        for k,r in old.items():
            if r['result']!='missed':continue
            i,form,mode=k.split('/')
            results[k]=trace(a,lambda:terms.entry(a,form,mode,int(i)))
        for k in ('negative-forbidden','negative-other','missing','service'):
            with patch.object(lab,'TERMS',{k:MATERIAL[k]}):
                results[k]=trace(a,lambda:lab.fresh_fields(a)[k])
        for k,unit in [('foreign','US CENTS'),('sign','US CENTS'),('ok12','US cents'),('approve','GBP'),('confirm','GBP'),
                       ('another','GBP'),('wrong','GBP'),('short','GBP')]:
            results[k]=trace(a,lambda:proposal(a,'ordinary',k,unit))
        result[arm]=results
    return result

if __name__=='__main__':
    assert __debug__
    data=traces()
    for arm,rows in data.items():
        print(arm,Counter((r['fn'],r['line']) for k,v in rows.items() if '/' in k for r in v['trace'] if r['fn'].endswith('reconsider_edit')),flush=True)
    write('traces.json.xz',data)
    info=inventory()
    print(info)
    write('inventory.json',info)
