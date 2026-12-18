"""Limits that must remain visible when deciding what to build or release."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base8 import *
import trial8 as t, stores8 as s

QUESTIONS='empty one ready silent spent prior followed unfit answered owner shared many held done'.split()
RECEIPTS='anonymous anonymous-short total unit currency surplus fee bare stale stale-nested positive-nested equal-total zero-fee'.split()

def choice(a,c,k):
    q=p.setup(a,c)
    [(scope,prop)]=q.field_questions
    owner=next(n for n,v in enumerate(q.items,1) if v.shelf==scope)
    q.set_lanes({} if k=='empty' else {owner:[prop] if k=='ready' else ['packaging']})
    if k=='silent':q.before_silent=True
    if k=='spent':q.msg_limit=q.msg_used
    if k=='prior':q.msg_used=1
    if k in ('followed','unfit'):q.follow_up=[(owner,['packaging'],k=='unfit')]
    if k=='answered':q.field_terms[(scope,prop)]='known'
    if k=='owner':q.items[owner-1].shelf='different'
    if k=='shared':q.items.append(deepcopy(q.items[owner-1]))
    if k=='many':q.field_questions.add((scope,'another'))
    if k=='held':q.order_paused=q.gate_key('order')
    if k=='done':q.done_labels.add((owner,a._words(prop)))
    before=(q.step,q.msg_used,q.billed)
    pick=q.next_question()
    assert (q.step,q.msg_used,q.billed)==before
    return dict(pick=pick,prop=prop,owner=owner)
class Alternate(s.Shop):
    def env(self,body):
        res=super().env(body)
        if body['action']['name']!='insert':return res
        obs=res.data['observation']
        k=self.shape
        if k.startswith('anonymous'):
            obs.pop('sku')
            if k=='anonymous-short':
                obs['qty']=1
                self.actual[self.proposed]=1
        if k=='bare':
            obs.clear()
            obs.update(ok=True)
        if k=='stale':obs['stale']=True
        if k=='stale-nested':obs.update(meta={'stale':True})
        if k=='total':obs.update(total=17)
        if k=='equal-total':obs.update(total=16)
        if k=='positive-nested':obs.update(meta={'ok':True})
        if k=='zero-fee':obs.update(service_fee=0)
        if k=='unit':obs.update(unit_price=10)
        if k=='currency':obs.update(currency='EUR')
        if k=='fee':obs.update(service_fee=2)
        if k=='surplus':obs.update(pieces=1)
        self.received[-1]=deepcopy(obs)
        return res
def receipt(a,k):
    obj=Alternate(a,'ok')
    obj.shape=k
    r=w.run(a,k,factory=lambda *args:obj)
    assert r['steps']<=obj.view['max_steps'] and len(r['terminal'])==1 and len(r['contacts'])<=obj.brief['messages']
    return dict(**r,cart=obj.actual)
def run():
    case=next(c for c in p.panel.schedule() if c['mode']=='ask')
    data={}
    for arm in ('','S','A','P','SAP','B','SAPB','Q',t.EARLY,t.FINAL):
        a=d.load(t.trial(arm))
        r={}
        if arm in ('','Q',t.FINAL):r['questions']={k:choice(a,case,k) for k in QUESTIONS}
        if arm!='Q':r['receipts']={k:receipt(a,k) for k in RECEIPTS}
        data[arm or 'v7']=r
    return d.e.normalized(data)
if __name__=='__main__':
    assert __debug__
    print(o.encode(run()),end='')
