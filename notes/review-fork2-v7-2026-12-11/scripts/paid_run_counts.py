"""Counts over fork_2's recorded paid runs (forks/fork_2/eval/*), for the two v7 changes.

1. The approval gate: order-stage `gate` events, those with a hold or a told need, and `code_gate`, `refusal_stands`,
   `late_unproven`, `review_unproven` events.
2. The audit model's replies (the AUDIT prompt, "A shopping agent wants to end without buying"): how the `fits` keys
   are written, and how many replies key several items as "item N" (the form v7's `fit_proven` cannot read).

Usage: python3 -I paid_run_counts.py REPO_ROOT
"""
import glob
import gzip
import json
import os
import re
import sys
from collections import Counter

root = sys.argv[1]
runs = sorted(glob.glob(os.path.join(root, 'forks/fork_2/eval/*')))
gate = Counter()
for run in runs:
    for path in glob.glob(run + '/events/*.json'):
        try:
            events = json.load(open(path))
        except Exception:
            continue
        gate['episodes'] += 1
        for e in events if isinstance(events, list) else []:
            if not isinstance(e, dict):
                continue
            if e.get('kind') == 'gate':
                gate['gate ' + str(e.get('stage'))] += 1
                if e.get('stage') == 'order' and (e.get('hold') or e.get('told')):
                    gate['order gate with a hold or told need'] += 1
            elif e.get('kind') in ('code_gate', 'refusal_stands', 'late_unproven', 'review_unproven'):
                gate[e['kind']] += 1
print('1. approval gate over', len(runs), 'run folders:', dict(gate))

keys, replies, several = Counter(), Counter(), []
for run in runs:
    for path in glob.glob(run + '/calls.jsonl*'):
        opener = gzip.open if path.endswith('.gz') else open
        for line in opener(path, 'rt'):
            try:
                row = json.loads(line)
                text = row['request']['messages'][-1]['content']
                text = text if isinstance(text, str) else json.dumps(text)
                if not text.startswith('A shopping agent wants to end without buying'):
                    continue
                out = row['response']['choices'][0]['message']['content']
                got = json.loads(out[out.index('{'):out.rindex('}') + 1])
            except Exception:
                continue
            fits = got.get('fits')
            if not isinstance(fits, dict) or not any(fits.values()):
                continue
            replies['with fits'] += 1
            named = [str(k) for k, v in fits.items() if v]
            for k in named:
                keys['"N"' if re.fullmatch(r'\s*\d+\s*', k) else '"item N"' if re.fullmatch(r'\s*item\s*#?\s*\d+\s*', k, re.I) else 'other text'] += 1
            item_n = [k for k in named if re.fullmatch(r'\s*item\s*#?\s*\d+\s*', k, re.I)]
            if item_n:
                replies['keyed "item N"'] += 1
                if len(named) > 1 or any(re.search(r'[2-9]', k) for k in item_n):
                    replies['keyed "item N", several items'] += 1
                    several.append((os.path.basename(run), row.get('episode'), named))
print('2. audit replies:', dict(replies), '| keys:', dict(keys))
for s in several:
    print('   ', s)
