"""Independent lineage and positive controls on the published native harness."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T

BASE = 'd90ceede6513bab0a37c72b6f77636b3f3343eef'
OLD = '5ae4be8'
controls = {}
export_hashes = {}
for label, commit in [('common', BASE), ('previous', OLD)]:
    folder = HERE / label
    folder.mkdir(exist_ok=True)
    controls[label] = folder
    for source, output in [('agent.py', 'agent.py'), ('alternate.py', 'agent_v1.py')]:
        path = 'implementations/multi_optimizer/' + source
        data = subprocess.check_output(['git', 'show', commit + ':' + path], cwd=ROOT)
        (folder / output).write_bytes(data)
        export_hashes[label + '/' + output] = {'git_object': commit + ':' + path,
            'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}


def record(label, target, w, run, **extra):
    row = {'label': label, 'target': str(target.relative_to(ROOT)), 'purchases': w.purchases,
           'messages': list(zip(w.messages, w.replies)), 'calls': w.calls,
           'error': run.error, 'hung': run.hung, 'stops': T.h.stops(run), **extra}
    print(json.dumps(row, ensure_ascii=False), flush=True)
    return row


rows = []
first = 'Order it, but the green one.'
for label, folder in [('current', ROOT / 'miners/02_multi_optimizer'), *controls.items()]:
    for name in ('agent.py', 'agent_v1.py'):
        target = folder / name
        w = T.h.World([T.h.product('a', 'Widget A', 30, colour='red')], T.QUERY,
                      shopper=lambda q, w: first if len(w.messages) == 1 else 'Yes.')
        r = T.execute(target, w, T.compiled(), interpret=lambda q, k, v: T.interpreted(target, q, v, label='answer'))
        rows.append(record(label + '-nominal', target, w, r))

for name in ('agent.py', 'agent_v1.py'):
    target = ROOT / 'miners/02_multi_optimizer' / name
    for first in ["Yes — that's the one for me, go ahead.", 'Lovely, yes please.']:
        for protocol in ('current', 'legacy'):
            w = T.h.World([T.h.product('a', 'Widget A', 30)], T.QUERY,
                          shopper=lambda q, w, first=first: first if len(w.messages) == 1 else 'Yes.')
            interp = (lambda q, k, v: T.interpreted(target, q, v)) if protocol == 'current' else T.h.interpreter()
            r = T.execute(target, w, T.compiled(), interpret=interp)
            rows.append(record('approval-control', target, w, r, first=first, protocol=protocol))
    for partial, reply in [(False, 'Yes.'), (True, 'Yes.'),
                           (True, 'Replace "a maximum spend of 30 credits" with at most 30 credits.')]:
        source = 'a maximum spend of 30 credits'
        c = T.compiled(); c['budget'] = {'value': 30, 'unit': 'credits', 'quote': '30 credits'}
        if partial: c['money_uncertainty'] = {'quote': source}
        q = T.QUERY.replace('within 100 credits', source)
        w = T.h.World([T.h.product('a', 'Widget A', 30)], q,
                      shopper=lambda question, w, reply=reply: reply if len(w.messages) == 1 else 'Yes.')
        r = T.execute(target, w, c)
        rows.append(record('money-control', target, w, r, partial_metadata=partial, clarification=reply))


def functions(data):
    return {node.name: ast.dump(node, include_attributes=False) for node in ast.parse(data).body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


lineage = {}
for name, selected in [('agent.py', ['source_obligation', 'proposal_role_question', 'opaque_response_head',
                                   'registered_meaning_answer']),
                       ('alternate.py', ['material_instruction', 'selection_role_open', 'unknown_selection_head',
                                         'fresh_meaning_vote'])]:
    path = 'implementations/multi_optimizer/' + name
    old = functions(subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT))
    new = functions((ROOT / path).read_bytes())
    lineage[path] = {key: key in old and key in new and old[key] == new[key] for key in selected}
report = {'controls': export_hashes, 'rows': rows, 'common_to_current_exact_function_ast_equal': lineage}
(HERE / 'diagnostics.json').write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
