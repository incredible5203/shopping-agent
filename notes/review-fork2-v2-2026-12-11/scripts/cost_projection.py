"""fork_2's pre-call spend check (call_guess, as in agent_v2.py), replayed on every call of fork_2's paid runs.

For each episode the calls are walked in order. Before each call the check's projection is computed from the earlier
calls' recorded cost, exactly as `call_guess` computes it (paid cost per content character for the model, times the
call's content characters, times GUESS_MARGIN; the first call of the heavy model at HEAVY_CHAR). It reports how many
calls cost more than their projection, the largest misses, and the calls where spend before the call plus the
projection was within the ceiling while spend plus the actual cost was above it.

Usage: python3 -I notes/review-fork2-v2-2026-12-11/scripts/cost_projection.py forks/fork_2/agent_v2.py forks/fork_2/eval/run*
"""
import ast
import collections
import gzip
import json
import os
import sys

sys.path.insert(0, 'forks/fork_1/checks')
from _load import load  # noqa: E402

a = load(sys.argv[1])
CAP = a.SPEND_CEILING


def plain(messages):
    out = []
    for m in messages:
        m = dict(m)
        c = m.get('content')
        if isinstance(c, list) and all(isinstance(p, dict) and p.get('type') == 'text' for p in c):
            m['content'] = ''.join(p['text'] for p in c)
        out.append(m)
    return out


def usage(row):
    resp = row.get('response')
    if isinstance(resp, str):
        try:
            resp = ast.literal_eval(resp)
        except (ValueError, SyntaxError):
            resp = {}
    return (resp or {}).get('usage') or {}


total, misses, over = collections.Counter(), [], []
for run in sys.argv[2:]:
    path = os.path.join(run, 'calls.jsonl.gz')
    if not os.path.exists(path):
        continue
    episodes = collections.defaultdict(list)
    for line in gzip.open(path, 'rt'):
        row = json.loads(line)
        episodes[row['episode']].append(row)
    for episode, calls in episodes.items():
        calls.sort(key=lambda r: r['call'])
        paid, spent = {}, 0.0
        for row in calls:
            chars = a._chars(plain((row.get('request') or {}).get('messages') or []))
            model, cost = row['model'], float(row.get('cost') or 0)
            p, c = paid.get(model, (0.0, 0))
            guess = p / c * chars * a.GUESS_MARGIN if c and p > 0 else (chars * a.HEAVY_CHAR * a.GUESS_MARGIN if model == a.HEAVY else 0.004)
            total['calls'] += 1
            total['cost above projection'] += cost > guess
            u = usage(row)
            if cost > guess:
                misses.append((round(cost / guess, 2) if guess else None, os.path.basename(run), episode.split(':', 1)[1][:24], row['call'], model.split('/')[-1],
                               round(guess, 4), round(cost, 4), u.get('prompt_tokens'), u.get('completion_tokens')))
            if spent + guess <= CAP < spent + cost:
                over.append((os.path.basename(run), episode.split(':', 1)[1][:24], row['call'], model.split('/')[-1], round(spent, 4), round(guess, 4), round(cost, 4)))
            spent += cost
            paid[model] = (p + cost, c + chars)
print(json.dumps({'ceiling': round(CAP, 4), **total}))
print('calls that passed the check and took the episode over the ceiling (run, episode, call, model, spent before, projection, actual):')
for o in over:
    print('  ', o)
print('largest misses over $0.003 (actual/projection, run, episode, call, model, projection, actual, prompt tokens, output tokens):')
for m in sorted([m for m in misses if m[6] > 0.003], key=lambda m: -(m[0] or 0))[:15]:
    print('  ', m)
