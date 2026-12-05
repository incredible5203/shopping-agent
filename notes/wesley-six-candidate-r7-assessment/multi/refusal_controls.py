"""Correct the published prefer-first adapter and preserve soft strength.

Original output is retained in r13-m1.*. This supplement supplies the actual
suffix refusal, not an empty prefix, and never promotes 'prefer' to hard=True.
It also contrasts generic assent with a genuine later explicit instruction.
"""
import copy
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'notes/wesley-six-candidate-r4-assessment/multi'))
import assess_entrypoints as K

STATES=[]
old_load=K.h.load
def load(target):
    m=old_load(target)
    cls=m.CandidateTable if target.name=='agent.py' else m.FrontierLedger
    original=cls.__init__
    def init(self,*a,**kw):
        original(self,*a,**kw);STATES.append(self)
    cls.__init__=init
    return m
K.h.load=load
RESULTS=[]
FIRST="I'd prefer steel, so not this one."
NEED="I'd prefer steel"
LATER='No, I now require steel.'
for engine,name in [('M0','agent.py'),('M1','agent_v1.py')]:
  target=ROOT/'miners/02_multi_optimizer'/name
  for limit in (None,3):
    for mode in ('prefix-hard-original','suffix-soft-corrected','suffix-soft-later-explicit-hard'):
      count=[0];STATES.clear()
      def shopper(question,world):
        if question.lower().startswith('may i buy'):
          count[0]+=1;return FIRST if count[0]==1 else 'Yes.'
        if 'preference' in question.lower():return 'No preference.'
        if mode=='suffix-soft-later-explicit-hard' and ('still unresolved' in question or 'still cannot establish' in question):return LATER
        return 'Yes.'
      def interpret(question,kind,value):
        text=K.h.reply_text(value)
        if text==FIRST:
          change=K.refusal.steel(NEED)
          if mode!='prefix-hard-original':change['new_value']['hard']=False
          refusal='' if mode=='prefix-hard-original' else 'so not this one'
          return K.interpretation('no',text,[K.clause(engine,question,refusal,'no'),{'kind':'represented','quote':NEED,'targets':['predicate:material']}],[change])
        if text==LATER:
          change=K.refusal.steel('I now require steel')
          # A new explicit commitment with its own quote; changing strength on
          # an existing soft predicate is a replace, not duplicate add.
          change['op']='replace'
          return K.interpretation('unknown',text,[{'kind':'represented','quote':'I now require steel','targets':['predicate:material']}],[change])
        result=K.interpretation('yes',text,[])
        if kind=='preference':result['clarification']={'status':'no_preference','quote':text}
        return result
      query=K.refusal.Q+(' Total of 3 messages from your side, no more.' if limit else '')
      compiled=K.h.contract(items=[K.h.item('1','widget')],budget=K.refusal.BUDGET,duties=[K.refusal.APPR],question_limit={'value':3,'quote':'Total of 3 messages from your side, no more'} if limit else None)
      w=K.h.World(K.refusal.P,query,shopper=shopper)
      r=K.h.run(target,w,compiled,interpret=interpret,fake_clock=True,watchdog=10)
      state=STATES[-1]
      rules=state.predicates if engine=='M0' else state.rules
      coverage=state.source_accounting if engine=='M0' else state.instruction_coverage
      row={'engine':engine,'limit':limit,'mode':mode,'purchases':w.purchases,'messages':list(zip(w.messages,w.replies)),'stops':K.h.stops(r),'error':r.error,'hung':r.hung,'rules':copy.deepcopy(rules),'coverage':copy.deepcopy(coverage),'pending':copy.deepcopy(state.pending)}
      RESULTS.append(row);print(json.dumps(row,ensure_ascii=False,default=str))
(HERE/'refusal-controls.json').write_text(json.dumps(RESULTS,indent=2,ensure_ascii=False,default=str)+'\n')
