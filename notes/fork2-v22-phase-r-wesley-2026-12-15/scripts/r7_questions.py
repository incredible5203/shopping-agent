"""R7, part 4: how `train` asks, against the race's best agents and its source: properties per question, and what came back.

Phase R of the fork_2 v22 plan. r7_hearing.py found that `train`'s process misses are mostly runs that heard no
held-back requirement where the passing runs did. This compares the questions themselves, races 50-54 (the builder's
v21 replay folders; read only), for `train`, the source and the five agents with the most passes in each race:
  - questions a run, and runs with no question;
  - the properties a question names: the question templates of these races name them as "What A, B or C would you like
    for the D?", so they are counted between "What" and "would you like" (a question in another form counts as one);
  - what came back: a stated requirement (the pipeline's reveal parse, parsed<RACE>.pkl, references to another listing's
    value left out, as r7_hearing.py does), a reply asking to repeat or put it more simply (confusion, by its words),
    or anything else;
  - the share of questions that brought a stated requirement, by the number of properties named.

usage: python3 -I -B r7_questions.py REPO_ROOT WORK_ROOT RACE [RACE ...]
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

WHAT = re.compile(r'^\s*what\s+(.+?)\s+would you like\b', re.I)
CONFUSED = re.compile(r"didn'?t catch|catch your meaning|missed your meaning|lost on|i'?m lost|lost my bearings|tangled|untangle|"
                      r"squint|come again|again,? please|send (?:it|that) (?:again|once more)|go again|another go|simpler|plainer|"
                      r"more simply|simple terms|repeat|didn'?t follow|can'?t follow|blew right by|went by like|out of my depth|"
                      r"too technical|too clever|take it from the top|make (?:it )?plainer|bring it round again|which bit do you want", re.I)


def n_props(text):
    m = WHAT.match(text)
    if not m:
        return 1
    return len([p for p in re.split(r',\s*|\s+or\s+', m.group(1)) if p.strip()])


grand = collections.defaultdict(collections.Counter)
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    c = collections.defaultdict(collections.Counter)
    for e in eps:
        b = e['body']
        if not b:
            continue
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not group:
            continue
        g = c[group]
        g['runs'] += 1
        asks = [x for x in E.calls_of(b) if x['role'] == 'ask']
        g['runs with no question'] += not asks
        for x in asks:
            text = ' '.join(str(v) for v in (x['args'] or {}).values() if isinstance(v, str))
            obs = E.unwrap(x['obs'])
            reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
            reply = reply if isinstance(reply, str) else ''
            k = n_props(text)
            bucket = str(k) if k <= 3 else '4-6' if k <= 6 else '7+'
            x = parsed.get((b['task_id'], reply))
            revealed = bool(x) and not x.get('ref')   # as r7_hearing.py: a reference to another listing's value is not counted
            confused = bool(CONFUSED.search(reply))
            g['questions'] += 1
            g['properties named'] += k
            g[f'questions naming {bucket}'] += 1
            g[f'requirement stated, naming {bucket}'] += revealed
            g[f'confusion, naming {bucket}'] += confused
            g['requirement stated'] += revealed
            g['confusion'] += confused
    del eps
    for group, g in c.items():
        for k, v in g.items():
            grand[group][k] += v
    print(f'race {race}:')
    for group in ('train', 'sasu_v8', 'best five'):
        g = c[group]
        if not g['runs']:
            continue
        q = g['questions'] or 1
        print(f'   {group:9s} questions a run {g["questions"] / g["runs"]:.2f}; runs with none {g["runs with no question"] / g["runs"]:.0%}; '
              f'properties a question {g["properties named"] / q:.1f}; a stated requirement {g["requirement stated"] / q:.0%} of questions; '
              f'confusion {g["confusion"] / q:.0%}')
print('\nraces together, by the number of properties a question names (share of such questions; a stated requirement; confusion):')
for group in ('train', 'sasu_v8', 'best five'):
    g = grand[group]
    q = g['questions'] or 1
    print(f'   {group:9s} questions a run {g["questions"] / max(1, g["runs"]):.2f}; properties a question {g["properties named"] / q:.1f}; '
          f'a stated requirement {g["requirement stated"] / q:.0%}; confusion {g["confusion"] / q:.0%}')
    print('      ' + '; '.join(f'{b}: {g[f"questions naming {b}"] / q:.0%} of questions, stated {g[f"requirement stated, naming {b}"] / max(1, g[f"questions naming {b}"]):.0%}, '
                              f'confusion {g[f"confusion, naming {b}"] / max(1, g[f"questions naming {b}"]):.0%}'
                              for b in ('1', '2', '3', '4-6', '7+') if g[f'questions naming {b}']))
