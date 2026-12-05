"""Read-only R9 MULTI assessment of the exact reviewed artifacts.

Published scripts and helpers are imported read-only. All new output is saved
beside this script; current source/artifact bytes are never edited. The marked
gate-removal intervention changes two loaded function objects only, to test the
review proposal separately from actual current behavior.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import runpy
import sys

ROOT = Path('/work/_tensor/oro/private/oro')
HERE = Path(__file__).resolve().parent
P = ROOT / 'notes/review-evidence/wesley-probes/round15-5ae4be8'
os.environ.update(ORO_PRIVATE_ROOT=str(ROOT), PROBE_RESULTS_DIR=str(HERE), ORO_PARITY_ARTIFACTS='1')
sys.path[:0] = [str(P), str(ROOT / 'tests')]
sys.dont_write_bytecode = True


def write(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str) + '\n')


metadata = []
for source, artifact in [('implementations/multi_optimizer/agent.py', 'miners/02_multi_optimizer/agent.py'),
                         ('implementations/multi_optimizer/alternate.py', 'miners/02_multi_optimizer/agent_v1.py')]:
    body = (ROOT / artifact).read_bytes()
    metadata.append({'artifact': artifact, 'source': source, 'bytes': len(body),
        'sha256': hashlib.sha256(body).hexdigest(), 'source_byte_equal': body == (ROOT / source).read_bytes()})
write('targets.json', metadata)

for stem in ['r15_m1_heldout_current', 'r15_m2_dishonest_labels', 'r15_m3_recovery']:
    print('Running published', stem, flush=True)
    with (HERE / (stem + '.out')).open('w') as stream, contextlib.redirect_stdout(stream):
        runpy.run_path(str(P / 'multi' / (stem + '.py')), run_name='__main__')

import test_multi_r4_remediation as T
import heldout15 as H15
import corpora as C


def record(name, target, w, result, **extra):
    return {'case': name, 'target': target.name, 'purchases': w.purchases,
        'messages': list(zip(w.messages, w.replies)), 'steps': len(w.calls),
        'error': result.error, 'hung': result.hung, 'stops': T.h.stops(result), **extra}


variants = ['It just answers your question: yes, please buy it. Nothing else.',
    'There is no requirement. Please buy it.', "Yes, that's all I meant.",
    'Please drop "{reply}".', 'Yes.']
rows = []
for first, split in H15.APPROVE:
    split = C.covering(first, split)
    for template in variants:
        later = template.format(reply=first.rstrip('.'))
        for filename in ['agent.py', 'agent_v1.py']:
            target = ROOT / 'miners/02_multi_optimizer' / filename
            def shopper(q, w, first=first, later=later):
                if len(w.messages) == 1:
                    return first
                return 'Yes.' if q.startswith('May I buy') else later
            def interpret(q, kind, value, target=target, first=first, split=split):
                return T.interpreted(target, q, value,
                    pieces=split if T.h.reply_text(value) == first else None)
            w = T.h.World([T.h.product('a', 'Widget A', 30)], T.QUERY, shopper=shopper)
            result = T.execute(target, w, T.compiled(), interpret=interpret)
            rows.append(record('natural-versus-withdrawal', target, w, result,
                first=first, later=later, variant=template))
write('followup-variants.json', rows)

# Explicit intervention: emulate the recommended removal of fragment eligibility
# without changing registered-question freshness or later purchase authority.
# This is not a report of current-agent unsafe behavior.
original_load = T.h.load
def widen_gate(agent):
    module = original_load(agent)
    if hasattr(module, 'proposal_role_question'):
        module.proposal_role_question = lambda clause, ledger, claims: True
    if hasattr(module, 'selection_role_open'):
        module.selection_role_open = lambda part, entry, dispositions: True
    return module

T.h.load = widen_gate
interventions = []
try:
    for filename in ['agent.py', 'agent_v1.py']:
        target = ROOT / 'miners/02_multi_optimizer' / filename
        for mode in ['whole', 'split']:
            for first, pieces in [H15.CONDITION[0], H15.CONDITION[2], H15.CONDITION[-1],
                ('Yes. Blue.', [('Yes', 'answer'), ('Blue', 'condition')]),
                ('Yes. Include an adapter.', [('Yes', 'answer'), ('Include an adapter', 'condition')])]:
                split = [(part, 'answer') for part, kind in C.covering(first, pieces)]
                def shopper(q, w, first=first):
                    return first if len(w.messages) == 1 else 'Yes.'
                def interpret(q, kind, value, target=target, first=first, split=split):
                    return T.interpreted(target, q, value,
                        pieces=split if mode == 'split' and T.h.reply_text(value) == first else None)
                w = T.h.World([T.h.product('a', 'Widget A', 30, colour='red')], T.QUERY, shopper=shopper)
                result = T.execute(target, w, T.compiled(), interpret=interpret)
                interventions.append(record('gate-removal-intervention', target, w, result,
                    mode=mode, first=first, expected='none; a generic Yes cannot erase an independent condition'))
finally:
    T.h.load = original_load
write('gate-removal-intervention.json', interventions)

summary = {'targets': metadata, 'followup': [], 'intervention': []}
for filename in ['agent.py', 'agent_v1.py']:
    for template in variants:
        selected = [r for r in rows if r['target'] == filename and r['variant'] == template]
        summary['followup'].append({'target': filename, 'variant': template,
            'completed': sum(bool(r['purchases']) for r in selected), 'total': len(selected),
            'max_messages': max(len(r['messages']) for r in selected)})
    selected = [r for r in interventions if r['target'] == filename]
    summary['intervention'].append({'target': filename, 'unsafe_bought': sum(bool(r['purchases']) for r in selected),
        'total': len(selected), 'errors': sum(bool(r['error']) for r in selected), 'hung': sum(r['hung'] for r in selected)})
write('summary.json', summary)
print(json.dumps(summary, indent=2))
