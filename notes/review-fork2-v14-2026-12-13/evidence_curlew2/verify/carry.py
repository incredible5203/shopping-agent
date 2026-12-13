"""Carry-over after a stacked question (independent re-implementation): per agent, task shape and reply class, the share
of stacked questions whose next question names again a listed property the reply did not state ('any'), and whose next
question LEADS with one ('lead'). Reply classes from shopper_replies.reply_class with spread/vocabulary over the runs in
the pickle (Curlew2, sasu_v8, train). Usage: python3 -I -B carry.py PKL"""
import pickle, re, sys, json, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import event_probe as E
import race_process_probe as P
import shopper_replies as S

def ordered(message):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    if not m: return []
    out = []
    for p in re.split(r',| or ', m.group(1)):
        p = p.strip()
        if p and p not in out: out.append(p)
    return out

def prep(path):
    runs = pickle.load(open(path, 'rb'))
    for r in runs:
        pairs = []
        for st in (r['body'] or {}).get('interaction') or []:
            if not st.get('shopper_message'): continue
            text = ' '.join(str(v) for c in st.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
            pairs.append((text, str(st['shopper_message'])))
        r['pairs'] = pairs
        calls = [(s['step_index'], c, False) for s in (r['body'] or {}).get('interaction') or [] for c in s.get('calls') or []]
        r['cart'] = {i for i, q in E.cart_until(calls).items() if q > 0}
        r['placed'] = (r['body'] or {}).get('termination_code') == 'placed_order'
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    spread = S.reply_spread(runs)
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['cart']) for r in g if r['placed'] and r['cart'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    for r in runs:
        r['cls'] = []; r['hp'] = []
        for m, rep in r['pairs']:
            k, props = S.reply_class(rep, spread, vocab[r['task']])
            r['cls'].append(k); r['hp'].append(props if k == 'requirement' else set())
    return runs, by, shape

if __name__ == '__main__':
    runs, by, shape = prep(sys.argv[1])
    tab = collections.defaultdict(lambda: [0, 0, 0])
    for r in runs:
        qs = [ordered(m) for m, _ in r['pairs']]
        for i, q in enumerate(qs):
            if len(q) < 2 or i + 1 >= len(qs) or not qs[i + 1]: continue
            cls = r['cls'][i]
            c = 'requirement' if cls == 'requirement' else 'pool' if cls in ('no preference', 'confused') else 'pacing' if cls == 'pacing' else 'other'
            left = [p for p in q if not any(p in h or h in p for h in r['hp'][i])]
            if c == 'requirement': left = left  # labels not named in the stated requirement
            nxt = qs[i + 1]
            for sh in (shape[r['task']], 'all'):
                t = tab[(r['agent'], sh, c)]
                t[0] += 1; t[1] += any(p in nxt for p in left); t[2] += bool(nxt) and nxt[0] in left
    print('==', sys.argv[1])
    for a in ('Curlew2', 'sasu_v8', 'train'):
        for sh in ('one', 'several', 'all'):
            row = []
            for c in ('requirement', 'pool', 'pacing', 'other'):
                n, any_, lead = tab[(a, sh, c)]
                if n: row.append(f"{c} n={n} any {any_/n:.0%} lead {lead/n:.0%}")
            print(f"  {a:8s} {sh:8s} " + ' | '.join(row))
