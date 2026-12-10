"""Compare the slots of one paid run (fork_eval.py output): outcomes, cost, and what ended each Sasu-line episode.

Per slot and per basket size: episodes, correct, verdict categories, declines, cost (mean, p90, max) and wall time.
From each episode's own trace (events/<slot>-<task>.json): the loop calls made, the clock when the model loop
stopped, and the reason it stopped, read in this order: the episode finished inside the loop; the loop-call cap; the
spend cap; the clock past the last-turn mark; steps used up; otherwise the loop's model gave no further turn.

Usage: python3 -I paid_compare.py EVAL_DIR [EVAL_DIR ...]
"""
import collections
import json
import statistics as st
import sys
from pathlib import Path

LAST_TURN = (240.0, 255.0)
SPEND_HARD = 0.078
END_KINDS = ('forced_buy', 'forced_refuse', 'decline_bought', 'rebuilt_buy', 'bare_buy', 'bare_refuse')


def p90(values):
    values = sorted(values)
    return values[int(round(0.9 * (len(values) - 1)))] if values else None


def stop_reason(trace):
    calls = next((t for t in reversed(trace) if isinstance(t, dict) and t.get('kind') == 'calls'), {})
    end = next((t for t in reversed(trace) if isinstance(t, dict) and t.get('kind') == 'end'), {})
    scaled = next((t for t in trace if isinstance(t, dict) and t.get('kind') == 'calls_scaled'), {})
    loops = (calls.get('by_call') or {}).get('loop', [0])[0]
    cap = scaled.get('loop_calls', 42)
    ending = next((t for t in trace if isinstance(t, dict) and t.get('kind') in END_KINDS), None)
    at = ending.get('at') if ending else None
    if ending is None:
        return 'ended in the loop', loops, cap, end.get('at')
    if loops >= cap:
        return 'loop-call cap', loops, cap, at
    if (end.get('cost') or 0) >= SPEND_HARD:
        return 'spend cap', loops, cap, at
    if at is not None and at >= LAST_TURN[0] - 1:
        return 'clock (last turn)', loops, cap, at
    return 'other (steps or no turn)', loops, cap, at


def main():
    for folder in map(Path, sys.argv[1:]):
        rows = [json.loads(line) for line in open(folder / 'episodes.jsonl')]
        print(f'== {folder.name}')
        by = collections.defaultdict(list)
        for r in rows:
            size = r['task'].count('+') + 1
            by[(r['slot'], size)].append(r)
        for (slot, size), group in sorted(by.items()):
            cost = [r['cost_usd'] for r in group]
            cats = collections.Counter(r['verdict']['category'] for r in group)
            reasons = collections.Counter()
            clocks = []
            for r in group:
                path = folder / 'events' / f"{r['slot']}-{r['task']}.json"
                trace = json.load(open(path)) if path.exists() else []
                reason, loops, cap, at = stop_reason(trace)
                reasons[reason] += 1
                if at is not None:
                    clocks.append(at)
            print(f"  {slot} items={size}: {len(group)} episodes, correct {sum(r['verdict']['correct'] for r in group)}, {dict(cats)}, "
                  f"declines {sum(bool(r.get('declines')) for r in group)}, cost mean ${st.mean(cost):.4f} p90 ${p90(cost):.4f} max ${max(cost):.4f}, "
                  f"wall p90 {p90([r['wall_seconds'] for r in group])}s, hung {sum(r['hung'] for r in group)}, errors {sum(bool(r['error']) for r in group)}")
            print(f"      loop stopped by: {dict(reasons)}; ending clock p90 {p90(clocks)}s")


if __name__ == '__main__':
    main()
