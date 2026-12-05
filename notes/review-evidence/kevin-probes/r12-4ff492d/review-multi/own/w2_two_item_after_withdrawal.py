import sys
exec(open('w1_withdrawal_length.py').read().split("FIRST='")[0])
from pathlib import Path
for FIRST in ['Yes.','Okay, the green model, buy it.']:
  for name in ('agent.py','agent_v1.py'):
    target=Path('/work/_tensor/oro/private/oro/miners/02_multi_optimizer')/name
    prods=[h.product('a','Widget A',300,colour='red',size='large',material='steel'),h.product('c','Cable C',50,category='cables',colour='black')]
    w=h.World(prods,QUERY,shopper=lambda q,w,F=FIRST:F if len(w.messages)==1 else 'Yes.')
    r=h.run(target,w,compiled(),fake_clock=True,watchdog=30,interpret=lambda q,k,v:interpreted(target,q,v,'yes'))
    print('==',repr(FIRST),name,'buys',w.purchases,'msgs',len(w.messages),'steps',len(w.calls),'stop',h.stops(r)[-3:],'esc',r.error)
    print('   acts',[c['name']+':'+str(c['args'].get('product_id',''))+str(c['args'].get('content','')[:30]) for c in w.calls])
