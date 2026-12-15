"""What a loop turn of the light model costs on short and on long tasks, by the reasoning setting the agent sent.

A loop turn is a logged call that offers the store's tools. A task is long when its world allows 60 steps or more
(the source's own line, V14_FAST_STEPS). Per class: turns, thinking tokens (median, 90th percentile, largest),
cost and seconds (median, 90th percentile), turns cut at the token limit; and per long basket the loop's spend.

usage: python3 -I -B loop_turn_cost.py RUN_ROOT[,RUN_ROOT...] [LABEL] ...      (run folders CELL-ARM-sSEED)
"""
import collections
import glob
import json
import os
import statistics
import sys

q = lambda v, p: sorted(v)[min(len(v) - 1, int(p * len(v)))] if v else 0
args = sys.argv[1:]
for spec in args:
    roots, label = (spec.split('=', 1) + [None])[:2] if '=' in spec else (spec, None)
    by = collections.defaultdict(list)
    loop_spend = collections.defaultdict(float)
    for root in roots.split(','):
        for run in glob.glob(os.path.join(root, '*-s[0-9]*/')):
            limits = {}
            for f in glob.glob(run + 'worlds/*.json'):
                w = json.load(open(f))
                limits[os.path.basename(f)[:-5].replace('X0-', 'X0:', 1)] = w.get('max_steps') or 0
            for line in open(run + 'calls.jsonl'):
                r = json.loads(line)
                req = r.get('request') or {}
                if not req.get('tools') or 'haiku' not in str(r.get('model')):
                    continue
                resp = r.get('response') if isinstance(r.get('response'), dict) else {}
                usage = resp.get('usage') or {}
                long = limits.get(r['episode'], 0) >= 60
                setting = 'no reasoning field sent' if 'reasoning' not in req else f"effort {req['reasoning'].get('effort')}"
                by[('long' if long else 'short', setting)].append((((usage.get('completion_tokens_details') or {}).get('reasoning_tokens') or 0),
                                                                  r.get('cost') or 0.0, r.get('elapsed') or 0.0,
                                                                  ((resp.get('choices') or [{}])[0] or {}).get('finish_reason')))
                if long:
                    loop_spend[r['episode']] += r.get('cost') or 0.0
    print(f'== {label or roots}')
    for (kind, setting), v in sorted(by.items()):
        th, c, s = [x[0] for x in v], [x[1] for x in v], [x[2] for x in v]
        print(f"   {kind:5s} tasks, {setting:24s}: turns {len(v):4d}; thinking tokens median {statistics.median(th):6.0f}, 90th {q(th, .9):6.0f}, largest {max(th):5d}; "
              f"cost median ${statistics.median(c):.4f}, 90th ${q(c, .9):.4f}; seconds median {statistics.median(s):5.1f}, 90th {q(s, .9):5.1f}; cut at the limit {sum(x[3] == 'length' for x in v)}")
    if loop_spend:
        v = list(loop_spend.values())
        print(f'   the loop of a long task, per episode: {len(v)} episodes, spend median ${statistics.median(v):.4f}, 90th ${q(v, .9):.4f}, largest ${max(v):.4f}')
