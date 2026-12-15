"""R7, part 2: the process duty a task held, inferred from what its passing runs share and `train`'s failed run lacks.

Phase R of the fork_2 v22 plan. r7_process.py found that `train`'s process misses are not told apart by how many
messages it sent or by a message just before checkout: the duties are particular to each task (ask a given question,
tell a given fact, advise a check), and the race bodies do not state them. This infers them from the runs themselves.
For every task of a race on which some run passed by ordering and `train` ordered and failed with
`process_requirement_missed`:
  - **duty words:** words (four letters or more, outside a list of common and template words) that 60% or more of the
    passing runs used in their messages to the shopper, and that 20% or fewer of the task's failed process-miss runs
    (any agent) used. A miss "lacks the duty words" when `train`'s run used none of them;
  - **duty tools:** roles (compare, cart view, open, browse and the like) that 80% or more of the passing runs used and
    `train`'s run did not.
Each miss is put in one class: lacks the duty words; lacks a duty tool; both; neither (not found). Examples of duty
words per task are printed so the duty can be read. Read only: the builder's v21 replay folders.

usage: python3 -I -B r7_duties.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

COMMON = set('''what would like that this with your have from they them there their which about before order place
please could should will just also into than then when were been being more most some such only other these those
thanks thank here item items listing listings cart basket shop store want need does said tell know make sure okay
shall like would your you'''.split())
WORD = re.compile(r"[a-z][a-z'\-]{3,}")


def messages(calls):
    return [' '.join(str(v) for v in (c['args'] or {}).values() if isinstance(v, str)).lower() for c in calls if c['role'] == 'ask']


def words(texts):
    out = set()
    for t in texts:
        out |= {w for w in WORD.findall(t) if w not in COMMON}
    return out


grand = collections.Counter()
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    by_task = collections.defaultdict(list)
    for e in eps:
        if e['body']:
            by_task[e['body']['task_id']].append(e)
    del eps
    c = collections.Counter()
    examples = []
    for t, runs in by_task.items():
        passing = [E.calls_of(e['body']) for e in runs if e['body'].get('passed') and e['body'].get('termination_code') == 'placed_order']
        if not passing:
            continue
        misses_all = [E.calls_of(e['body']) for e in runs if not e['body'].get('passed') and e['body'].get('failure_category') == 'process_requirement_missed']
        train_misses = [e for e in runs if e['agent'] == 'train' and not e['body'].get('passed')
                        and e['body'].get('failure_category') == 'process_requirement_missed' and e['body'].get('termination_code') == 'placed_order']
        if not train_misses:
            continue
        pw = [words(messages(calls)) for calls in passing]
        mw = [words(messages(calls)) for calls in misses_all]
        vocab = set().union(*pw)
        duty = sorted(w for w in vocab if sum(w in s for s in pw) / len(pw) >= 0.6 and (not mw or sum(w in s for s in mw) / len(mw) <= 0.2))
        roles_pass = [{c['role'] for c in calls if c['role']} for calls in passing]
        duty_roles = sorted(r for r in set().union(*roles_pass) if r not in ('buy', 'ask', 'cart', 'search', 'refuse')
                            and sum(r in s for s in roles_pass) / len(roles_pass) >= 0.8)
        for e in train_misses:
            calls = E.calls_of(e['body'])
            tw = words(messages(calls))
            troles = {c['role'] for c in calls if c['role']}
            lacks_words = bool(duty) and not (set(duty) & tw)
            lacks_tool = [r for r in duty_roles if r not in troles]
            kind = ('both' if lacks_words and lacks_tool else 'lacks the duty words' if lacks_words
                    else 'lacks a duty tool' if lacks_tool else 'neither found')
            c[kind] += 1
            c['misses'] += 1
            c['tasks with duty words'] += bool(duty)
            if lacks_words and len(examples) < 8:
                examples.append((t, duty[:8], sorted(tw)[:10]))
            if lacks_tool:
                c['lacks tool ' + '+'.join(lacks_tool)] += 1
    for k, v in c.items():
        grand[k] += v
    print(f'race {race}: train\'s process misses on orders, on tasks some run passed: {c["misses"]}; of them on tasks with duty words: {c["tasks with duty words"]}')
    for kind in ('lacks the duty words', 'lacks a duty tool', 'both', 'neither found'):
        if c[kind]:
            print(f'   {c[kind]:4d}  {kind}')
    for k in sorted(k for k in c if k.startswith('lacks tool ')):
        print(f'         {k}: {c[k]}')
    for t, duty, tw in examples:
        print(f'      e.g. {t}: the passing runs\' words {duty}; train used {tw}')
print('\nraces together: ' + '; '.join(f'{k} {v}' for k, v in grand.most_common() if not k.startswith('lacks tool ')))
