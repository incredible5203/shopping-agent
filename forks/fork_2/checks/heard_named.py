"""Offline check for package H: a heard need whose property the reply does not name is dropped (agent_v3 plan).

**Root cause.** The reply reader invented requirements from replies that name no property. "I'm happy with whichever
you land on, just as long as it's quick." gave "speed: quick", and an item name gave "season: fall/winter". HEAR's own
rule is that a need is named by the property the answer names.

**What this replays.** The readings recorded by the paid probes, through the agent's `named_needs`:
- `analysis/race_hear_probe.out` (probe05): 78 firm race replies;
- `analysis/race_hear_plain_probe.out` (probe09): 38 readings of frequent replies that name no asked property;
- `analysis/hear_case_replay_quick.out` (probe08): 12 readings of the "quick" reply.

**The bar.** Every true need is kept. Every need whose property the reply does not name is dropped.
- **The true needs.** Each firm reply's property is named in its own words, as every reveal is in the races and in
  the practice world.
- **The invented ones.** They are known from the records: "speed" and "latency" from the "quick" reply, and "season"
  from the closure reply.

Usage: python3 -I checks/heard_named.py AGENT_PATH
"""
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
QUICK = "I'm happy with whichever you land on, just as long as it's quick."
INVENTED = {('speed: quick', QUICK), ('latency: quick', QUICK)}


def readings():
    for name in ('race_hear_probe.out', 'race_hear_plain_probe.out'):
        for line in open(HERE.parent / 'analysis' / name):
            if line.startswith('{'):
                row = json.loads(line)
                yield row['answer'], [str(n) for n in row.get('needs') or []]
    for line in open(HERE.parent / 'analysis' / 'hear_case_replay_quick.out'):
        if line.startswith('{'):
            row = json.loads(line)
            yield QUICK, [str(n['need']) for n in row.get('needs') or []]


def main():
    m, _client = LIB['load'](sys.argv[1])
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': [], 'max_steps': 38}, 'binding': {}}})
    if not hasattr(ep, 'named_needs'):
        print('this agent has no named_needs (package H not built)')
        return
    kept_true = dropped_true = kept_invented = dropped_invented = 0
    for answer, needs in readings():
        got = ep.named_needs([(1, 'q', answer)], {'needs': [{'item': 1, 'need': n} for n in needs]})
        kept = {e['need'] for e in got.get('needs') or []}
        for need in needs:
            invented = (need, answer) in INVENTED or need.startswith('season:')
            if invented:
                kept_invented += need in kept
                dropped_invented += need not in kept
            else:
                kept_true += need in kept
                dropped_true += need not in kept
                if need not in kept:
                    print('BAD true need dropped:', need, '|', answer[:120])
    print(f'true needs kept {kept_true}, dropped {dropped_true}; invented needs dropped {dropped_invented}, kept {kept_invented}')
    print('passed' if dropped_true == 0 and kept_invented == 0 and dropped_invented > 0 else 'FAILED')


if __name__ == '__main__':
    main()
