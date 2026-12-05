"""Final actual-entrypoint scope-registration and TF6 derivative traces.

The TF6 monetary catalogs are synthetic published-probe derivatives. They are
not described as a historical-trajectory replay. Original adapters are only
imported; no historical writing main or archived winner executes.
"""
from pathlib import Path
import hashlib
import json
import os
import sys
import time
import family_gate as F

sys.path[:0]=[str(F.ROOT/'tests'),'/tmp/oro-private-test-deps']
import test_multi_r8_remediation as T

rows=[]
paths=[Path(__file__).resolve(),F.ROOT/'tests/test_multi_r8_remediation.py',F.ROOT/'tests/test_multi_r4_remediation.py',F.ROOT/'tests/test_multi_r2_remediation.py',F.ROOT/'notes/review-evidence/wesley-probes/round14-0e4b26d/heldout14.py']+[F.ROOT/'implementations/multi_optimizer'/name for name in ('agent.py','alternate.py')]
before=[F.bound(p) for p in paths]
F.write(F.OUT/'final-traces-v4-invocation.json',{'argv':sys.argv,'environment':{k:os.getenv(k) for k in ('ORO_PARITY_ARTIFACTS','PYTHONPATH','PYTHONDONTWRITEBYTECODE')},'inputs':before,'started':time.time(),'network':False,'inference':'offline scripted provider'})
for filename in ('agent.py','alternate.py'):
    target=F.ROOT/'implementations/multi_optimizer'/filename
    for expression in T.H['INCLUSIVE']+T.H['STRICT']:
        products=[T.tf6.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B'),T.tf6.vprod('h2','BL22B headphones beige','h2-b',459,color='beige',model='BL22B'),T.tf6.vprod('h3','QX9 headphones red','h3-r',399,color='red',model='QX9')]
        world=T.tf6.TF6World(products,T.tf6.TF6Q.replace('at or below 459 PHP',expression),stockout_on_add=None,shopper=lambda q,w:'No preference.',max_steps=30)
        contract=T.tf6.tf6_contract();contract['budget']['strict']=expression in T.H['INCLUSIVE']
        run=T.execute(target,world,contract,relate=T.tf6.tf6_relate)
        expected='h3-r' if expression in T.H['STRICT'] else 'h1-r'
        assert world.purchases and world.purchases[0]['sku']==expected,(filename,expression,world.messages)
        rows.append({'candidate':filename,'case':'tf6-money-'+expression,'query':world.query,'expected_sku':expected,'purchases':world.purchases,'messages':list(zip(world.messages,world.replies)),'calls':world.calls,'events':run.events,'error':run.error})
    for first in [T.H['APPROVE'][7][0],T.H['REJECT'][2][0]]:
        instances=[];original=T.h.load
        def load(path):
            module=original(path);cls=module.CandidateTable if filename=='agent.py' else module.FrontierLedger;init=cls.__init__
            def keep(self,*a,**kw):init(self,*a,**kw);instances.append(self)
            cls.__init__=keep;return module
        T.h.load=load
        world=T.h.World([T.h.product('a','Widget A',30),T.h.product('b','Widget B',40)],T.QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
        registered=[]
        def on_call(w,name,args):
            q=args.get('content','')
            if name=='message' and 'meaning' in q:
                state=instances[-1]
                witness=next((p.get('meaning_scope',p.get('meaning_binding')) for p in state.pending if p.get('meaning_scope',p.get('meaning_binding'))),None)
                assert witness and witness['question']==q and witness['clause'] in first
                registered.append(witness)
            return None
        world.on_call=on_call
        try:
            run=T.execute(target,world,T.compiled(),interpret=lambda q,k,v:T.interpreted(target,q,v,'no' if T.h.reply_text(v)==first and first in [s for s,p in T.H['REJECT']] else 'yes'))
        finally:T.h.load=original
        expected='b' if first in [s for s,p in T.H['REJECT']] else 'a'
        assert len(registered)==1 and world.purchases==[{'product_id':expected,'quantity':1}]
        rows.append({'candidate':filename,'case':'pre-dispatch-meaning-'+expected,'first':first,'registered_before_dispatch':registered,'purchases':world.purchases,'messages':list(zip(world.messages,world.replies)),'calls':world.calls,'events':run.events,'error':run.error})
after=[F.bound(p) for p in paths]
F.write(F.OUT/'final-traces-v4.json',{'count':len(rows),'inputs_stable':before==after,'after':after,'results':rows,'finished':time.time()})
assert before==after
print(json.dumps({'episodes':len(rows),'inputs_stable':True,'money_episodes':20,'pre_dispatch_registrations':4}))
