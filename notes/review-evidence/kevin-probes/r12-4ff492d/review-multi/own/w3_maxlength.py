"""Message tool with a maxLength (e.g. 300/500): does the long withdrawal question still fit? v15/v13 vs v14/v12."""
import sys, os, re, copy, json
T='/work/_tensor/oro/private/oro/tests'
sys.path.insert(0,T)
os.environ['ORO_PARITY_ARTIFACTS']='0'
from test_multi_r4_remediation import h, interpreted, compiled
from pathlib import Path
OLD='/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/own/old/'
AG={'M0v15':'/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py','M0v14':OLD+'agent_v14.py',
    'M1v13':'/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py','M1v12':OLD+'agent_v1_v12.py'}
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
for first in ['Awesome, place the order.','Okay, the green model, buy it.','Yes, green one.']:
    for limit in (None,500,300):
        for tag,path in AG.items():
            target=Path(path.replace('agent_v14.py','agent.py').replace('agent_v1_v12.py','agent_v1.py'))  # protocol selector only
            tools=h.plain_tools()
            if limit: tools[2]['function']['parameters']['properties']['content']['maxLength']=limit
            w=h.World([h.product('a','Widget A',30)],QUERY,tools=tools,shopper=lambda q,w,f=first:f if len(w.messages)==1 else 'Yes.')
            r=h.run(path,w,compiled(),fake_clock=True,watchdog=30,interpret=lambda q,k,v,t=target:interpreted(t,q,v,'yes'))
            lens=[len(m) for m in w.messages]
            print(f'{first!r:34s} maxLength={str(limit):5s} {tag:6s} buys={len(w.purchases)} msgs={lens} steps={len(w.calls)} stop={h.stops(r)[-1:]} esc={r.error}')
