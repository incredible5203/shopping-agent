"""Review-only alternative visibility and authority on synthetic products."""
import json,sys,runpy
from pathlib import Path
src=Path(sys.argv[1]).resolve()
lib=runpy.run_path('forks/fork_2/checks/v22_cart_review_repair.py')
mod=lib['fixture']['load'](str(src))
listing=lib['listing']
a,b=lib['held'],lib['other']
results=[]
for name,title,shelf,available,shared,show in [
 ('descriptor over title','Brushed steel kettle classic kettle set','Kettles',True,True,True),
 ('compound name','Mk3 ekettle for offices brushed steel','Kettles',True,True,True),
 ('accessory for','Brushed steel cable for kettle','Kettles',True,True,False),
 ('accessory suffix','Brushed steel kettle cable','Kettles',True,True,False),
 ('compatible','Brushed steel cover compatible with kettle','Kettles',True,True,False),
 ('unavailable','Brushed steel kettle classic kettle set','Kettles',False,True,False),
 ('different shelf','Brushed steel kettle classic kettle set','Cables',True,True,False),
 ('uncorroborated','Brushed steel kettle classic kettle set','Kettles',True,False,False),
 ('sold out compound','Mk3 ekettle for offices brushed steel','Kettles',False,True,False),
 ('unrelated compound','Mk3 cable for offices brushed steel','Kettles',True,True,False),
]:
    facts={'material':'metal','hinge':'aluminium','finish':'brushed steel' if shared else 'polished red'}
    held=dict(listing(a,'Kettles',100,{}),title='Kettle')
    other=dict(listing(b,shelf,80,facts),title=title,in_stock=available)
    ep,store,prompts=lib['checks']['make_episode'](*mod,[held,other],[('kettle','Kettles',1,[])],[(a,1)],{'ok':True})
    ep.request='Buy a kettle.'
    ep.absorb(other)
    assert b in ep.full, ep.rows
    fallback=ep.review_visible(b,1,1,True)
    rival=ep.review_visible(b,1,1,False)
    approved=ep.review_listing(b,1,1)
    ok=fallback==show and not rival and approved is None
    results.append(ok)
    print(json.dumps(dict(case=name,expected_visible=show,visible=fallback,ranking=rival,qualified=approved is not None,ok=ok)))
print(json.dumps(dict(cases=len(results),passed=sum(results))))
assert all(results)
