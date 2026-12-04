"""Localize the held-out fact episode failures without treating helpers as runs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROBES = ROOT / 'notes/review-evidence/wesley-probes/round10-06c1461'
sys.path[:0] = [str(PROBES / 'multi'), str(PROBES)]
import h7 as h
import heldout10 as corpus

rows = []
for shape, engine, path in [
    ('source', 'M0', ROOT / 'implementations/multi_optimizer/agent.py'),
    ('source', 'M1', ROOT / 'implementations/multi_optimizer/alternate.py'),
    ('artifact', 'M0', ROOT / 'miners/02_multi_optimizer/agent.py'),
    ('artifact', 'M1', ROOT / 'miners/02_multi_optimizer/agent_v1.py'),
]:
    module = h.load(path)
    helper = module.fact_span if engine == 'M0' else module.explanation_fragment
    for (listing, comparison), replies in corpus.FACT.items():
        actual = 'Tritan copolyester' if listing == 'a' else 'steel'
        operator = 'eq' if comparison == 'same' else 'ne'
        answer = (listing == 'a') == (comparison == 'same')
        question = f'Is the material value {actual} ' + ('the same as ' if operator == 'eq' else 'different from ') + 'plastic?'
        for reply in replies:
            rows.append({'shape': shape, 'engine': engine, 'actual': actual, 'op': operator,
                'answer': answer, 'text': reply, 'span': helper({'reply': reply}, answer, actual, 'plastic', operator, reply, question)})

(Path(__file__).resolve().parent / 'fact-helper-controls.json').write_text(json.dumps(rows, indent=2) + '\n')
print(json.dumps({'checks': len(rows), 'accepted': sum(row['span'] is not None for row in rows)}))
