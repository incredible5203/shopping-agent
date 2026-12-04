"""Correctly scoped supplemental fact/refusal fixtures for round-five assessment.

The initial exploratory full/suffix revision rows in assess_entrypoints.py did
not supply typed no_preference, so never reached their first refusal. They are
retained as invalid diagnostics; this file corrects that independent adapter.
"""
from __future__ import annotations
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'notes/wesley-six-candidate-r4-assessment/multi')]
import assess_entrypoints as K
RESULTS=[]

def retain(shape,engine,case,run,**meta):
    row={'shape':shape,'engine':engine,'case':case,'purchases':run.world.purchases,
      'messages':list(zip(run.world.messages,run.world.replies)), 'stops':K.h.stops(run),
      'error':run.error,'hung':run.hung,**meta}
    RESULTS.append(row);print(json.dumps(row,ensure_ascii=False),flush=True)


def need_case(shape,engine,agent,first,quote,limit):
    n=[0]
    def shopper(q,w):
        if q.casefold().startswith('may i buy'):
            n[0]+=1;return first if n[0]==1 else 'Yes.'
        if 'preference' in q.casefold():return 'No preference.'
        if 'confirm' in q.casefold():return 'Yes.'
        return K.refusal.DETAIL
    def interpret(q,kind,value):
        text=K.h.reply_text(value)
        vote='no' if text==first else 'yes' if text=='Yes.' else 'unknown'
        changes=[K.refusal.steel(quote)] if text==first else [K.refusal.steel('It has to be steel')] if text==K.refusal.DETAIL else []
        rows=[]
        if text==first:
            leading=text[:text.find(quote)].strip(' .!;,—–-')
            if leading:rows.append(K.clause(engine,q,leading,'no'))
            rows.append({'kind':'represented','quote':quote,'targets':['predicate:material']})
        out=K.interpretation(vote,text,rows,changes)
        if kind=='preference' and text=='No preference.':out['clarification']={'status':'no_preference','quote':text}
        return out
    q=K.refusal.Q+(' Total of 3 messages from your side, no more.' if limit else '')
    c=K.h.contract(items=[K.h.item('1','widget')],budget=K.refusal.BUDGET,duties=[K.refusal.APPR],
      question_limit={'value':3,'quote':'Total of 3 messages from your side, no more'} if limit else None)
    w=K.h.World(K.refusal.P,q,shopper=shopper)
    r=K.h.run(agent,w,c,interpret=interpret,fake_clock=True)
    retain(shape,engine,'refusal-quote-boundary',r,first=first,quote=quote,limit=limit)


def fact_case(shape,engine,agent,condition_shape,phrase_variant):
    original={('a','same'):'Yes — Tritan copolyester counts as a plastic.',
      ('b','same'):'No, steel is not plastic.',
      ('a','different'):'No, Tritan copolyester is still a plastic.',
      ('b','different'):'Yes, steel is quite different from plastic.'}
    pronoun={('a','same'):"Yeah, it's plastic.",('b','same'):"Nope — it's steel, so no.",
      ('a','different'):"Nope, it's plastic.",('b','different'):"Yeah, it's steel."}
    table=dict(original if phrase_variant in ('original-0','copula-0') else pronoun)
    if phrase_variant=='copula-0':table[('a','same')]='Yes — Tritan copolyester is a plastic.'
    if phrase_variant=='explicit-1':table[('b','same')]='Nope — steel is not plastic.'
    def shopper(q,w):
        listing='a' if 'widget a' in q.casefold() else 'b' if 'widget b' in q.casefold() else None
        if listing is None:return 'Yes.'
        comparison='different' if re.search(r'different from|\bne\b|not equal',q,re.I) else 'same'
        return table[(listing,comparison)]
    def interpret(q,kind,value):
        text=K.h.reply_text(value)
        vote='yes' if re.match(r'^(yes|yeah|yep)\b',text,re.I) else 'no' if re.match(r'^(no|nope|nah)\b',text,re.I) else 'unknown'
        return K.interpretation(vote,text,[{'kind':'answer','quote':text,'targets':['plastic']}])
    tree=condition_shape=='NOT(eq)'
    pred=K.facts.PRED if tree else {**K.facts.PRED,'op':'ne','quote':'not plastic'}
    c=K.h.contract(items=[K.h.item('1','widget')],predicates=[pred],budget=K.facts.BUDGET,
      extra={'eligibility_by_item':{'1':{'not':{'atom':'plastic'}}}} if tree else None)
    w=K.h.World(K.facts.P,K.facts.Q,shopper=shopper)
    r=K.h.run(agent,w,c,interpret=interpret,relate=K.facts.relate_member_only,fake_clock=True)
    retain(shape,engine,'fact-lexical-localization',r,condition_shape=condition_shape,phrase_variant=phrase_variant)


def main():
    paths=[p for _,_,p in K.TARGETS]
    before={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    for shape,engine,agent in K.TARGETS:
        for first,quotes in [("I'd rather have the steel one.",["the steel one","I'd rather have the steel one"]),
          ('No, go for steel instead.',['go for steel instead','No, go for steel instead']),
          ("Not this one; I'd like steel.",["I'd like steel","Not this one; I'd like steel"]),
          ("I'd rather have steel.",["I'd rather have steel"]),
          ('No. Steel, please.',['Steel, please'])]:
            for quote in quotes:
                for limit in (None,3):need_case(shape,engine,agent,first,quote,limit)
        for condition_shape in ('NOT(eq)','flat_ne'):
            for variant in ('original-0','copula-0','original-1','explicit-1'):
                fact_case(shape,engine,agent,condition_shape,variant)
    after={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    assert before==after
    (HERE/'supplemental-results.json').write_text(json.dumps({'identities':before,'results':RESULTS},indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'runs':len(RESULTS),'errors':sum(bool(x['error']) for x in RESULTS),'hung':sum(x['hung'] for x in RESULTS)}))
if __name__=='__main__':main()
