"""Read-only actual-entrypoint replay of the five published legacy rejections."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'notes/wesley-six-candidate-r4-assessment/multi'),
 str(ROOT/'notes/review-evidence/wesley-probes/round10-06c1461')]
import assess_entrypoints as K
import heldout10 as old
for shape,engine,agent in K.TARGETS:
 for index,(text,pieces) in enumerate(old.REJECT):
  def shopper(q,w,text=text):return text if len(w.messages)==1 else 'Yes.'
  w=K.h.World([K.h.product('a','Widget A',30,colour='red'),K.h.product('b','Widget B',40,colour='red')],K.QUERY,shopper=shopper)
  r=K.h.run(agent,w,K.compiled(),interpret=K.h.interpreter({text:('no',[]),'Yes.':('yes',[]),'No preference.':('unknown',[])}),fake_clock=True)
  K.record(shape,engine,f'legacy-{index}',r,'b',first_reply=text)
(HERE/'legacy-results.json').write_text(json.dumps(K.RESULTS,indent=2,ensure_ascii=False)+'\n')
assert all(row['purchases']==[{'product_id':'b','quantity':1}] and not row['error'] and not row['hung'] for row in K.RESULTS)
print(json.dumps({'runs':len(K.RESULTS),'all_choose_b':True}))
