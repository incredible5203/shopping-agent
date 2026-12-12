"""Shared helpers for the M1 review measurements (read-only on the harvest caches)."""
import collections, os, pickle, re, sys
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
import shopper_replies as S  # noqa
import race_process_probe as P  # noqa
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/cache'

def load(race):
    return pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))

def by_task(runs):
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    return by

def shapes(by):
    out = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        out[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    return out

def items_count(by):
    out = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        out[t] = sizes.most_common(1)[0][0] if sizes else 0
    return out

def vocab_of(by):
    return {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
            for t, g in by.items()}

def key(text):
    return S.key(text)
