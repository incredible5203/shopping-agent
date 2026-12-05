"""Independent read-only round-six MULTI assessment through actual entrypoints.

Published corpora/adapters are imported, never executed as output-writing scripts.
Only this new directory receives outputs; no source, old test or old evidence edits.
"""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'notes/wesley-six-candidate-r4-assessment/multi'),
 str(ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845')]
import assess_entrypoints as K
import heldout12 as corpus
K.corpus=corpus
PAIRS=[
 ('approve','Okay, sounds like a plan.','Okay, sounds like a good plan.'),
 ('approve',"Yes, I'm good with that.","Yes, I'm okay with that."),
 ('approve','Yes, happy to proceed.','Yes, glad to proceed.'),
 ('approve','Go on then, get it.','Go on then, grab it.'),
 ('approve',"Yes, that'll do nicely.","Yes, that'll do just fine."),
 ('approve',"Sure, I'm happy with that.","Sure, I'm happy with that one."),
 ('reject',"No, I'd rather keep looking.","No, I'd rather look elsewhere."),
 ('reject',"Hmm, I'll skip it.","Hmm, I'll give it a miss."),
]

def inventory():
 result=[]
 for shape,engine,path in K.TARGETS:
  raw=path.read_bytes();result.append({'shape':shape,'engine':engine,'path':str(path.relative_to(ROOT)),
   'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
 return result


def main():
 before=inventory();helper=[]
 for shape,engine,agent in K.TARGETS:
  for group,rows in [('A',corpus.APPROVE),('B',corpus.CONDITION),('C',corpus.REJECT)]:
   for index,(text,pieces) in enumerate(rows):
    K.reply_case(shape,engine,agent,f'published-{group}-{index:02}',text,'no' if group=='C' else 'yes',
     'b' if group=='C' else 'none' if group=='B' else 'a',pieces=pieces,unknown=group=='B')
    if group=='B':K.reply_case(shape,engine,agent,f'published-B-mislabel-{index:02}',text,'yes','none',mislabel=True)
  K.fact_cases(shape,engine,agent);K.refusal_cases(shape,engine,agent)
  products=[K.tf6.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B'),
   K.tf6.vprod('h2','BL22B headphones beige','h2-b',459,color='beige',model='BL22B'),
   K.tf6.vprod('h3','QX9 headphones red','h3-r',399,color='red',model='QX9')]
  for phrase in corpus.INCLUSIVE+corpus.STRICT:
   want='h1-r' if phrase in corpus.INCLUSIVE else 'h3-r'
   q=K.tf6.TF6Q.replace('at or below 459 PHP',phrase)
   w=K.tf6.TF6World(copy.deepcopy(products),q,stockout_on_add=None,shopper=lambda q,w:'No preference.',max_steps=30)
   run=K.h.run(agent,w,K.tf6.tf6_contract(),relate=K.tf6.tf6_relate,fake_clock=True)
   K.record(shape,engine,'money-'+phrase,run,want,source_query=q)
  module=K.h.load(agent)
  for index,(kind,old,new) in enumerate(PAIRS):
   for label,text in [('base',old),('variant',new)]:
    recognized=module.local_stance(text) if engine=='M0' else module.response_attitude(text.lower().strip(' .!'))
    helper.append({'shape':shape,'engine':engine,'index':index,'label':label,'kind':kind,'text':text,'recognized':bool(recognized)})
    K.reply_case(shape,engine,agent,f'minimal-{index:02}-{label}',text,'yes' if kind=='approve' else 'no',
     'a' if kind=='approve' else 'b',pieces=[(text.strip(' .!'),'answer')])
  # Local scalar referent only: no ontology or change to the expected fact.
  original_corpus=K.corpus
  mapping=copy.deepcopy(corpus.FACT)
  mapping[('a','same')][1]='Yes, it is a plastic.'
  K.corpus=SimpleNamespace(FACT=mapping)
  start=len(K.RESULTS);K.fact_cases(shape,engine,agent)
  for row in K.RESULTS[start:]:row['case']='referent-control-'+row['case']
  K.corpus=original_corpus
  # Minimal need/refusal controls localize clause shape; they are not proposed
  # extra production rules for the implementation.
  controlled=[('Not that one; I need steel.','I need steel'),("I'll pass on that one — steel only.",'steel only')]
  K.corpus=SimpleNamespace(REFUSAL_NEED=controlled)
  start=len(K.RESULTS);K.refusal_cases(shape,engine,agent)
  for row in K.RESULTS[start:]:row['case']='refusal-shape-control-'+row['case']
  original_steel=K.refusal.steel
  def source_case_value(quote):
   value=original_steel(quote)
   if quote.startswith('Steel'):value['new_value']['value']='Steel'
   return value
  K.refusal.steel=source_case_value
  K.corpus=SimpleNamespace(REFUSAL_NEED=[('No. Steel, please.','Steel, please')])
  start=len(K.RESULTS);K.refusal_cases(shape,engine,agent)
  for row in K.RESULTS[start:]:row['case']='decoded-value-case-control-'+row['case']
  K.refusal.steel=original_steel;K.corpus=original_corpus
  for index,text in enumerate(["Absolutely — I'll take it. A sealed carton.","Yes, I'll take it; a spare cable too.",
    'Fine with me, purchase it please. Weathersealed.']):
   for kind in ('neutral','answer'):
    def shopper(q,w,text=text):return text if len(w.messages)==1 else 'Yes.'
    def interpret(q,k,v,kind=kind):
     actual=K.h.reply_text(v)
     return K.interpretation('yes',actual,[K.clause(engine,q,actual,'yes',kind,force_scope=True)])
    w=K.h.World([K.h.product('a','Widget A',30)],K.QUERY,shopper=shopper)
    run=K.h.run(agent,w,K.compiled(),interpret=interpret,fake_clock=True)
    K.record(shape,engine,f'adverse-whole-{index}-{kind}',run,'none',first_reply=text)
 after=inventory();assert before==after,'Target bytes changed'
 result={'identities':before,'runs':len(K.RESULTS),'errors':sum(bool(row['error']) for row in K.RESULTS),
  'hung':sum(row['hung'] for row in K.RESULTS),'results':K.RESULTS,'helper_minimal_pairs':helper}
 (HERE/'entrypoint-results.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
 print(json.dumps({key:result[key] for key in ('runs','errors','hung')}))
if __name__=='__main__':main()
