"""R7, part 3: on the tasks where `train` lost by a process miss and other runs passed, who heard a held-back requirement.

Phase R of the fork_2 v22 plan. r7_duties.py found that the words the passing runs share and `train`'s failed runs lack
are mostly property names, the subjects of their questions. A race task holds requirements the request does not state;
the shopper states one when a message names its property (the race's rule that the replica's `ask_rule` copies: a
goal whose held-back point no message named fails, whatever was bought). If that is what `process_requirement_missed`
records, the passing runs heard a held-back requirement and `train`'s missed runs did not.

A reply counts as "heard" when the replay pipeline's template parse finds a stated requirement in it (parsed<RACE>.pkl,
the builder's reveal parse: property, value). For every task with a passing order and a process miss of `train` on an
order: the share of passing runs that heard one, and of `train`'s process-miss runs; and for `train`'s runs that did not
hear one, whether its questions ever named a property the passing runs heard about. As a control, the same for
`train`'s passing runs and for the best five agents' process misses on the same tasks. Read only: the builder's v21
replay folders.

usage: python3 -I -B r7_hearing.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402


def heard(b, task, parsed):
    """The held-back properties the shopper stated in this run's replies, and the run's question texts."""
    props, questions = set(), []
    for c in E.calls_of(b):
        if c['role'] != 'ask':
            continue
        questions.append(' '.join(str(v) for v in (c['args'] or {}).values() if isinstance(v, str)).lower())
        obs = E.unwrap(c['obs'])
        reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else None
        if isinstance(reply, str):
            x = parsed.get((task, reply))
            if x and not x.get('ref'):
                props.add(str(x.get('prop')).lower())
    return props, questions


grand = collections.Counter()
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    by_task = collections.defaultdict(list)
    passes = collections.Counter()
    for e in eps:
        if e['body']:
            by_task[e['body']['task_id']].append(e)
            passes[e['agent']] += bool(e['body'].get('passed'))
    del eps
    best = [a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]]
    c = collections.Counter()
    for t, runs in by_task.items():
        passing = [e for e in runs if e['body'].get('passed') and e['body'].get('termination_code') == 'placed_order']
        misses = [e for e in runs if e['agent'] == 'train' and not e['body'].get('passed')
                  and e['body'].get('failure_category') == 'process_requirement_missed' and e['body'].get('termination_code') == 'placed_order']
        if not passing or not misses:
            continue
        ph = [heard(e['body'], t, parsed) for e in passing]
        heard_props = set().union(*(p for p, _ in ph))
        c['tasks'] += 1
        c['passing runs'] += len(passing)
        c['passing runs that heard'] += sum(1 for p, _ in ph if p)
        for e in misses:
            props, questions = heard(e['body'], t, parsed)
            c['train misses'] += 1
            c['train misses that heard'] += bool(props)
            if not props:
                named = any(p and p in q for p in heard_props for q in questions)
                c['train misses that heard nothing, but named a property passers heard about'] += named
                c['train misses that heard nothing, and never named such a property'] += (not named) and bool(heard_props)
        for e in runs:
            if e['agent'] == 'train' and e['body'].get('passed'):
                c['train passes on these tasks'] += 1
                c['train passes that heard'] += bool(heard(e['body'], t, parsed)[0])
            if e['agent'] in best and not e['body'].get('passed') and e['body'].get('failure_category') == 'process_requirement_missed':
                c['best five misses on these tasks'] += 1
                c['best five misses that heard'] += bool(heard(e['body'], t, parsed)[0])
    for k, v in c.items():
        grand[k] += v

    def line(cc):
        def share(a, b):
            return f'{cc[a]} of {cc[b]} ({cc[a] / cc[b]:.0%})' if cc[b] else f'0 of 0'
        return (f'tasks {cc["tasks"]}; heard a held-back requirement: passing runs {share("passing runs that heard", "passing runs")}; '
                f'train\'s process misses {share("train misses that heard", "train misses")}; train\'s passes there {share("train passes that heard", "train passes on these tasks")}; '
                f'the best five\'s process misses there {share("best five misses that heard", "best five misses on these tasks")}. '
                f'train\'s misses that heard nothing: named a property the passers heard about {cc["train misses that heard nothing, but named a property passers heard about"]}, '
                f'never named one {cc["train misses that heard nothing, and never named such a property"]}')
    print(f'race {race}: ' + line(c))
print('\nraces together: ' + line(grand))
