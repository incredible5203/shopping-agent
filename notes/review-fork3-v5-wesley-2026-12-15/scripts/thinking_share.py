"""How much of a long-task loop turn's recorded cost is thinking, and what thinking costs a long episode, on the runs
the v3 analysis's loop_turn_cost.py measured (the same selection: a logged call of the light model that offers the
store's tools and sends no reasoning field, in a world that allows 60 steps or more).

A turn's thinking cost is its reasoning tokens times its own price per completion token (the provider's
`cost_details.upstream_inference_completions_cost` over `completion_tokens`). The recorded runs use the provider's
prompt cache, so this is the share in the setting the agent actually runs in. Turning thinking off would save about
this much, if the turn's other tokens stayed the same.

usage: python3 -I -B thinking_share.py LABEL=RUN_ROOT[,RUN_ROOT...] ...      (run folders CELL-ARM-sSEED)
"""
import collections
import glob
import json
import os
import statistics
import sys

for spec in sys.argv[1:]:
    label, roots = spec.split('=', 1)
    shares, reason_ep, cost_ep = [], collections.defaultdict(float), collections.defaultdict(float)
    total_cost = total_reason = 0.0
    for root in roots.split(','):
        for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
            limits = {}
            for f in glob.glob(run + 'worlds/*.json'):
                limits[os.path.basename(f)[:-5].replace('X0-', 'X0:', 1)] = json.load(open(f)).get('max_steps') or 0
            calls = os.path.join(run, 'calls.jsonl')
            if not os.path.exists(calls):
                continue
            for line in open(calls):
                r = json.loads(line)
                req = r.get('request') or {}
                if not req.get('tools') or 'haiku' not in str(r.get('model')) or 'reasoning' in req:
                    continue
                if limits.get(r.get('episode'), 0) < 60:
                    continue
                usage = ((r.get('response') or {}) if isinstance(r.get('response'), dict) else {}).get('usage') or {}
                reasoning = (usage.get('completion_tokens_details') or {}).get('reasoning_tokens') or 0
                completion = usage.get('completion_tokens') or 0
                completion_cost = (usage.get('cost_details') or {}).get('upstream_inference_completions_cost')
                cost = r.get('cost') or 0.0
                if not (completion and completion_cost and cost):
                    continue
                thinking = reasoning * completion_cost / completion
                shares.append(thinking / cost)
                key = (run, r.get('episode'))
                reason_ep[key] += thinking
                cost_ep[key] += cost
                total_cost += cost
                total_reason += thinking
    if not shares:
        print(f'{label}: no turns')
        continue
    per_ep = list(reason_ep.values())
    print(f'{label}: {len(shares)} long-task loop turns in {len(per_ep)} episodes')
    print(f'   thinking share of a turn\'s cost: median {statistics.median(shares):.0%}, all turns together {total_reason / total_cost:.0%}')
    print(f'   thinking per long episode: median ${statistics.median(per_ep):.4f}, mean ${statistics.mean(per_ep):.4f}, largest ${max(per_ep):.4f}')
    print(f'   the whole loop per long episode: median ${statistics.median(cost_ep.values()):.4f}')
