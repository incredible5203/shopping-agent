"""What a run did after a cart review named the task's accepted listing as the better one, by arm.

For the two cheapest-rule tasks of the replica on which a second judgment decides (the accepted listing of each is
the cheaper one that the store files under the requested kind's aisle). Reads run folders CELL-ARM-sSEED under the
roots given; an arm is named ROOT:ARM. For every episode with a review that said the cart was not right and named
the accepted listing: which model gave the review, what the loop did in its next turn, and whether the episode
passed.

usage: python3 -I -B review_follow.py ROOT:ARM [ROOT:ARM ...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
ACCEPTED = {'t-b47de9595e': 'p-10dea96f8a77', 't-32cbbe307e': 'p-f1dd99609db5'}
print('arm                   episodes   passed   reviews that named the accepted listing: by the heavy model (then: took it / sent the rejected cart again / other; passed)   by the light model (passed)   episodes with no such review (passed)')
for spec in sys.argv[1:]:
    root, arm = spec.rsplit(':', 1)
    c = collections.Counter()
    for run in sorted(glob.glob(f'{root.rstrip("/")}/*-{arm}-s[0-9]')):
        if not os.path.isdir(run) or not os.path.exists(run + '/episodes.jsonl'):
            continue
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            task = ep['task']
            if task not in ACCEPTED or not (ep.get('cost_usd') or 0):
                continue
            acc = ACCEPTED[task]
            trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
            calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
            models = ['heavy' if 'sonnet' in str(x.get('model')) else 'light' for x in calls if str(x.get('call')).startswith('check')]
            checks = [i for i, e in enumerate(trace) if e.get('kind') == 'check']
            passed = bool(ep['verdict'].get('correct'))
            c['episodes'] += 1
            c['passed'] += passed
            hit = None
            for n, i in enumerate(checks):
                got = trace[i].get('got') or {}
                if got.get('ok') is False and acc in [str(b) for b in (got.get('better') or [])]:
                    hit = (models[n] if n < len(models) else 'light', i)
                    break
            if hit is None:
                c['none'] += 1
                c['none passed'] += passed
                continue
            model, i = hit
            c[model] += 1
            c[model + ' passed'] += passed
            nxt = next((e for e in trace[i + 1:] if e.get('kind') == 'turn'), None)
            if model == 'heavy':
                text = json.dumps((nxt or {}).get('calls') or [])
                names = ' '.join(str(x.get('name')) for x in (nxt or {}).get('calls') or []).lower()
                if acc in text:
                    c['took'] += 1
                elif any(w in names for w in ('purchase', 'checkout', 'buy', 'order', 'conclude', 'finish', 'submit')):
                    c['again'] += 1
                else:
                    c['other'] += 1
    print(f"{spec.split('/')[-1]:20s} {c['episodes']:6d}   {c['passed']:5d}     heavy {c['heavy']:3d} (took it {c['took']:3d} / again {c['again']:3d} / other {c['other']:3d}; passed {c['heavy passed']:3d})"
          f"      light {c['light']:3d} (passed {c['light passed']:3d})      none {c['none']:3d} (passed {c['none passed']:3d})")
