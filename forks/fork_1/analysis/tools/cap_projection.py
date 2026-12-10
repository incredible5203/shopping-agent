"""The pre-call spend check of v7 and of v7.1, replayed on a paid run's own calls and usage records.

For each episode the calls are walked in order. Before each call the projection is computed as each version computes
it, from the earlier calls' recorded cost and usage:
* v7: the model's paid cost per request character so far, times the request size, times 1.25.
* combined: the paid cost per uncached-equivalent character (a cached prompt token counted at 0.1), times the
  request size, times 1.25 for an Anthropic model's cache write, times 1.25.
* split (v7.1): the paid input cost per uncached-equivalent character times the request size times 1.25 for a cache
  write, plus the dearest output cost seen for the model, all times 1.25. Input and output costs come from the usage
  record's cost details; without them, the combined projection.

It reports, per version:
* calls whose recorded cost exceeded their projection;
* the episode's first call the version would have skipped (spend before it plus projection over the cap), with the
  spend at that point;
* the recorded episodes that passed the cap.

Usage: python3 -I forks/fork_1/analysis/tools/cap_projection.py RUN_DIR [RUN_DIR ...]
"""
import ast
import collections
import json
import sys
from pathlib import Path

CAP = min(0.8 * cap / tasks - 0.0067 for cap, tasks in ((2.0, 30), (5.0, 90)))
PRIOR = {'anthropic/claude-sonnet-5.5': 2.0e-06}
LIGHT = 3.0e-07


def usage(row):
    resp = row.get('response')
    if isinstance(resp, str):
        try:
            resp = ast.literal_eval(resp)
        except (ValueError, SyntaxError):
            resp = None
    return (resp or {}).get('usage') or {}


def plain(messages):
    out = []
    for m in messages:
        m = dict(m)
        if isinstance(m.get('content'), list) and all(isinstance(p, dict) and p.get('type') == 'text' for p in m['content']):
            m['content'] = ''.join(p.get('text', '') for p in m['content'])
        out.append(m)
    return out


def size_of(request):
    compact = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'), default=str)
    tools = request.get('tools')
    return len(compact(plain(request.get('messages') or []))) + (len(compact(tools)) if tools else 0)


for run in sys.argv[1:]:
    rows = [json.loads(l) for l in (Path(run) / 'calls.jsonl').read_text().splitlines()]
    episodes = collections.defaultdict(list)
    for row in rows:
        episodes[row['episode']].append(row)
    print('==', Path(run).name, f'cap ${CAP:.4f}')
    total = collections.Counter()
    for episode, calls in sorted(episodes.items()):
        calls.sort(key=lambda r: r['call'])
        state = {'v7': {}, 'combined': {}, 'v7.1': {}}
        spent, first_skip, under = 0.0, {}, collections.Counter()
        for row in calls:
            model, cost = row['model'], float(row.get('cost') or 0)
            u = usage(row)
            size = size_of(row.get('request') or {})
            prompt = u.get('prompt_tokens') or 0
            share = min(1.0, ((u.get('prompt_tokens_details') or {}).get('cached_tokens') or 0) / prompt) if prompt else 0.0
            details = u.get('cost_details') or {}
            out = details.get('upstream_inference_completions_cost')
            for version in ('v7', 'combined', 'v7.1'):
                seen = state[version].setdefault(model, {'cost': 0.0, 'chars': 0.0, 'input': 0.0, 'split': 0.0, 'output': 0.0})
                write = 1.25 if version != 'v7' and model.startswith('anthropic/') else 1.0
                if seen['cost'] <= 0 or seen['chars'] <= 0:
                    projection = PRIOR.get(model, LIGHT) * size * write * 1.25
                elif version == 'v7.1' and seen['split'] > 0 and seen['input'] > 0:
                    projection = (seen['input'] / seen['split'] * size * write + seen['output']) * 1.25
                else:
                    projection = seen['cost'] / seen['chars'] * size * write * 1.25
                if spent + projection > CAP and version not in first_skip:
                    first_skip[version] = (row['call'], round(spent, 4))
                if cost > projection:
                    under[version] += 1
                equivalent = size if version == 'v7' else size * (1 - share + 0.1 * share)
                seen['cost'] += cost
                seen['chars'] += equivalent
                if out is not None and 0 <= out <= cost:
                    seen['input'] += cost - out
                    seen['split'] += equivalent
                    seen['output'] = max(seen['output'], out)
            spent += cost
        over = spent > CAP + 1e-12
        total['episodes'] += 1
        total['over cap'] += over
        for version in ('v7', 'combined', 'v7.1'):
            total[f'{version} calls above projection'] += under[version]
            total[f'{version} would stop early'] += version in first_skip
        print(f"  {episode.split(':')[1][:24]} spend ${spent:.4f}{' OVER' if over else ''}; calls {len(calls)};"
              f" above projection v7 {under['v7']} / combined {under['combined']} / v7.1 {under['v7.1']};"
              f" first skipped call v7 {first_skip.get('v7')} / combined {first_skip.get('combined')} / v7.1 {first_skip.get('v7.1')}")
    print('  ', dict(total))
