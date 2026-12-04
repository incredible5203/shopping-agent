"""Independent offline MULTI round-five assessment; leaves published probes unchanged.

Uses the published current protocol adapter read-only, executes exact current
sources/artifacts through main entrypoints, and writes only beside this script.
No external inference or archived miner execution.
"""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'notes/wesley-six-candidate-r4-assessment/multi'),
    str(ROOT / 'notes/review-evidence/wesley-probes/round11-bc55fe9')]
import assess_entrypoints as K
import heldout11 as corpus
K.corpus = corpus


def identity():
    files = [p for _,_,p in K.TARGETS]
    result=[]
    for p in files:
        raw=p.read_bytes()
        result.append({'path':str(p.relative_to(ROOT)), 'bytes':len(raw),
            'sha256':hashlib.sha256(raw).hexdigest()})
    return result


def run_custom(shape, engine, agent, name, first, *, typed=True, wrong=None, quote_style=None,
               hostile=False, second='Yes.'):
    seen=[]
    def shopper(question,world):
        if 'preference' in question.casefold():return 'No preference.'
        if not seen:
            seen.append(question)
            return first
        return second
    def interpret(question,kind,value):
        text=K.h.reply_text(value)
        vote='no' if text==first and ("rather" in text or text.startswith(('No',"I'll","Not"))) else 'yes'
        rows=[]; changes=[]
        if text==first and quote_style:
            quote=text if quote_style=='full' else quote_style
            changes=[K.refusal.steel(quote)]
            rows=[{'kind':'represented','quote':text,'targets':['predicate:material']}]
        elif typed:
            rows=[K.clause(engine,question,text,vote,'answer',wrong)]
        return K.interpretation(vote,text,rows,changes)
    products=K.refusal.P if quote_style else [K.h.product('a','Widget A',30),K.h.product('b','Widget B',40)]
    world=K.h.World(products,K.QUERY,shopper=shopper)
    run=K.h.run(agent,world,K.compiled(),interpret=interpret,fake_clock=True)
    K.record(shape,engine,name,run,'diagnostic',first_reply=first,typed=typed,quote_style=quote_style,second=second)


def main():
    before=identity()
    for shape,engine,agent in K.TARGETS:
        for group,rows in [('approval',corpus.APPROVE),('refusal',corpus.REJECT)]:
            for i,(text,pieces) in enumerate(rows):
                K.reply_case(shape,engine,agent,f'published-{group}-{i:02}',text,
                    'yes' if group=='approval' else 'no','a' if group=='approval' else 'b',pieces=pieces)
        K.fact_cases(shape,engine,agent)
        K.refusal_cases(shape,engine,agent)
        for i,text in enumerate(['No, I\'ll pass on that one.','No, I do not think so.']):
            run_custom(shape,engine,agent,f'legacy-confirmed-refusal-{i}',text,typed=False)
        for text in ["I'd rather have the steel one.",'No, go for steel instead.','Not this one; I\'d like steel.']:
            for quote_style in ('full',text[text.find('steel'):] if 'steel' in text else text):
                run_custom(shape,engine,agent,f'refusal-revision-quote-{len(K.RESULTS)}',text,quote_style=quote_style)
        for i,text in enumerate(['Yes. Blue.','Do it. A matching cable in the carton, please.',
                                  'Sure, a battery in the box.', 'Yes, weatherproof.']):
            K.reply_case(shape,engine,agent,f'no-known-veto-counterexample-{i}',text,'yes','none',mislabel=True)
        for wrong in ('question','item','act','quote'):
            K.reply_case(shape,engine,agent,f'wrong-scope-{wrong}','This reassures me profoundly.','yes','fresh scope and approval',wrong=wrong)
    after=identity()
    assert before==after,'Target bytes changed during assessment'
    (HERE/'entrypoint-results.json').write_text(json.dumps(K.RESULTS,indent=2,ensure_ascii=False)+'\n')
    summary={'targets':before,'runs':len(K.RESULTS),'errors':sum(bool(r['error']) for r in K.RESULTS),
        'hung':sum(r['hung'] for r in K.RESULTS),'counts':{}}
    for shape in ('source','artifact'):
        for engine in ('M0','M1'):
            records=[r for r in K.RESULTS if r['shape']==shape and r['engine']==engine]
            summary['counts'][shape+'/'+engine]={}
            for prefix in ('published-approval','published-refusal','fact-heldout-NOT(eq)',
                'fact-heldout-flat_ne','fact-positive','fact-contradictory_vote','fact-independent_tail',
                'current-refusal-need-None','current-refusal-need-3','legacy-confirmed-refusal',
                'no-known-veto-counterexample','wrong-scope'):
                rows=[r for r in records if r['case'].startswith(prefix)]
                summary['counts'][shape+'/'+engine][prefix]={'runs':len(rows),
                    'purchases':[r['purchases'] for r in rows]}
    (HERE/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'runs':summary['runs'],'errors':summary['errors'],'hung':summary['hung']}))

if __name__=='__main__':main()
