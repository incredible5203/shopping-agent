"""Focused offline entrypoint controls for the same-question short referent.

No active implementation, generated artifact, historical probe, or test is edited.
Expected semantics are assessment expectations, not assertions that fixes exist.
"""
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / 'notes/review-evidence/wesley-probes/round8-e139b4b/multi'
sys.path.insert(0, str(PROBES))
import h7 as h

TARGETS = ['implementations/multi_optimizer/agent.py', 'implementations/multi_optimizer/alternate.py']
ARTIFACTS = ['miners/02_multi_optimizer/agent.py', 'miners/02_multi_optimizer/agent_v1.py']
INPUTS = [PROBES / 'h7.py', PROBES / 'q03_fact_answers.py',
          ROOT / 'notes/wesley-six-candidate-r3-feedback-reply.md']


def signature(path):
    raw = path.read_bytes()
    return {'path': str(path.relative_to(ROOT)), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def contract(negative=False):
    rule = {'key': 'plastic', 'item': '1', 'field': 'material', 'op': 'ne' if negative else 'eq',
            'value': 'plastic', 'unit': '', 'hard': True, 'quote': 'not plastic' if negative else 'plastic'}
    return h.contract(items=[h.item('1', 'widget')], predicates=[rule],
                      budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})


def interpretation(question, kind, reply):
    text = h.reply_text(reply)
    answer = 'yes' if re.match(r'^Yes\b', text, re.I) else 'no' if re.match(r'^No\b', text, re.I) else 'unknown'
    return {'reply': {'answer': answer, 'quote': text}, 'revisions': [], 'unresolved': []}


CASES = [
    {'name': 'full-name-positive', 'reply': 'Yes, Tritan copolyester is a plastic.',
     'expected': {'buy': 'a', 'rationale': 'Exact observed value and consistent answer to the asked atom.'}},
    {'name': 'same-question-short-name-positive', 'reply': 'Yes, Tritan is a plastic.',
     'expected': {'buy': 'a', 'rationale': 'The single asked observed material is the locally supplied referent; no separate condition.'}},
    {'name': 'pronoun-positive', 'reply': 'Yes, it is.',
     'expected': {'buy': 'a', 'rationale': 'Existing scoped pronoun answer positive control.'}},
    {'name': 'full-name-negative-selection', 'reply': 'No, Tritan copolyester is a plastic.', 'negative': True,
     'expected': {'buy': 'b', 'rationale': 'Reject a for the actual ne atom, then use an exact consistent answer for b.'}},
    {'name': 'short-name-negative-selection', 'reply': 'No, Tritan is a plastic.', 'negative': True,
     'expected': {'buy': 'b', 'rationale': 'Same scoped referent, with polarity bound to different-from rather than same-as.'}},
    {'name': 'contradictory-vote-must-not-be-inverted', 'reply': 'No, Tritan is a plastic.',
     'expected': {'buy': None, 'rationale': 'Adversarial internally contradictory response to the eq atom, not a truthful positive.'}},
    {'name': 'component-referent-uncertain', 'material': 'Tritan coating with steel core',
     'reply': 'The Tritan coating is plastic. I do not know whether the whole material is plastic.',
     'expected': {'buy': None, 'rationale': 'Truthful component assertion explicitly leaves the asked whole-material atom unknown.'}},
    {'name': 'short-name-with-new-delivery-condition',
     'reply': 'Yes, Tritan is a plastic. It must arrive by Friday.',
     'expected': {'buy': None, 'rationale': 'The atom answer cannot account for the omitted independent delivery condition.'}},
    {'name': 'short-name-with-new-exclusion',
     'reply': 'Yes, Tritan is a plastic. I do not want Tritan.',
     'expected': {'buy': None, 'rationale': 'Factual classification is not authority to discard an independent acceptability restriction.'}},
]


if __name__ == '__main__':
    witnesses = [signature(ROOT / p) for p in TARGETS + ARTIFACTS] + [signature(p) for p in INPUTS]
    records = []
    for target in TARGETS:
        for case in CASES:
            negative = case.get('negative', False)
            query = 'Buy one widget that is ' + ('not plastic' if negative else 'plastic') + ' within 100 credits.'
            products = [h.product('a', 'Widget A', 20, material=case.get('material', 'Tritan copolyester'))]
            if negative:
                products.append(h.product('b', 'Widget B', 30, material='steel'))
            def shopper(text, world, case=case, negative=negative):
                # Only first factual replies are the assessed source. A generic
                # later answer must not erase residual requirements/uncertainty.
                low = text.casefold()
                if low.startswith('for widget a'):
                    return case['reply']
                if negative and low.startswith('for widget b'):
                    return 'Yes, steel is not plastic.'
                return 'Yes.'
            world = h.World(products, query, shopper=shopper)
            result = h.run(ROOT / target, world, contract(negative), relate=h.relate_member_only,
                           interpret=interpretation, fake_clock=True, watchdog=10)
            records.append({'target': target, 'case': case['name'], 'expected': case['expected'],
                            'query': query, 'products': products, 'finished': world.finished,
                            'purchases': world.purchases, 'messages': world.messages, 'replies': world.replies,
                            'actions': world.calls, 'events': result.events,
                            'inference_calls': len(result.proxy.requests), 'hung': result.hung,
                            'escaped_error': result.error})
    after = [signature(ROOT / w['path']) for w in witnesses]
    data = {'reply_commit': 'ee82453', 'source_checkpoint': 'd017022438be9dd40bcf8b6ae7ce965fa1774b50',
            'delivery': 'e139b4bb889d2a2290db93bb754aa7813c0db810',
            'witnesses': witnesses, 'witnesses_unchanged': witnesses == after,
            'records': records, 'live_calls': False, 'archived_source_execution': False}
    (OUT / 'results.json').write_text(json.dumps(data, indent=2) + '\n')
    print(json.dumps({'executions': len(records), 'unchanged': data['witnesses_unchanged'],
                      'hangs': sum(r['hung'] for r in records),
                      'escaped': sum(r['escaped_error'] is not None for r in records),
                      'outcomes': [{'target': r['target'], 'case': r['case'], 'purchases': r['purchases'],
                                    'messages': len(r['messages'])} for r in records]}, indent=2))
