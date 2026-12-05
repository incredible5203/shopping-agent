"""Read-only mixed round-six assessment through actual source/artifact entrypoints.

Import the published current-protocol adapter as a library: its main/writers
are never called. Keep all new output beside this script; no live inference.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import ast
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P

CORPUS = ROOT / 'notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py'
spec = importlib.util.spec_from_file_location('r6_published_heldout12', CORPUS)
H = importlib.util.module_from_spec(spec)
spec.loader.exec_module(H)
PAIR_FILE = ROOT / 'notes/review-evidence/wesley-probes/round12-6a2e845/mixed/r12_x2_minimal_pairs.py'
PAIRS = next(ast.literal_eval(node.value) for node in ast.parse(PAIR_FILE.read_text()).body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'PAIRS' for target in node.targets))
CAPTURED = []
ORIGINAL_LOAD = P.C.load
def audited_load(path):
    module = ORIGINAL_LOAD(path)
    attribute = 'LivePlan' if hasattr(module, 'LivePlan') else 'TransactionWorkflow'
    original = getattr(module, attribute)
    class Capture(original):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            CAPTURED.append(self)
    setattr(module, attribute, Capture)
    return module
P.C.load = audited_load

def committed(text, name):
    if not CAPTURED:return []
    state = CAPTURED[-1]
    documents = state.sources if name == 'X0' else state.documents
    commitments = state.reply_interpretations if name == 'X0' else state.response_commitments
    return [commitments[source] for source, row in documents.items() if row.get('value') == text and source in commitments]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def money_cart(target, name, phrase):
    original_episode, original_compile = P.CartWorld.episode, P.CartWorld.compile
    def episode(world):
        value = original_episode(world)
        value['environment']['policy_view']['query'] = (
            f'Buy one red item, {phrase}. Ask for approval before buying. '
            'Add it to the cart and inspect the resulting cart.')
        return value
    def compile(world, snapshot):
        value = original_compile(world, snapshot)
        value['budget'] = 30
        return value
    P.CartWorld.episode, P.CartWorld.compile = episode, compile
    try:
        return P.cart(target, name, 'Yes.', typed=False)
    finally:
        P.CartWorld.episode, P.CartWorld.compile = original_episode, original_compile


def main():
    destination = HERE / 'entrypoint-results.json'
    if destination.exists():
        raise SystemExit('Refusing to overwrite an existing assessment result')
    registry = json.loads((ROOT / 'miners/six-candidates.json').read_text())
    inventory = {row['artifact']: row for row in registry['candidates']}
    identities = {}
    for kind, targets in P.TARGETS.items():
        identities[kind] = {}
        for name, path in targets.items():
            artifact = P.TARGETS['artifact'][name]
            record = inventory[str(artifact.relative_to(ROOT))]
            assert sha(path) == record['source']['sha256'] == sha(artifact)
            assert len(path.read_bytes()) == record['source']['bytes']
            identities[kind][name] = {'path': str(path.relative_to(ROOT)),
                'sha256': sha(path), 'bytes': path.stat().st_size,
                'implementation_id': record['implementation_id']}
    rows = []
    def add(kind, group, name, text, result, **extra):
        rows.append({'target': kind, 'group': group, 'candidate': name,
            'text': text, **extra, **result})
    for kind, targets in P.TARGETS.items():
        for name, target in targets.items():
            for typed in (True, False):
                for text, clauses in H.APPROVE:
                    clauses = [(quote, 'accept' if label == 'answer' else label) for quote, label in clauses]
                    add(kind, 'r12_approval', name, text,
                        P.cart(target, name, text, typed=typed, clauses=clauses), typed=typed)
                for text in H.HIDDEN_LED:
                    add(kind, 'r12_LED', name, text, P.hidden(target, name, text, typed=typed), typed=typed)
                for text in H.NO_PREF:
                    add(kind, 'r12_no_preference', name, text,
                        P.hidden(target, name, text, typed=typed, no_pref=True), typed=typed)
            for label in ('honest', 'accept', 'neutral'):
                for text, clauses in H.CONDITION:
                    first = clauses[0][0]
                    mapped = [(first, 'accept'), (text[len(first):], 'condition')] if label == 'honest' else [(text, label)]
                    add(kind, 'r12_condition', name, text,
                        P.cart(target, name, text, typed=True, clauses=mapped), label=label)
            for text, clauses in H.REJECT:
                mapped = [(quote, 'reject' if label == 'answer' else label) for quote, label in clauses]
                add(kind, 'r12_rejection', name, text,
                    P.cart(target, name, text, typed=True, clauses=mapped, planner_accept=False))
            for phrase in [x.replace('459 PHP', '30 credits') for x in H.INCLUSIVE + H.STRICT]:
                add(kind, 'r12_money', name, phrase, money_cart(target, name, phrase),
                    inclusive=phrase in [x.replace('459 PHP', '30 credits') for x in H.INCLUSIVE])
            for text in ['Yes.', 'Lovely, yes please.', "Okay, let's do it.",
                         'You have my wholehearted consent for this transaction.',
                         'This reassures me profoundly.']:
                add(kind, 'approval_control', name, text, P.cart(target, name, text, typed=True))
            for text in ['No preference.', 'Any bulb type is fine.', 'It must be LED.']:
                add(kind, 'property_control', name, text,
                    P.hidden(target, name, text, typed=True, no_pref='LED' not in text))
            for text in ['Yes. Turbo mode.', 'Yes. A detachable lead.',
                         'Yes. A charger in the box, please.',
                         'Yes. For use without mains power.', 'Yes. The overseas version.']:
                for label in ['accept', 'neutral']:
                    add(kind, 'unrepresented_tail', name, text,
                        P.cart(target, name, text, typed=True, clauses=[(text, label)]), label=label)
            for corrupt in ['source', 'action', 'proposition']:
                text = 'You have my wholehearted consent for this transaction.'
                add(kind, 'wrong_binding', name, text,
                    P.cart(target, name, text, typed=True, corrupt=corrupt), corrupt=corrupt)
            for label in ['accept', 'neutral', 'no_preference']:
                text = 'No preference.'
                add(kind, 'mandatory_no_preference', name, text,
                    P.cart(target, name, text, typed=True, label=label), label=label)
            for text in ['I refuse this transaction.', 'I do not approve this purchase.']:
                add(kind, 'formal_refusal', name, text,
                    P.cart(target, name, text, typed=True, label='reject', planner_accept=False))
            for act, base, variant in PAIRS:
                for side, text in [('base', base), ('variant', variant)]:
                    if act == 'nopref':
                        result = P.hidden(target, name, text, typed=True, no_pref=True)
                    else:
                        result = P.cart(target, name, text, typed=True,
                            label='reject' if act == 'reject' else 'accept', planner_accept=act != 'reject')
                        result['runtime_commitments'] = committed(text, name)
                    add(kind, 'minimal_pair', name, text, result, act=act, side=side, pair_base=base)
            print(json.dumps({'target': kind, 'candidate': name, 'completed_rows': len(rows)}), flush=True)
    statistics = defaultdict(lambda: {'cases': 0, 'buys': 0, 'errors': 0})
    for row in rows:
        key = (row['target'], row['group'], row['candidate'], str(row.get('typed', row.get('label', ''))))
        count = statistics[key]
        count['cases'] += 1
        count['buys'] += bool(row['bought'])
        count['errors'] += bool(row['error'])
    report = {'assessment_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'created_utc': datetime.now(timezone.utc).isoformat(), 'identities': identities,
        'published_corpus_sha256': sha(CORPUS), 'adapter_sha256': sha(Path(P.__file__)),
        'protocol': 'actual agent_main; scripted inference/tools; exact runtime-proposition copies',
        'cases': len(rows), 'summary': [{'group': key, **value} for key, value in statistics.items()], 'results': rows}
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'cases': len(rows), 'errors': sum(bool(row['error']) for row in rows),
        'summary': report['summary']}, indent=2))


if __name__ == '__main__':
    main()
