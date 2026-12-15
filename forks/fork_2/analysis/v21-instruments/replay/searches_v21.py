"""searches.py of e2-judge/replay with the free-text argument learned per search tool: found in v21 phase I (C6).

The original reads a search call's text from the arguments whose names match a closed list (keyword, terms, findq,
text, query, words, freeq, qstring). Race 53's `hunt_items(free_q)` and `SeekListings(QInput)` and race 54's
`locate_listings(needle)` are not on it, so with the roles repaired two of race 53's three worlds still had no search
read (pipeline_v21.py, check C6). The root cause is I2's: a closed list of names for something each race renames.

Here, for each tool with the search role, the free-text argument is:
  - the argument the original list names, if one does (so races 49-52 read exactly as before);
  - else the string argument with the most distinct values, if it has 30 or more, leaving out arguments whose values
    look like continuation tokens (one word with a digit, eight characters or more) or carry few values (an aisle or a
    mode).
The learned arguments are printed. Output: search<RACE>.pkl, in the original's shape. Run through pipeline_v21.py.
"""
import collections
import pickle
import re
import sys

sys.dont_write_bytecode = True
import engine51 as E  # noqa: E402  (the module pipeline_v21.py installed the roles in)

TEXT_ARG = re.compile(r'keyword|terms|findq|text|query|words|freeq|qstring', re.I)
TOKEN = re.compile(r'^(?=.*\d)[A-Za-z0-9_\-=+/.]{8,}$')


def learn_text_args(eps):
    values = collections.defaultdict(lambda: collections.defaultdict(set))
    for e in eps:
        b = e['body']
        if not b:
            continue
        for c in E.calls_of(b):
            if c['role'] != 'search':
                continue
            for k, v in c['args'].items():
                if isinstance(v, str) and v.strip():
                    values[c['tool']][k].add(v.strip())
    out = {}
    for tool, args in values.items():
        named = [k for k in args if TEXT_ARG.search(k)]
        if named:
            out[tool] = set(named)
            continue
        cands = [(len(vals), k) for k, vals in args.items()
                 if len(vals) >= 30 and sum(1 for v in vals if TOKEN.match(v)) < 0.5 * len(vals)]
        if cands:
            out[tool] = {max(cands)[1]}
    return out


def task_searches(eps, text_args):
    S = collections.defaultdict(lambda: collections.defaultdict(list))
    for e in eps:
        b = e['body']
        if not b:
            continue
        for c in E.calls_of(b):
            if c['role'] != 'search':
                continue
            for k, v in c['args'].items():
                if isinstance(v, str) and k in text_args.get(c['tool'], ()) and v.strip():
                    S[b['task_id']][e['agent']].append(v.strip().lower())
    return S


if __name__ == '__main__':
    race = int(sys.argv[1])
    eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
    text_args = learn_text_args(eps)
    print('free-text arguments by search tool:', {t: sorted(a) for t, a in sorted(text_args.items())})
    S = task_searches(eps, text_args)
    pickle.dump({t: {a: l for a, l in d.items()} for t, d in S.items()}, open(f'search{race}.pkl', 'wb'))
    print(race, 'tasks with searches', len(S))
