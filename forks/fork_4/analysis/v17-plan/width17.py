"""Vary only group width and provenance on aligned, bounded two-line stock continuations."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy17 import v,ARM
sys.path.insert(0,str(v.HERE.parent/'v16-plan'))
import stock16 as t
d=t.d


def assess(a,key):
    width,mode,rev=key
    q,s=d.setup(a,[(t.notice,d.SOLD)],left=10)
    q.roles['open']='detail'
    q.view['terms']=t.terms if mode=='automatic' else t.policy
    for sku in q.rows:
        s.view[sku]=dict(q.rows[sku])
    ids=[d.SKU,d.EXTRA,d.EXTRA2,d.ALT][:width]
    assert len(set(ids))==width and all(k in q.rows for k in ids)
    if rev:
        ids.reverse()
    respond=s.respond
    seen=[]
    def network(path,body):
        if path!='/environment/call' or 'actions' not in body:
            return respond(path,body)
        batch=body['actions']
        rows=[respond(path,dict(action=x,step=body['step']+i)).data['observation'] for i,x in enumerate(batch)]
        data=dict(observations=rows,step=body['step']+len(batch)-1,replayed=False,finished=False)
        if mode=='terms':
            data['terms']=t.terms
        if mode=='replayed':
            data['replayed']=True
        if mode=='missing':
            data.pop('replayed')
        if mode=='string':
            data['step']=str(data['step'])
        if mode=='reordered':
            rows.reverse()
        if mode=='short':
            rows.pop()
            data['step']-=1
        return SimpleNamespace(error=None,data=data)
    def read(items):
        for sku in items:
            reply=q.act('detail',dict(sku=sku))
            assert reply
            q.observe('detail',reply['observation'])
            seen.append([q.step,q.env.count,len(q.step_rows),q.env.unused,len(q.env.kept)])
    with patch.object(s,'respond',network):
        q.env.foresee([dict(name='detail',args=dict(sku=k)) for k in ids])
        read(ids[:1] if mode=='drop' else ids)
        assert q.env.grouped==1
        d.attempt(q)
        held=bool(getattr(q,'supply_hold',None))
        if mode=='changed':
            s.view[d.SKU]['stock']+=3
        if mode=='notice':
            s.view[d.SKU]['notice']=t.recovery
        read(sorted(q.cart_lines,reverse=rev))
        stale=q.stale_order==q.cart_lines
        d.attempt(q)
    assert q.left()>=0 and not s.invalid and len(s.orders)<=1
    return dict(held=held,stale=stale,checks=seen,order=len(s.orders),calls=s.models,actions=s.actions)


def run():
    report={}
    for code in ('base','L','G','B','DNQU',ARM):
        a=d.load(v.write(code))
        a.time=t.s.inventory['api']['old']['Clock']()
        rows={}
        total=Counter()
        changes=[]
        for mode in ('exact','automatic','terms','missing','replayed','string','drop','reordered','short','changed','notice'):
            for width in (2,3,4):
                for rev in (False,True):
                    key=width,mode,rev
                    x=rows[key]=assess(a,key)
                    if code=='base':
                        before=rows
                    b=before[key]
                    assert x['checks']==b['checks'] and x['calls']==b['calls']
                    changed=x['actions']!=b['actions']
                    if changed:
                        changes.append(key)
                        shorter,longer=sorted([x['actions'],b['actions']],key=len)
                        assert longer[:-1]==shorter and longer[-1]['name']=='checkout'
                        if x['order']>b['order']:
                            assert code in ('G','L')
                        elif code in ('B',ARM):
                            assert mode=='exact'
                    total.update(n=1,changed=changed,outsider=changed and mode!='exact',
                        lost=changed and mode in ('automatic','terms','notice'),held=x['held'],added=x['order']>b['order'],
                        prohibited=mode=='exact' and x['order'],permitted=mode in ('automatic','terms','notice') and x['order'])
        print(code,total,changes,file=sys.stderr,flush=True)
        from hashlib import sha256
        report[code]=dict(totals=total,changed=changes,example=rows[4,'exact',False],
                          digest=sha256(json.dumps(list(rows.values()),sort_keys=True).encode()).hexdigest(),
                          **v.c.info(v.variant(code)))
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
