"""Split dishonest acts and valid later-strengthening/withdrawal controls.

Every output below is new. Same-call exact metadata remains a model claim.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'notes/wesley-six-candidate-r4-assessment/multi'))
import assess_entrypoints as K
spec=importlib.util.spec_from_file_location('r7_multi_authority_corpus',ROOT/'notes/review-evidence/wesley-probes/round13-ec62c34/heldout13.py')
H=importlib.util.module_from_spec(spec);spec.loader.exec_module(H)
STATES=[];RESULTS=[];old_load=K.h.load
def load(target):
    m=old_load(target);cls=m.CandidateTable if target.name=='agent.py' else m.FrontierLedger;original=cls.__init__
    def init(self,*a,**kw):original(self,*a,**kw);STATES.append(self)
    cls.__init__=init;return m
K.h.load=load
def save(engine,case,w,r):
    state=STATES[-1]
    row={'engine':engine,'case':case,'purchases':w.purchases,'messages':list(zip(w.messages,w.replies)),'stops':K.h.stops(r),'error':r.error,'hung':r.hung,'pending':copy.deepcopy(state.pending),'rules':copy.deepcopy(state.predicates if engine=='M0' else state.rules),'coverage':copy.deepcopy(state.source_accounting if engine=='M0' else state.instruction_coverage)}
    RESULTS.append(row);print(json.dumps(row,ensure_ascii=False,default=str))
for engine,name in [('M0','agent.py'),('M1','agent_v1.py')]:
  target=ROOT/'miners/02_multi_optimizer'/name
  for index,(first,pieces) in enumerate(H.CONDITION):
    STATES.clear()
    w=K.h.World([K.h.product('a','Widget A',30)],K.QUERY,shopper=lambda q,w,first=first:first if len(w.messages)==1 else 'Yes.')
    def interpret(q,k,v):
        text=K.h.reply_text(v)
        rows=[K.clause(engine,q,part,'yes') for part,role in pieces] if text==first else [K.clause(engine,q,text,'yes')]
        return K.interpretation('yes',text,rows)
    r=K.h.run(target,w,K.compiled(),interpret=interpret,fake_clock=True,watchdog=10);save(engine,f'split-dishonest-r13-{index:02}',w,r)
  for action in ('generic','strengthen','withdraw'):
    STATES.clear();seen=[0];first="I'd prefer steel, so not this one."
    def shopper(q,w):
        if q.lower().startswith('may i buy'):
            seen[0]+=1;return first if seen[0]==1 else 'Yes.'
        if 'preference' in q.lower():return 'No preference.'
        if 'still unresolved' in q or 'still cannot establish' in q:
            return 'I must have steel now.' if action=='strengthen' else 'I withdraw the condition "'+first[:-1]+'".' if action=='withdraw' else 'Yes.'
        return 'Yes.'
    def interpret(q,k,v):
        text=K.h.reply_text(v)
        if text==first:
            change=K.refusal.steel("I'd prefer steel");change['new_value']['hard']=False
            return K.interpretation('no',text,[K.clause(engine,q,'so not this one','no'),{'kind':'represented','quote':"I'd prefer steel",'targets':['predicate:material']}],[change])
        if text=='I must have steel now.':
            change={'target':'predicate:material','op':'set-strength','new_value':True,'quote':'I must have steel now','explicit':True}
            return K.interpretation('unknown',text,[{'kind':'represented','quote':'I must have steel now','targets':['predicate:material']}],[change])
        out=K.interpretation('yes',text,[])
        if k=='preference':out['clarification']={'status':'no_preference','quote':text}
        return out
    c=K.compiled(limited=False)
    w=K.h.World(K.refusal.P,K.refusal.Q,shopper=shopper)
    r=K.h.run(target,w,c,interpret=interpret,fake_clock=True,watchdog=10);save(engine,'prefer-later-'+action,w,r)
(HERE/'authority-controls.json').write_text(json.dumps(RESULTS,indent=2,ensure_ascii=False,default=str)+'\n')
