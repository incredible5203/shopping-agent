"""Vary the planner's ordering and shopper tolerance while keeping one free question."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fresh import *
def once(m,priority,tolerant):
    class Plan(h.Stub):
        def brief(self,p,n):
            d=json.loads(super().brief(p,n))
            d['ask_first']=priority
            return json.dumps(d)
        def plan(self,p,n):
            return json.dumps(dict(ask=[dict(item=1,label=k,hint='') for k in priority]))
    def edit(s):
        alternate(s)
        if tolerant:
            # Unknown preferences don't suppress disclosure of the one relevant topic.
            s['shopper']['open_topics']={}
    r=h.run_one(IDS[13],source=str(A),module=m,stub_class=Plan,edit=edit,keep=True)
    messages=[(next(iter(e['args'].values())),str(e['observation'])) for e in r['log'] if e['tool']=='askUser' or 'would you like for' in str(e['args'])]
    assert r['messages']<=1 and not r['crashes']
    return dict(order=' / '.join(priority),tolerant=tolerant,question=str(messages),disclosed=r['need_disclosed'],grade=r['grade'],end=str(r['final']),steps=r['steps'],contacts=r['messages'],calls=r['model_calls'],cost=r['stub_cost'])
rows=[]
for arm in ('B','L','QA','P','T'):
    m=load(arm)
    for first in ('brand','color','camera','battery'):
        for labels in ([first,'screen type'],['screen type',first]):
            for tolerant in (False,True):rows.append(dict(arm=arm,**once(m,labels,tolerant)))
write('width.csv',rows)
for a,b in zip(rows[:16],rows[16:32]):
    if a['grade']!=b['grade']:print(a['order'],a['tolerant'],a['grade'],b['grade'],flush=True)
