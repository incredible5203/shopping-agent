"""Trace from actual shopper replies or the retained reader through the terminal call."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial16 import *

def episode(a,k,duty=True,brand='Q',readback='full',reader=None,shape='',change=None):
    original=orders15.p.setup
    obs={}
    def setup(agent,c):
        rows=c['products']
        if change:change(rows)
        if shape=='same-brand':
            for row in rows:row['brand']='Cards'
        if shape=='double':rows[1]['department']='Luggage'
        if shape=='missing':rows[1].pop('aisle_name')
        if shape=='empty':rows[1]['aisle_name']=''
        if shape=='other-key':rows[1]['category']=rows[1].pop('aisle_name')
        if shape=='alias':
            for row in rows:row['department']=row.pop('aisle_name')
        q=original(agent,c)
        take=q.take_heard
        def enter(heard,told):
            q.take_heard=take
            obs.update(before=q.category_key(),received=q.trace[-1].get('a'))
            if reader is None:take(heard,told)
            else:
                exchange=[t for t in q.trace if t['kind']=='ask'][-1]
                obs['received']=exchange['a']
                obs['reader']=[]
                def fixed(name,text,*args,**kwargs):
                    obs['reader'].append([name,sha(text.encode())])
                    if name=='hear':return dict(needs=[dict(item=1,need='finish: '+reader)])
                    if name=='sense':return dict(checks=[])
                    return {}
                batch=[(1,exchange['q'],exchange['a'])]
                with patch.object(q,'ask',fixed):q.hear_answer(1,['finish'],False,batch,told)
            obs.update(after=q.category_key(),active=q.needs_now())
        q.take_heard=enter
        select=q.stated_basket
        def inspect():
            result=select()
            obs.setdefault('checks',[]).append(dict(owner=q.category_key(),ids=q.item_ids(1),named=q.named_ids(1),
               fits={i:q.states_needs(i,1) for i in q.full},selected=result))
            return result
        q.stated_basket=inspect
        consent=q.consent_question
        def consent_test(text):
            answer=consent(text)
            obs.setdefault('questions',[]).append([text,answer])
            return answer
        q.consent_question=consent_test
        return q
    with patch.object(orders15.p,'setup',setup):
        r=orders15.order(a,k,duty,brand,readback)
    return dict(r,trace=obs)

def panel(code):
    a=ex.load(code)
    data={}
    examples={
         'no':('No amber.','amber','amber','amber',[]),
         'avoid':('Avoid amber.','amber','amber','amber',[]),
         'other-available':('No amber.','amber','grey','amber',[2]),
         'positive':('Amber please.','amber','grey','amber',[1]),
         'already-negative':('No amber.','amber','amber','no amber',[]),
         'punctuated':('No, amber.','amber','grey','amber',[1]),
         'modified':('Dark amber.','amber','dark amber','dark amber',[2]),
         'double-negative':('No amber or grey.','amber','grey','no amber or grey',[])}
    for brand in ('Q','Sample'):
        for name,(reply,x,y,parsed,eligible) in examples.items():
            for duty in (True,False):
                with patch.dict(orders15.CASES,{'injected':(reply,x,y,eligible)}):
                    data[f'{brand}/{name}/{int(duty)}']=episode(a,'injected',duty,brand,reader=parsed)
    return normalize(data)
def shapes(code):
    a=ex.load(code)
    outputs={}
    for k in ('plain','shade','other-shelf','unstocked','unaffordable','limit-quantity','deny'):
        for tag in ('','same-brand','double','missing','other-key','empty','alias'):
            outputs[k+'/'+tag]=episode(a,k,True,'Sample',shape=tag)
    return normalize(outputs)
def contexts(code):
    with patch.object(orders15,'variant',lambda _:code):
        return {key:orders15.run(arms=('only',),**options)['only'] for key,options in
                [('brand',dict(brand='Sample')),('ordinary',{}),('approval',dict(brand='Sample',readback='amount')),
                 ('no-read',dict(brand='Sample',readback=False))]}
def run(lane,arms):
    data={}
    for arm in arms:
        group=globals()[lane](variant(arm))
        data[arm]=group
        sets=group if lane=='contexts' else {lane:group}
        for key,rows in sets.items():
            print(arm,key,Counter((r['finish'],r['correct']) for r in rows.values()),flush=True)
    return data
if __name__=='__main__':
    assert __debug__
    pin()
    lane=sys.argv[1]
    assert lane in ('panel','shapes','contexts')
    write(lane+'.json.xz',run(lane,sys.argv[2:]))
