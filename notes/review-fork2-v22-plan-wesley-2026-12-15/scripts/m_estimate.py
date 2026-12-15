"""What a per-kind rate "with its cached share included" (the v22 plan's change M) would have estimated for V1's call.

For the review of the v22 plan draft. V1 (my v20 review) is the loop call made right after a history cut in v20's
paid run KL6-v20-s0: its prompt was rewritten, so the provider's cache was void and the call cost more than F's
estimate. This reads that run's logged calls (calls.jsonl; read only), finds the episode with the cut and the call
after it, and prices that call the way M describes: the loop kind's own observed prompt rate (the highest prompt cost
per prompt token over the episode's earlier light loop calls, their cached share included), times the call's prompt
tokens, plus a completion allowance, times the 1.25 margin. The plan does not say which observed rate, so three are
shown (the kind's highest so far, its mean so far, the last call's), each with two allowances (the highest completion
cost of the earlier loop calls, and the call's own).

usage: python3 -I -B m_estimate.py RUN_DIR
"""
import collections
import json
import sys

sys.dont_write_bytecode = True
run = sys.argv[1]
LIGHT = 'anthropic/claude-haiku-5.5'
by_episode = collections.defaultdict(list)
for line in open(run + '/calls.jsonl'):
    r = json.loads(line)
    by_episode[r['episode']].append(r)
for episode, calls in by_episode.items():
    calls.sort(key=lambda r: int(r.get('call') or 0))
    loop = []
    for r in calls:
        req, resp = r.get('request') or {}, r.get('response')
        if r.get('status') != 200 or not isinstance(resp, dict) or req.get('model') != LIGHT or not req.get('tools'):
            continue
        u = resp.get('usage') or {}
        d = u.get('cost_details') or {}
        t = u.get('prompt_tokens_details') or {}
        loop.append(dict(prompt=u.get('prompt_tokens') or 0, cached=t.get('cached_tokens') or 0, written=t.get('cache_write_tokens') or 0,
                         out=u.get('completion_tokens') or 0, cost=float(u.get('cost') or 0), pcost=float(d.get('upstream_inference_prompt_cost') or 0),
                         ccost=float(d.get('upstream_inference_completions_cost') or 0)))
    cut = next((i for i, x in enumerate(loop) if i and x['written'] > 0.5 * x['prompt'] and loop[i - 1]['cached'] > 0.5 * loop[i - 1]['prompt']), None)
    if cut is None:
        continue
    x, earlier = loop[cut], loop[:cut]
    rate = max(e['pcost'] / e['prompt'] for e in earlier if e['prompt'])
    rates = {'the highest rate of the kind so far': rate,
             'the mean rate of the kind so far (prompt cost over prompt tokens)': sum(e['pcost'] for e in earlier) / max(1, sum(e['prompt'] for e in earlier)),
             'the last call\'s rate': earlier[-1]['pcost'] / max(1, earlier[-1]['prompt'])}
    out_max = max(e['ccost'] for e in earlier)
    print(f'{episode[:60]}: the call after the cut is loop call {cut + 1}: prompt {x["prompt"]} tokens, cached {x["cached"]}, '
          f'written {x["written"]}, completion {x["out"]}; billed ${x["cost"]:.5f} (prompt ${x["pcost"]:.5f}, completion ${x["ccost"]:.5f})')
    print(f'   earlier loop calls: {len(earlier)}; their cached share {sum(e["cached"] for e in earlier) / max(1, sum(e["prompt"] for e in earlier)):.0%}; '
          f'highest prompt rate ${rate * 1e6:.4f} a million tokens; highest completion ${out_max:.5f}')
    for label, r in rates.items():
        print(f'   rate: {label}, ${r * 1e6:.4f} a million tokens:')
        for name, allowance in (('the earlier calls\' highest completion', out_max), ('the call\'s own completion', x['ccost'])):
            est = 1.25 * (x['prompt'] * r + allowance)
            print(f'      with {name}: 1.25 x ({x["prompt"]} x rate + ${allowance:.5f}) = ${est:.5f}; bill / estimate {x["cost"] / est:.2f}')
