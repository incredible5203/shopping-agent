"""Load the three race harvests with the analysis tools' own loader and reply reader; pickle per race.
Read-only on the harvests; tools are mirrored copies (sha-checked) of forks/fork_2/analysis/tools."""
import collections, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', 'mirror', 'forks', 'fork_2', 'analysis', 'tools')
sys.path.insert(0, TOOLS)
import field_divergence as FD
import race_process_probe as P
import shopper_replies as S

RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
        50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
for race, raw in RAWS.items():
    runs = FD.load(raw)
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    for r in runs:
        r['heard'] = set()
        r['msgs'] = []
        for m, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            asked = P.asked_properties(m)
            r['msgs'].append({'m': m, 'reply': reply, 'asked': asked, 'kind': kind, 'props': props,
                              'spread': spread.get(S.key(reply), 0)})
            if kind == 'requirement':
                r['heard'] |= props
        for k in ('seen', 'opened', 'carted'):
            r.pop(k, None)
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = sizes.most_common(1)[0][0] if sizes else 0
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    out = {'runs': runs, 'shape': shape, 'held': held, 'vocab': vocab}
    with open(os.path.join(HERE, f'race{race}.pkl'), 'wb') as fh:
        pickle.dump(out, fh)
    print(race, len(runs), 'runs', len(by), 'tasks', sum(1 for t in shape if shape[t] > 1), 'several-item tasks')
