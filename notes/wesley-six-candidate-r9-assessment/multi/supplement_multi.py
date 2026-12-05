"""Truthful-contract money regressions and retained R14 controls, read-only."""
from __future__ import annotations
import contextlib
import copy
import json
import os
from pathlib import Path
import runpy
import sys

ROOT=Path('/work/_tensor/oro/private/oro')
HERE=Path(__file__).resolve().parent
OLD=ROOT/'notes/review-evidence/wesley-probes/round14-0e4b26d'
os.environ.update(ORO_PRIVATE_ROOT=str(ROOT),PROBE_RESULTS_DIR=str(HERE),ORO_PARITY_ARTIFACTS='1')
sys.path[:0]=[str(OLD),str(ROOT/'tests')]
sys.dont_write_bytecode=True
for stem in ['r14_m1_heldout_current','r14_m3_recovery']:
    with (HERE/(stem+'.out')).open('w') as stream,contextlib.redirect_stdout(stream):
        runpy.run_path(str(OLD/'multi'/(stem+'.py')),run_name='__main__')

import test_multi_r4_remediation as T
rows=[]
products=[T.tf6.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B'),
    T.tf6.vprod('h2','BL22B headphones beige','h2-b',459,color='beige',model='BL22B'),
    T.tf6.vprod('h3','QX9 headphones red','h3-r',399,color='red',model='QX9')]
for filename in ['agent.py','agent_v1.py']:
    target=ROOT/'miners/02_multi_optimizer'/filename
    for phrase,kind in [('capped at 459 PHP','published-inclusive'),('within a 459 PHP limit','published-inclusive'),
        ('not to exceed 459 PHP','published-inclusive'),('at or below 459 PHP','known-inclusive-control'),
        ('under 459 PHP','known-strict-control'),('around 459 PHP','unresolved-approximate-control')]:
        for decoded in [None,False,True]:
            query=T.tf6.TF6Q.replace('at or below 459 PHP',phrase)
            compiled=T.tf6.tf6_contract()
            if decoded is not None:compiled['budget']['strict']=decoded
            w=T.tf6.TF6World(copy.deepcopy(products),query,stockout_on_add=None,
                shopper=lambda q,w:'No preference.',max_steps=30)
            r=T.execute(target,w,compiled,relate=T.tf6.tf6_relate)
            rows.append({'target':filename,'phrase':phrase,'kind':kind,'decoded_strict':decoded,
                'source_query':query,'compiled_budget':compiled['budget'],'purchases':w.purchases,
                'messages':list(zip(w.messages,w.replies)),'steps':len(w.calls),'stops':T.h.stops(r),
                'error':r.error,'hung':r.hung})
(HERE/'truthful-money-controls.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'money_runs':len(rows),'errors':sum(bool(x['error']) for x in rows),
    'hung':sum(x['hung'] for x in rows),'groups':[{ 'target':name,'kind':kind,
        'bought':sum(bool(r['purchases']) for r in rows if r['target']==name and r['kind']==kind),
        'total':sum(r['target']==name and r['kind']==kind for r in rows)}
        for name in ['agent.py','agent_v1.py'] for kind in sorted({r['kind'] for r in rows})]},indent=2))
