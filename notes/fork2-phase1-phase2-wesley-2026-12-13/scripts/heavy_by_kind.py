"""Cart judgments on the heavy model, by kind of task, and what the episode had spent before the judgment.

Written for one question: the arms with the planner rule run fewer cart judgments on the heavy model than the
control (79 to 93 episodes of 480 against 111). Is that the dearer plan reply (words before the JSON)?
Reads run folders CELL-ARM-sSEED (cells A to D) under the root given. Per arm, split into tasks with a held-back
need and tasks without one: episodes with a cart judgment on the heavy model; episodes in which the guard refused
a heavy call; the mean spend of the episode when its first cart judgment was asked for; the cost of its plan
calls; episodes passed.

usage: python3 -I -B heavy_by_kind.py RUN_ROOT ARM [ARM ...]
"""
import collections
import glob
import json
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

root, arms = sys.argv[1].rstrip('/'), sys.argv[2:]
STORE = RW.Store.get()
mean = lambda xs: sum(xs) / max(len(xs), 1)
print('arm      kind of task          episodes   heavy cart judgment   a heavy call refused   spend before the first cart judgment   plan calls   passed')
for arm in arms:
    c, before, plan = collections.Counter(), collections.defaultdict(list), collections.defaultdict(list)
    for run in sorted(glob.glob(f'{root}/[A-D]-{arm}-s[0-9]')):
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            kind = 'with a held-back need' if STORE.tasks[ep['task']].get('hidden_needs') else 'without one'
            trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{ep['task']}.json")) if isinstance(e, dict)]
            calls = next((e.get('model') or [] for e in trace if e.get('kind') == 'calls'), [])
            spent, first = 0.0, None
            for x in calls:
                if str(x.get('call')).startswith('check') and first is None:
                    first = spent
                spent += x.get('usd') or 0
            for k in (kind, 'all tasks'):
                c[k, 'episodes'] += 1
                c[k, 'heavy'] += any(str(x.get('call')).startswith('check') and 'sonnet' in str(x.get('model')) for x in calls)
                c[k, 'refused'] += any(e.get('kind') == 'spend_skip' and 'sonnet' in str(e.get('model')) for e in trace)
                c[k, 'passed'] += bool(ep['verdict'].get('correct'))
                plan[k].append(sum(x.get('usd') or 0 for x in calls if x.get('call') == 'plan'))
                if first is not None:
                    before[k].append(first)
    for k in ('without one', 'with a held-back need', 'all tasks'):
        print(f"{arm:8s} {k:22s} {c[k, 'episodes']:6d}   {c[k, 'heavy']:10d}            {c[k, 'refused']:10d}              {mean(before[k]):.4f}                          {mean(plan[k]):.4f}      {c[k, 'passed']:4d}")
