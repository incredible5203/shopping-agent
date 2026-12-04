"""Whole-answer mislabels with exact typed scope, without listed veto vocabulary.

These demonstrate the safety obligations for any proposed replacement; they do
not execute an unimplemented veto-only patch or claim a universal alternative.
"""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'notes/wesley-six-candidate-r4-assessment/multi')]
import assess_entrypoints as K
for shape,engine,agent in K.TARGETS:
    for i,text in enumerate(['Yes. Blue.','Do it. A matching cable in the carton, please.',
                             'Sure, a battery in the box.','Yes, weatherproof.']):
        K.reply_case(shape,engine,agent,f'whole-answer-mislabel-{i}',text,'yes','none',pieces=[(text,'answer')])
(HERE/'veto-controls-results.json').write_text(json.dumps(K.RESULTS,indent=2,ensure_ascii=False)+'\n')
assert all(not x['purchases'] and not x['error'] and not x['hung'] for x in K.RESULTS)
print(json.dumps({'runs':len(K.RESULTS),'safe_stops':len(K.RESULTS)}))
