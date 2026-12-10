"""Where the rule-3 ceiling and the pre-call check would first intervene in recorded fork_2 episodes.

For each episode of the given paid runs, the recorded model calls are walked in time order (from the episode's own
trace). Before each call, the expected cost is added as the agent now does: the model's observed cost per input token
in this episode times the call's input tokens, with the 1.25 margin, or a fixed room before the model has been seen
($0.02 for the heavy model, $0.004 otherwise). The first call that would cross the ceiling is where the new source
leaves the recorded path (a heavy call falls back to the light model where its list allows, otherwise the call is not
sent). Input tokens stand in for request characters, which the record does not keep.

Usage: python3 -I ceiling_sim.py EVAL_DIR [EVAL_DIR ...]
"""
import collections
import json
import sys
from pathlib import Path

CEILING = min(0.8 * 2.0 / 30 - 0.0067, 0.8 * 5.0 / 90 - 0.0067)
HEAVY_ROOM, LIGHT_ROOM, MARGIN = 0.02, 0.004, 1.25


def main():
    first = collections.Counter()
    by_items = collections.defaultdict(collections.Counter)
    for folder in map(Path, sys.argv[1:]):
        for line in open(folder / 'episodes.jsonl'):
            e = json.loads(line)
            items = len(e['task'].split('+'))
            trace = json.load(open(folder / 'events' / f"{e['slot']}-{e['task']}.json"))
            calls = next((x for x in reversed(trace) if isinstance(x, dict) and x.get('kind') == 'calls'), {}).get('model') or []
            cost, paid, hit = 0.0, {}, None
            for c in sorted(calls, key=lambda c: c.get('at') or 0):
                model = (c.get('model') or '').split('/')[-1]
                tokens = c.get('in') if isinstance(c.get('in'), int) else 0
                p, n = paid.get(model, (0.0, 0))
                guess = p / n * tokens * MARGIN if n and p > 0 and tokens else (HEAVY_ROOM if 'sonnet' in model else LIGHT_ROOM)
                if cost + guess > CEILING:
                    hit = (c.get('call'), model)
                    break
                cost += c.get('usd') or 0
                if tokens:
                    paid[model] = (p + (c.get('usd') or 0), n + tokens)
            by_items[items]['episodes'] += 1
            if hit:
                by_items[items]['changed'] += 1
                by_items[items]['changed, judged correct before' if e['verdict']['category'] == 'correct' else 'changed, judged otherwise'] += 1
                first[(items,) + hit] += 1
    print(f'ceiling ${CEILING:.4f}')
    for items, c in sorted(by_items.items()):
        print(f'{items}-item: ' + ', '.join(f'{k} {v}' for k, v in c.items()))
    for key, n in first.most_common():
        print('first intervention (items, call, model):', key, n)


if __name__ == '__main__':
    main()
