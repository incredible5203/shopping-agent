"""Replay P2 first on the frozen v20, then on v19 until a request changes.

From private/oro run with the trusted local P2 parent as argument. No new answers.
"""
from collections import Counter
import copy
import importlib.util
import json
import os
from pathlib import Path
import sys

base = Path(sys.argv[1])
fork = Path('forks/fork_2').resolve()
spec = importlib.util.spec_from_file_location('strict', fork / 'analysis/v20-build/cross_replay_v20.py')
strict = importlib.util.module_from_spec(spec)
sys.argv = [str(spec.origin), str(fork / 'agent_v20.py')]
spec.loader.exec_module(strict)
basket = strict.br.ReplicaBasket
variants = {
    'K6': 'race48_contract,subject_shopper',
    'KL6': 'race48_contract,subject_shopper,no_pacing,not_followed,tied_budgets,ask_rule',
    'KP6': 'race48_contract,subject_shopper,list_names,pacing_half,not_followed,tied_budgets,ask_rule',
    'smoke': 'subject_shopper',
}
folders = sorted((base / 'p2').glob('*-v20-s?')) + sorted((fork / 'eval').glob('run8[23]-f2v20-*'))
assert len(folders) == 14
summary = Counter()
load_agent = strict.module_for
prior_guess = load_agent(19).Runtime.call_guess


def full_price(version):
    module = load_agent(version)
    module.Runtime.call_guess = prior_guess
    return module


def recorded_clock(folder, expected, rows):
    """Anchor a failed native replay to the logged completion times before crossing."""
    path = folder / 'events' / (expected['episode'].replace(':', '-', 1) + '.json')
    events = json.loads(path.read_text())
    paid = next(e['model'] for e in reversed(events) if e['kind'] == 'calls')
    prior = 0.0
    anchored = copy.deepcopy(rows)
    for row in anchored:
        usage = row['response']['usage']
        i = next(i for i, p in enumerate(paid) if p['model'] == row['model'] and p['usd'] == row['cost']
                 and p['in'] == usage['prompt_tokens'] and p['out'] == usage['completion_tokens'])
        p = paid.pop(i)
        end = max(prior, p['at'] + p['seconds'])
        row['elapsed'] = end - prior
        prior = end
    assert not paid
    # The replay harness rescales these intervals to wall_seconds. Keep the anchors.
    return anchored, dict(expected, wall_seconds=prior)


for folder in folders:
    cell = folder.name.split('-')[0] if folder.name.startswith('K') else 'smoke'
    os.environ['REPLICA_SHOPPER_SEED'] = folder.name[-1] if cell != 'smoke' else '0'
    strict.br.ReplicaBasket = lambda tasks, **kwargs: basket(tasks, variants=tuple(variants[cell].split(',')))
    rows = strict.br.replay.load_calls(folder / 'calls.jsonl')
    for line in (folder / 'episodes.jsonl').read_text().splitlines():
        expected = json.loads(line)
        key = expected['task']
        label = f"{folder.name} {key.split('+')[0]}"
        recording = rows[key]
        summary['total'] += 1
        own, calls = strict.run(20, copy.deepcopy(recording), expected)
        if not own.get('same'):
            print(label, 'scaled clock mismatch at', own.get('first_change'), 'retry using recorded clock')
            summary['retried with recorded clock'] += 1
            recording, expected = recorded_clock(folder, expected, recording)
            own, calls = strict.run(20, copy.deepcopy(recording), expected)
        if not own.get('same'):
            print(label, 'native mismatch at', own.get('first_change'), own.get('at_change'))
            summary['native mismatch'] += 1
            continue
        summary['native matched'] += 1
        old, old_calls = strict.run(19, copy.deepcopy(recording), expected)
        if old.get('same') and old_calls == calls:
            summary['identical'] += 1
            continue
        first = strict.first_trace_difference(own['trace'], old['trace'])
        info = next((e.get('kind') for e in [first[2]] if e), 'end') if first else 'no trace difference'
        summary['first v19 event ' + info] += 1
        # Isolate F on the episodes where the two frozen builds parted.
        strict.module_for = full_price
        try:
            control, control_calls = strict.run(20, copy.deepcopy(recording), expected)
        finally:
            strict.module_for = load_agent
        matches = (control_calls == old_calls and 'verdict' in control and
                   control['verdict'] == old.get('verdict') and
                   control['matched_calls'] == old['matched_calls'])
        summary['full price v20 matches v19'] += int(matches)
        print(label, 'v19 matched calls', old['matched_calls'], 'of', len(recording),
              'v20/v19 first event', first, 'v19 changed request', old.get('first_change'),
              'v20/v19/full price v20 goals', own['verdict'].count('correct'),
              old['verdict'].count('correct') if 'verdict' in old else 'unknown',
              control['verdict'].count('correct') if 'verdict' in control else 'unknown',
              'full price matches v19', matches)
print(dict(summary))
