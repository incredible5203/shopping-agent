"""Build per-run records for races 49/50/51 using the analysis tools' loader and reply reader (the definitions the
plan's numbers come from), then pickle them for independent statistics. Read-only on the repo (run with -B)."""
import collections, pickle, sys
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
import field_divergence as FD
import race_process_probe as P
import shopper_replies as S

OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work'
RAW = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
       50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
for race in [int(a) for a in sys.argv[1:]]:
    runs = FD.load(RAW[race])
    by_task = collections.defaultdict(list)
    for r in runs:
        by_task[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by_task.items()}
    spread = S.reply_spread(runs)
    for r in runs:
        r['heard'] = set()
        r['replies'] = []
        for msg, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            r['replies'].append((kind, frozenset(props)))
            if kind == 'requirement':
                r['heard'] |= props
        r['asked_forms'] = [frozenset(P.asked_properties(m)) for m, _ in r['pairs']]
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by_task.items()}
    shape = {}
    for t, g in by_task.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    slim = []
    for r in runs:
        slim.append({k: r[k] for k in ('agent', 'task', 'validator', 'passed', 'category', 'placed', 'order', 'seen', 'opened',
                                        'carted', 'steps', 'heard', 'replies', 'asked_forms')} | {'msgs': [m for m, _ in r['pairs']],
                                        'reply_texts': [x for _, x in r['pairs']]})
    pickle.dump({'runs': slim, 'held': held, 'shape': shape}, open(f'{OUT}/r{race}.pkl', 'wb'))
    print(race, len(slim), 'runs', len(by_task), 'tasks')
