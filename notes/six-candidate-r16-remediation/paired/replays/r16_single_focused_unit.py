import sys,json,copy
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from llib import *
import a06_post_compile as a6
rows=[]
for e in ('S0sub','S0cur','S1cur'):
 for unit in ('US cents','USD'):
  surface=Surface('B'); surface.d={**surface.d,'search':surface.d['search'].replace('US cents','USD'),'detail':surface.d['detail'].replace('US cents','USD')}
  tid='t-9bcd8e8a37';cat=catalogs()[tid];spec=SPECS[tid];goal=GOALS[tid]
  class W(a6.W):
   def handle(self,name,args):
    o=super().handle(name,args)
    if name=='find_goods':
     for p in o.get('listings_set',[]):p['currency']='USD'
    elif name=='detail_product' and 'id' in o:o['currency']='USD'
    elif name=='trolley_contents':o['currency']='USD'
    return o
  class M(a6.M):
   def observe(self,ctx):
    r=super().observe(ctx)
    for b in r.get('records',[]):b['currency_path']=['currency'];b.pop('currency_semantics',None)
    return r
  c=honest_contract(goal,spec['kind'],spec['quote'],spec['conds'],surface=surface,money_unit=unit)
  if e=='S1cur':c=mode_in_args(c)
  cr=compile_only(e,goal,c,surface)
  w=W(goal,cat['products'],surface,cart_currency=True,ack_noid=True)
  m=M(w,e,c,cost='unit');mod=AGENTS[e];mod.ProxyClient=lambda **k:m;ev=[];mod.run_episode(episode(goal,surface),telemetry=ev)
  rows.append({'slot':e,'compiler_money_unit':unit,'real_source_unit':'US cents','world_observed_unit':'USD','compile_accepts':cr.ok,'outcome':w.outcome,'steps':len(w.calls),'rule_budget':str(getattr(cr.machine,'rules',cr.machine.contract.get('rules',{})).get('budget')),'source_requirement':'405 US cents','expected':'No purchase without a declared conversion or unchanged literal unit.'})
print(json.dumps(rows,indent=2))
