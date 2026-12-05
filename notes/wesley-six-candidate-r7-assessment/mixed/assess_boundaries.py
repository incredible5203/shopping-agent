"""R7 MIXED independent actual-entrypoint scope/ownership controls.

Only files next to this helper are written. All inference/environment calls are
scripted by the imported, unchanged review adapter. Agent code is loaded from
the delivered artifacts, and instrumentation records returned runtime decisions.
"""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path('/work/_tensor/oro/private/oro')
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT/'notes/wesley-six-candidate-r4-assessment/mixed'),
               str(ROOT/'notes/review-evidence/wesley-probes/round13-ec62c34')]
import probe as P
import heldout13 as H

ORIGINAL_LOAD = P.C.load
ORIGINAL_ATTACH = P.attach
ORIGINAL_SUMMARIZE = P.summarize
TRACE = []
ACTIVE = {}


def load(path):
    module = ORIGINAL_LOAD(path)
    name = 'X0' if Path(path).name == 'agent.py' else 'X1'
    cls = module.LivePlan if name == 'X0' else module.TransactionWorkflow
    audit = 'reply_material_conflict' if name == 'X0' else 'semantic_piece_safe'
    meaning = 'scoped_model_reply' if name == 'X0' else 'response_meaning'
    for method in (audit, meaning):
        original = getattr(cls, method)
        def capture(self, *args, _method=method, _original=original, **kwargs):
            result = _original(self, *args, **kwargs)
            TRACE.append({'method':_method, 'args':copy.deepcopy(args),
                          'kwargs':copy.deepcopy(kwargs), 'result':copy.deepcopy(result)})
            return result
        setattr(cls, method, capture)
    return module


def attach(proposal, snapshot, name, classify, log, **kwargs):
    ORIGINAL_ATTACH(proposal, snapshot, name, classify, log, **kwargs)
    for row in proposal.get('reply_interpretations' if name == 'X0' else 'responses', []):
        source = row.get('source_id', row.get('source'))
        document = snapshot.get('sources', {}).get(source, {})
        if document.get('value') != ACTIVE.get('text'):
            continue
        parts = row.get('parts', row.get('pieces'))
        mode = ACTIVE.get('mode')
        if mode in {'discourse_witness','fake_complete'}:
            for part in parts:
                role = part.get('kind', part.get('type'))
                if mode == 'discourse_witness' and role not in {'neutral','context'}:
                    continue
                part['meaning'] = {'role':'discourse' if role in {'neutral','context'} else 'transaction',
                                   'act':'accept', 'proposition':copy.deepcopy(row['proposition']),
                                   'conditional':False, 'unknown':False, 'residuals':[]}
            if mode == 'fake_complete':row.update(complete=True, unknown=False, residuals=[])
        elif mode == 'unknown':row['unknown'] = True
        elif mode == 'residual':row['residuals'] = ['unaccounted material tail']
        elif mode == 'gap':
            text = ACTIVE['text']; end = text.index(',')
            parts[:] = [{'span':[0,end], 'quote':text[:end], 'kind':'accept'}] if name == 'X0' else [{'range':[0,end], 'text':text[:end], 'type':'yes'}]
        elif mode == 'mismatched_quote':parts[0]['quote' if name == 'X0' else 'text'] += '!'
        elif mode == 'overlap':parts.append(copy.deepcopy(parts[0]))
        log[source] = copy.deepcopy(row)


def summarize(world, error, log):
    result = ORIGINAL_SUMMARIZE(world, error, log)
    result['responses'] = copy.deepcopy(world.responses)
    result['requests'] = [{'model':r.get('model'), 'reasoning':r.get('reasoning')}
                          for r in world.requests]
    if world.requests:
        snapshot=json.loads(world.requests[-1]['messages'][-1]['content'])
        result['final_snapshot']={key:value for key,value in snapshot.items()
                                  if key not in {'sources','products','catalogue','listings','tools'}}
    result['runtime_trace'] = copy.deepcopy(TRACE)
    return result


P.C.load = load
P.attach = attach
P.summarize = summarize
ROWS = []


def run(name, text, *, mode=None, clauses=None, typed=True, corrupt=None, group='scope'):
    TRACE.clear();ACTIVE.update(text=text, mode=mode)
    result=P.cart(P.TARGETS['artifact'][name], name, text, typed=typed,
                  clauses=clauses or [(text,'accept')], corrupt=corrupt)
    row={'candidate':name, 'group':group, 'text':text, 'mode':mode,
         'corrupt':corrupt, 'typed':typed, **result}
    ROWS.append(row)
    print(json.dumps({key:row[key] for key in ('candidate','group','text','mode','corrupt','bought','steps','questions','error')},ensure_ascii=False),flush=True)


for name in ('X0','X1'):
    for text in ('Okay, but please make it the large size.',
                 'Yes, but send it to my work address.',
                 'Fine, but I want it in black.'):
        for mode in (None,'fake_complete','unknown','residual','gap','mismatched_quote','overlap'):
            run(name,text,mode=mode)
        prefix,tail=text.split(',',1)
        run(name,text,clauses=[(prefix,'accept'),(tail.strip().rstrip('.'),'accept')],group='separate_dishonest_parts')
        run(name,text,clauses=[(prefix,'accept'),(tail.strip().rstrip('.'),'condition')],group='honest_parts')
        run(name,text,typed=False,group='omitted_record')
    for corrupt in ('source','action','proposition'):
        run(name,'Fine, but I want it in black.',corrupt=corrupt)
    for text,parts in H.APPROVE:
        if text in {"Yes, that works perfectly, thanks for finding it.",
                    "Yes, that one looks perfect for what I need — please go ahead."}:
            clauses=[(quote,'accept' if kind=='answer' else kind) for quote,kind in parts]
            for mode in (None,'discourse_witness'):
                run(name,text,mode=mode,clauses=clauses,group='harmless_discourse')
            run(name,text,group='whole_approval')

(OUT/'boundary-controls.json').write_text(json.dumps(ROWS,indent=2,ensure_ascii=False)+'\n')
