"""Report P2 coverage, paired outcomes and sensitivity of the saved retry check.

Run from forks/fork_2 with the local run parent as argument. All data stay local.
"""
import ast
from collections import Counter
import json
from pathlib import Path
import sys

base = Path(sys.argv[1])
src = Path('analysis/v20-prep/run_lines.py')
tree = ast.parse(src.read_text())
tree.body = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in ('refused_pairs', 'refusals')]
module = {}
exec(compile(tree, str(src), 'exec'), module)
refusals = module['refusals']
signals = ('end_counts_fixed', 'end_faults', 'proven_order', 'forced_buy', 'forced_refuse',
           'gate_code_asks', 'code_gate', 'starved', 'history_cut')
coverage, sensitivity = Counter(), Counter()


def retry(events):
    for i, e in enumerate(events):
        if e['kind'] != 'starved':
            continue
        begin = i - 3 if events[i - 3]['kind'] == 'loop_guess' else i - 2
        repeated = events[:i + 1] + events[begin:i] + events[i + 1:]
        stripped = [x for x in repeated if x['kind'] != 'loop_guess']
        for name, trace in [('original', events), ('synthetic', repeated), ('synthetic_without_guess', stripped)]:
            sensitivity[name] += int(bool(refusals(trace)[1]))


def data(folder, current):
    rows = {}
    for line in (folder / 'episodes.jsonl').read_text().splitlines():
        r = json.loads(line)
        tasks = r['task'].split('+')
        verdict = r['verdict']
        if len(tasks) == 1:
            wins = set(tasks) if verdict['correct'] else set()
            failures = Counter() if wins else Counter([verdict['category']])
        else:
            detail = verdict['details'][0]
            wins = {x['task'] for x in detail['parts'] if x['category'] == 'correct'}
            failures = Counter(x['category'] for x in detail['parts'] if x['category'] != 'correct')
            if detail['declined']:
                failures['declined'] += len(tasks)
            assert len(wins) + sum(failures.values()) == len(tasks)
        path = folder / 'events' / (r['episode'].replace(':', '-', 1) + '.json')
        events = json.loads(path.read_text())
        hits = [e['kind'] for e in events if e['kind'] in signals]
        if current:
            coverage.update(hits)
            retry(events)
            if hits:
                why = [e['why'] for e in events if e['kind'] == 'proven_order']
                print(' ', folder.name, tasks[0], len(wins), hits, *why)
        assert r['task'] not in rows
        rows[r['task']] = wins, failures, hits
    return rows


for cell in ('single', 'four', 'K6', 'KL6', 'KP6'):
    stats, by_group, by_seed, errors = Counter(), Counter(), Counter(), Counter()
    print(cell)
    for seed in range(1 if cell in ('single', 'four') else 4):
        if cell in ('single', 'four'):
            run = 80 if cell == 'single' else 81
            paths = [next(Path('eval').glob(f'run{n}-f2v*')) for n in (run, run + 2)]
        else:
            paths = [base / ('v19k6' if cell == 'K6' else 'p1') / f'{cell}-v19-s{seed}',
                     base / 'p2' / f'{cell}-v20-s{seed}']
        old, new = data(paths[0], False), data(paths[1], True)
        assert old.keys() == new.keys()
        for key in old:
            a, b = old[key][0], new[key][0]
            errors.update(new[key][1])
            count = len(key.split('+'))
            stats.update(episodes=1, goals=count, v19=len(a), v20=len(b), gains=len(b-a), losses=len(a-b),
                         whole19=int(len(a) == count), whole20=int(len(b) == count),
                         starved19=int('starved' in old[key][2]), starved20=int('starved' in new[key][2]))
            by_group[key.split('+')[0]] += len(b) - len(a)
            by_seed[seed] += len(b) - len(a)
    print(' ', dict(stats))
    print('  v20 failures', dict(sorted(errors.items())))
    if cell.endswith('6'):
        print('  net by basket', dict(sorted(by_group.items())), 'by seed', dict(by_seed))
print('P2 trace counts', {k: coverage[k] for k in signals})
print('Retry check failures out of six traces per condition', dict(sensitivity))
