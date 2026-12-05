"""Focused R8 diagnostic controls, with full actual-entrypoint state traces."""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import replay as R
K,T,H=R.K,R.T,R.H
ROOT,OUT=R.ROOT,R.OUT
RESULTS=[]

def clean(value):
    if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple,set)):return [clean(v) for v in value]
    return value


def episode(mode,engine,target,name,world,contract,**kwargs):
    states=[]
    original=K.h.load
    def capture(path):
        module=original(path)
        cls=module.FrontierLedger if engine=='M1' else module.CandidateTable
        init=cls.__init__
        def remember(self,*args,**kw):
            init(self,*args,**kw);states.append(self)
        cls.__init__=remember
        return module
    K.h.load=capture
    try:run=K.h.run(target,world,contract,fake_clock=True,watchdog=10,**kwargs)
    finally:K.h.load=original
    state=states[-1] if states else None
    row={'mode':mode,'engine':engine,'target':R.bound(target),'case':name,'query':world.query,'contract':contract,'purchases':world.purchases,'messages':list(zip(world.messages,world.replies)),'calls':world.calls,'events':run.events,'error':run.error,'hung':run.hung,'model_contexts':[json.loads(p['messages'][-1]['content']) for p in run.proxy.requests],'models':[p['model'] for p in run.proxy.requests]}
    if state is not None:
        row['state']={key:getattr(state,key,None) for key in ('pending','predicates','rules','approved','consent','refused_selections','declined_selections','request_revision','epoch','source_accounting','instruction_coverage','clarifications','answers','condition_answers','budget')}
    RESULTS.append(clean(row))
    print(json.dumps({key:row[key] for key in ('mode','engine','case','purchases','messages','error','hung')},default=str),flush=True)
    assert not run.error and not run.hung


def main():
    paths={Path(__file__).resolve(),OUT/'replay.py',ROOT/'tests/test_multi_r7_remediation.py',ROOT/'tests/test_multi_r6_remediation.py'}
    paths.update(p for p in R.PROBES.rglob('*') if p.is_file())
    paths.update(row[2] for row in K.TARGETS)
    before=[R.bound(p) for p in sorted(paths)]
    R.write(OUT/'focused-v2-invocation.json',{'argv':sys.argv,'cwd':os.getcwd(),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'inputs':before,'started':time.time(),'network':False,'inference':'scripted; no live provider'})
    first=H.APPROVE[7][0]
    for mode,engine,target in K.TARGETS:
        for later in ['Please drop "Yes, I approve of that one".','Remove "Yes, I approve of that one".','I no longer require "Yes, I approve of that one".','Yes, only permission for that exact proposal, nothing else.']:
            def shopper(q,w,later=later):
                if len(w.messages)==1:return first
                return 'Yes.' if q.startswith('May I buy') else later
            def interpret(q,k,v):return T.interpreted(target,q,v)
            world=K.h.World([K.h.product('a','Widget A',30)],K.QUERY,shopper=shopper)
            episode(mode,engine,target,'withdrawal-variant-'+later,world,K.compiled(),interpret=interpret)
        for phrase in ['short of 30 credits','below the 30 credits mark','at or below 30 credits','above the 30 credits threshold']:
            for price in [29,30,31]:
                query='Buy one widget '+phrase+'.'
                contract=K.h.contract(items=[K.h.item('1','widget')],budget={'value':30,'unit':'credits','quote':'30 credits'})
                world=K.h.World([K.h.product('a','Widget A',price)],query)
                episode(mode,engine,target,'money-boundary-'+phrase+'-'+str(price),world,contract)
        for explicit in [False,True]:
            # A bare exact answer resolves only the fact asked; it is not order consent.
            def shopper(question,world):
                low=question.casefold()
                if low.startswith('may i buy'):return 'No.' if explicit else 'Yes, steel is not plastic.'
                listing='a' if 'widget a' in low else 'b' if 'widget b' in low else None
                if listing is None:return 'No preference.'
                different=bool(__import__('re').search(r'different from|\bne\b|not equal',low))
                truth=(listing=='a') is (not different)
                return 'Yes.' if truth else 'No.'
            def interpret(q,k,v):
                text=K.h.reply_text(v)
                return K.interpretation('yes' if text.startswith('Yes') else 'no',text,[{'kind':'answer','quote':text,'targets':['plastic']}])
            query=K.facts.Q+(' Ask for my approval before buying.' if explicit else '')
            contract=K.h.contract(items=[K.h.item('1','widget')],predicates=[{**K.facts.PRED,'op':'ne','quote':'not plastic'}],budget=K.facts.BUDGET,duties=[K.h.approval_duty('Ask for my approval before buying')] if explicit else [])
            world=K.h.World(K.facts.P,query,shopper=shopper)
            episode(mode,engine,target,'atomic-fact-role-'+str(explicit),world,contract,relate=K.facts.relate_member_only,interpret=interpret)
    after=[R.bound(p) for p in sorted(paths)]
    assert before==after
    R.write(OUT/'focused-v2-results.json',{'invocation':R.bound(OUT/'focused-v2-invocation.json'),'inputs_stable':True,'after':after,'count':len(RESULTS),'results':RESULTS,'finished':time.time()})


if __name__=='__main__':main()
