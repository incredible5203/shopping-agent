import collections, pickle, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_process_probe as P
import shopper_replies as S
AG = ['Curlew2', 'sasu_v8', 'train']
import os
FIX = os.environ.get('NOFIX') is None  # rare reply naming a task property = stated requirement (see misclass.py)


def prepare(path):
    runs = pickle.load(open(path, 'rb'))
    by_task = collections.defaultdict(list)
    for r in runs:
        by_task[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by_task.items()}
    spread = S.reply_spread(runs)
    for r in runs:
        r['heard'] = set(); r['classes'] = []; r['heard_by_msg'] = []
        for m, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            if FIX and kind in ('no preference', 'pacing', 'confused') and spread.get(S.key(reply), 0) < S.SPREAD:
                named = S.named(reply, vocab[r['task']])
                if named:
                    kind, props = 'requirement', named
            if kind == 'requirement':
                r['heard'] |= props
            if kind in ('generic other', 'unclassed') and P.ACK.search(reply):
                kind = 'acknowledgement'
            r['classes'].append(kind)
            r['heard_by_msg'].append(props if kind == 'requirement' else set())
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by_task.items()}
    shape = {}
    for t, g in by_task.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    accepted = {t: set().union(set(), *[r['order'] for r in g if r['passed'] and r['placed']]) for t, g in by_task.items()}
    return runs, by_task, vocab, spread, held, shape, accepted
