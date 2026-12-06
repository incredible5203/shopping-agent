"""Confirm exp1_tf6 case-3 cause: run new M1 and a copy with only the source_order_loss guard disabled."""
import sys, json, copy
sys.dont_write_bytecode=True
sys.path.insert(0,'/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/M1')
import harness
from harness import *
from tf6_contract import tf6_contract, TF6_PRODUCTS
from pathlib import Path
pv = policy("TF6-recovery-200000.json")
for label,path in [('new',Path('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py')),('guard-off',Path(sys.argv[1])),('old v15',Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi/old/m1/agent_v1.py'))]:
    harness.AGENT=path
    mod=harness.load()
    c=tf6_contract()
    def brain(purpose, ctx, req):
        if purpose == "compile": return copy.deepcopy(c)
        if purpose == "relate": return ideal_relate(ctx)
        return default_reply(ctx)
    w = TFWorld(pv, copy.deepcopy(TF6_PRODUCTS), stockout_on_add={"s-red"}, exhaustive=True)
    proxy, tel, hist = run(mod, w, brain)
    s=summarize(w,tel,proxy)
    print(label, 'orders=',[o['sku'] for o in s['orders']], 'blocked=',s['blocked'], 'steps=',len(s['calls']))
