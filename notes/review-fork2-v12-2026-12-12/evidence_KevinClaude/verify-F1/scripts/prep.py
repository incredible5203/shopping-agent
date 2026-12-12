"""My prep: reply classes (analysis reader shopper_replies.py), task shape, held-back properties. Independent code."""
import collections, pickle, re, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import shopper_replies as S  # noqa
import race_process_probe as P  # noqa
DATA = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1/data'

def props_ordered(message):
    """Ordered property list from 'what/which X, Y or Z would you like/should/do you' (same pattern as P.asked_properties)."""
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', str(message).split('?')[0].lower())
    if not m:
        return []
    out = []
    for p in re.split(r',| or ', m.group(1)):
        p = p.strip()
        if p and p not in out:
            out.append(p)
    return out

def prep(race):
    runs = pickle.load(open(f'{DATA}/race{race}.pkl', 'rb'))
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    for r in runs:
        r['cls'] = [S.reply_class(rep, spread, vocab[r['task']]) for _, rep in r['pairs']]
        r['heard'] = set().union(*[p for k, p in r['cls'] if k == 'requirement']) if r['cls'] else set()
    cnt = collections.defaultdict(collections.Counter)
    for r in runs:
        cnt[r['task']].update(r['heard'])
    held = {t: {p for p, n in c.items() if n >= 2} for t, c in cnt.items()}
    return runs, by, vocab, shape, held, spread
