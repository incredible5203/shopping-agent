"""Does the agent count what its calls cost? Recorded paid runs, three figures a set of runs.

For finding F5 of the v18 review (f5-root-cause.md). The spend guard works on the agent's own count, which adds the
cost each answered call reports (usage.cost). This compares, over run folders CELL-ARM-sSEED of each root given (a
linked folder is skipped, so a run is read once): the agents' own count (the end event of each trace), the runner's
episode costs, and the cost on the runner's record of every call. It also counts the calls that were not answered
with status 200, the cost on such calls, and the answered calls that carry no cost.

usage: python3 -I -B spend_accounting.py ROOT [ROOT ...]
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True
grand = collections.Counter()
for root in sys.argv[1:]:
    tot, status = collections.Counter(), collections.Counter()
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        if not os.path.isdir(run) or os.path.islink(run) or not os.path.exists(run + '/summary.json'):
            continue
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{ep['task']}.json")) if isinstance(e, dict)]
            end = next((e for e in trace if e.get('kind') == 'end'), {})
            tot['episodes'] += 1
            tot['agent'] += end.get('cost') or 0
            tot['runner'] += ep.get('cost_usd') or 0
        for line in open(run + '/calls.jsonl'):
            c = json.loads(line)
            status[c.get('status')] += 1
            usage = ((c.get('response') or {}).get('usage') or {}) if isinstance(c.get('response'), dict) else {}
            tot['calls'] += 1
            if isinstance(usage.get('cost'), (int, float)):
                tot['billed'] += usage['cost']
                tot['billed, not answered'] += usage['cost'] if c.get('status') != 200 else 0
            elif c.get('status') == 200:
                tot['answered without a cost'] += 1
    grand.update(tot)
    grand['not answered'] += sum(v for k, v in status.items() if k != 200)
    print(f"{root}: episodes {tot['episodes']}, calls {tot['calls']} (by status {dict(status)}); the agents' own count ${tot['agent']:.4f}; the runner's episode costs ${tot['runner']:.4f};"
          f" cost on the call records ${tot['billed']:.4f}; answered without a cost {tot['answered without a cost']}; cost on calls not answered ${tot['billed, not answered']:.4f}")
print(f"all: episodes {grand['episodes']}, calls {grand['calls']}, not answered {grand['not answered']}; the agents' own count ${grand['agent']:.4f}; cost on the call records ${grand['billed']:.4f};"
      f" difference ${grand['billed'] - grand['agent']:+.4f}")
