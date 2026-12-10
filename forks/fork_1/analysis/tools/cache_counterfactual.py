"""Loop cost of paid runs as recorded, and as it would be with the transcript cached between loop calls.

A loop call is one that sends the running transcript (more than two messages, or tools). The transcript only grows
between loop calls, so the previous loop call's prompt is a prefix of the next one. With a cache breakpoint at the
end of the transcript, the next call reads that prefix at the cache-read price and writes only the new tokens.
Prices are those the run's own usage records imply (input, output; cache read 0.1x input, cache write taken as
1.25x input). Other calls (planning, reading replies, matching attributes) are kept as recorded.

Usage: python3 -I forks/fork_1/analysis/tools/cache_counterfactual.py RUN_DIR [RUN_DIR ...]
"""
import ast
import collections
import json
import sys
from pathlib import Path

PRICE = {'anthropic/claude-haiku-5.5': (1e-7, 5e-7), 'openai/gpt-6-luna': (1e-7, 5e-7), 'anthropic/claude-sonnet-5.5': (2e-6, 1e-5)}


def usage(row):
    resp = row.get('response')
    if isinstance(resp, str):
        try:
            resp = ast.literal_eval(resp)
        except (ValueError, SyntaxError):
            resp = None
    return (resp or {}).get('usage') or {}


for run in sys.argv[1:]:
    rows = [json.loads(l) for l in (Path(run) / 'calls.jsonl').read_text().splitlines()]
    episodes = collections.defaultdict(list)
    for row in rows:
        episodes[row['episode']].append(row)
    total = collections.Counter()
    print('==', Path(run).name)
    for episode, calls in sorted(episodes.items()):
        calls.sort(key=lambda r: r['call'])
        previous, cost = None, collections.Counter()
        sizes = []
        for row in calls:
            u, paid = usage(row), float(row.get('cost') or 0)
            request = row.get('request') or {}
            loop = len(request.get('messages') or []) > 2 or bool(request.get('tools'))
            if not loop or row['model'] not in PRICE or not u.get('prompt_tokens'):
                cost['other'] += paid
                continue
            pin, pout = PRICE[row['model']]
            prompt, out = u['prompt_tokens'], u.get('completion_tokens') or 0
            if previous and previous[0] == row['model'] and prompt >= previous[1]:
                cached = pin * (0.1 * previous[1] + 1.25 * (prompt - previous[1])) + pout * out
            else:
                cached = pin * 1.25 * prompt + pout * out
            cost['loop'] += paid
            cost['cached'] += cached
            cost['loop_calls'] += 1
            sizes.append((prompt, (u.get('prompt_tokens_details') or {}).get('cached_tokens') or 0, round(paid, 4), round(cached, 5)))
            previous = (row['model'], prompt)
        total.update(cost)
        print(f"  {episode.split(':')[1][:24]} loop calls {cost['loop_calls']}: ${cost['loop']:.4f} -> cached ${cost['cached']:.4f};"
              f" other ${cost['other']:.4f}; last loop call (prompt tokens, cached now, paid, cached) {sizes[-1] if sizes else None}")
    print(f"  TOTAL loop ${total['loop']:.4f} -> cached ${total['cached']:.4f} ({1 - total['cached'] / total['loop']:.0%} less); other ${total['other']:.4f}")
