"""Real cost of each kind of model call in the recorded runs, against the spend guard's guess for it.

For every call recorded in an episode trace (the 'calls' entry: kind, model, input and output tokens, cost) of the
runs under the roots given, and the same call's prompt size from calls.jsonl where it can be matched by order. The
guard's guess is (prompt chars * input rate + output cost) * 1.25, with the priors it uses before it has seen a
call of that model: input 1e-06 a char and output $0.012 for the heavy model, 6e-08 and $0.0025 for the light one.

Printed per kind and model: calls, input chars and tokens, output tokens, real cost (mean, 95th percentile, max),
the guess at the priors, and the ratio of guess to real cost.

usage: python3 -I -B call_costs.py ROOT [ROOT ...]
"""
import collections
import glob
import json
import os
import statistics
import sys

PRIOR = {'sonnet': (1e-06, 0.012), 'haiku': (6e-08, 0.0025)}
rows = collections.defaultdict(list)
for root in sys.argv[1:]:
    for run in sorted(glob.glob(root.rstrip('/') + '/*')):
        if not os.path.isdir(run) or not os.path.exists(run + '/calls.jsonl'):
            continue
        chars = collections.defaultdict(list)
        for line in open(run + '/calls.jsonl'):
            try:
                d = json.loads(line)
            except Exception:
                continue
            msgs = (d.get('request') or {}).get('messages') or []
            n = sum(len(m.get('content')) if isinstance(m.get('content'), str) else len(json.dumps(m.get('content'))) for m in msgs)
            chars[d.get('episode')].append((d.get('model'), n, d.get('cost') or d.get('cost_reported') or 0))
        for f in glob.glob(run + '/events/*.json'):
            name = os.path.basename(f)[:-5]
            slot, _, task = name.partition('-')
            trace = [e for e in json.load(open(f)) if isinstance(e, dict)]
            calls = (next((e for e in trace if e.get('kind') == 'calls'), {}) or {}).get('model') or []
            logged = chars.get(f'{slot}:{task}') or []
            for i, c in enumerate(calls):
                model = 'sonnet' if 'sonnet' in (c.get('model') or '') else 'haiku'
                n = logged[i][1] if i < len(logged) and len(logged) == len(calls) else None
                rows[(c.get('call'), model)].append((n, c.get('in') or 0, c.get('out') or 0, c.get('usd') or 0.0, '+' in task))
pct = lambda xs, q: sorted(xs)[min(len(xs) - 1, int(q * len(xs)))] if xs else float('nan')
mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')
print('kind            model    calls   chars mean   in tok   out tok mean (p95, max)    real cost mean   p95      max      guess at priors (mean)   guess / real (median)')
for (kind, model), rs in sorted(rows.items(), key=lambda kv: -sum(r[3] for r in kv[1])):
    if len(rs) < 3:
        continue
    cs = [r[0] for r in rs if r[0]]
    rate, out = PRIOR[model]
    guesses = [(r[0] * rate + out) * 1.25 for r in rs if r[0]]
    ratio = [((r[0] * rate + out) * 1.25) / r[3] for r in rs if r[0] and r[3] > 0]
    print(f"{kind:15s} {model:7s} {len(rs):5d}   {mean(cs):9.0f}   {mean([r[1] for r in rs]):6.0f}   {mean([r[2] for r in rs]):6.0f} ({pct([r[2] for r in rs], 0.95):5.0f}, {max(r[2] for r in rs):5d})     {mean([r[3] for r in rs]):.4f}        {pct([r[3] for r in rs], 0.95):.4f}   {max(r[3] for r in rs):.4f}        {mean(guesses):.4f}                {statistics.median(ratio) if ratio else float('nan'):5.1f}")
