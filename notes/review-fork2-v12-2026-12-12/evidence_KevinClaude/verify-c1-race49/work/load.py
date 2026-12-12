"""Load race harvests with the repository's own loader (mirrored, sha-checked copies) and reply reader.
Store, per run, the message sequence with: asked properties, reply class, properties named.
Read-only on the harvests. Output: race{N}.pkl in this folder."""
import collections
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', 'mirror', 'forks', 'fork_2', 'analysis', 'tools')
sys.path.insert(0, os.path.abspath(TOOLS))
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
        50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}

for race in [int(a) for a in sys.argv[1:]] or RAWS:
    raw = RAWS[race]
    runs = FD.load(raw)
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    # vocabulary exactly as width_within_task.py builds it
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40},
                       key=len, reverse=True) for t, g in by.items()}
    out_runs = []
    for r in runs:
        seq = []
        heard = set()
        for m, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            seq.append((len(P.asked_properties(m)), kind, frozenset(props), m[:300], str(reply)[:300]))
            if kind == 'requirement':
                heard |= props
        out_runs.append({'agent': r['agent'], 'task': r['task'], 'validator': r['validator'], 'passed': r['passed'],
                         'placed': r['placed'], 'order_n': len(r['order']), 'seq': seq, 'heard': frozenset(heard)})
    with open(os.path.join(HERE, f'race{race}.pkl'), 'wb') as fh:
        pickle.dump(out_runs, fh)
    print(race, len(out_runs), 'runs', len(by), 'tasks')
