"""R7, part 5: per run, how many distinct properties the questions named, and whether a held-back requirement was heard.

Phase R of the fork_2 v22 plan. r7_questions.py found that `train` asks as often as the race's best agents and that each
question brings a stated requirement about as often; the best agents name more properties a question (2.7 against
1.9). This counts per run, races 50-54 (the builder's v21 replay folders; read only), for `train`, the source and the
best five, on the tasks where some run heard a held-back requirement (the pipeline's reveal parse):
  - distinct properties the run's questions named (the "What A, B or C would you like for the D?" lists; a question
    in another form is not counted);
  - whether the run heard a held-back requirement, and whether it passed;
  - the pass rate of runs that heard one and of runs that did not;
  - for the runs that heard one and failed, the grader's category and how the run ended; and on tasks with two or more
    held-back properties (as heard by any run), whether the run heard all of them.

usage: python3 -I -B r7_coverage.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import os
import pickle
import re
import statistics
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

WHAT = re.compile(r'^\s*what\s+(.+?)\s+would you like\b', re.I)
rows = collections.defaultdict(list)
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    held_tasks = {t for (t, _), x in parsed.items() if not x.get('ref')}
    held_props = collections.defaultdict(set)
    for (t, _), x in parsed.items():
        if not x.get('ref'):
            held_props[t].add(str(x.get('prop')).lower())
    for e in eps:
        b = e['body']
        if not b or b['task_id'] not in held_tasks:
            continue
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not group:
            continue
        props, heard, heard_props = set(), False, set()
        for x in E.calls_of(b):
            if x['role'] != 'ask':
                continue
            text = ' '.join(str(v) for v in (x['args'] or {}).values() if isinstance(v, str))
            m = WHAT.match(text)
            if m:
                props |= {p.strip().lower() for p in re.split(r',\s*|\s+or\s+', m.group(1)) if p.strip()}
            obs = E.unwrap(x['obs'])
            reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
            if isinstance(reply, str) and parsed.get((b['task_id'], reply)) and not parsed[(b['task_id'], reply)].get('ref'):
                heard = True
                heard_props.add(str(parsed[(b['task_id'], reply)].get('prop')).lower())
        end = 'declined' if b.get('termination_code') == 'declined' else 'ordered' if b.get('termination_code') == 'placed_order' else 'other'
        rows[group].append((race, len(props), heard, bool(b.get('passed')), f'{b.get("failure_category")} ({end})',
                            len(heard_props), len(held_props[b['task_id']])))
    del eps
print('Runs on tasks where some run heard a held-back requirement, races ' + ', '.join(sys.argv[3:]))
for group in ('train', 'sasu_v8', 'best five'):
    r = rows[group]
    if not r:
        continue
    heard = [x for x in r if x[2]]
    not_heard = [x for x in r if not x[2]]
    print(f'   {group:9s} runs {len(r)}; distinct properties named a run: median {statistics.median(x[1] for x in r):.0f}, mean {statistics.mean(x[1] for x in r):.1f}; '
          f'heard a requirement {len(heard)} ({len(heard) / len(r):.0%}); passed when heard {sum(x[3] for x in heard)} of {len(heard)} '
          f'({sum(x[3] for x in heard) / max(1, len(heard)):.0%}), when not {sum(x[3] for x in not_heard)} of {len(not_heard)} '
          f'({sum(x[3] for x in not_heard) / max(1, len(not_heard)):.0%})')
    failed = collections.Counter(x[4] for x in heard if not x[3])
    print('      runs that heard and failed, by category: ' + '; '.join(f'{k} {v} ({v / max(1, len(heard)):.0%} of heard runs)' for k, v in failed.most_common()))
    some = [x for x in heard if x[6] >= 2]
    full = [x for x in some if x[5] >= x[6]]
    print(f'      on tasks with two or more held-back properties known: heard runs {len(some)}; heard all of them {len(full)} '
          f'(passed {sum(x[3] for x in full)}); heard only some {len(some) - len(full)} (passed {sum(x[3] for x in some if x[5] < x[6])})')
    for race in sorted({x[0] for x in r}):
        rr = [x for x in r if x[0] == race]
        print(f'      race {race}: runs {len(rr)}; properties a run {statistics.mean(x[1] for x in rr):.1f}; heard {sum(x[2] for x in rr) / len(rr):.0%}; passed {sum(x[3] for x in rr) / len(rr):.0%}')
