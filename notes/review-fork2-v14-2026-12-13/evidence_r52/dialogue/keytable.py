"""Reconstruct each run's key table (records opened before its first message, by category) and measure the
distinct-value profile of the labels it led with, train vs sasu_v8 (and Curlew2), task-paired by (task, item).
Usage: python3 -I -B keytable.py PKL"""
import sys, collections, pickle, re, math, statistics
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core
AG = ('train', 'sasu_v8', 'Curlew2')

def norm(s):
    s = re.sub(r'[_\-]+', ' ', str(s).lower()).strip()
    return ' '.join(re.sub(r'(?<=[a-z]{3})s$', '', w) for w in s.split())

def toks(s):
    return {re.sub(r'(?<=[a-z]{3})(?:es|s)$', '', w) for w in re.findall(r'[a-z]+', str(s).lower())} - {'or', 'and', 'the', 'for'}

def sign_p(a, b):
    n = a + b
    k = min(a, b)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

def table(r, before):
    cats = collections.defaultdict(list)
    for pid, rec in r['records'].items():
        if rec['kv'] and rec.get('step', 0) < before and rec.get('cat'):
            cats[rec['cat']].append(rec['kv'])
    out = {}
    for cat, recs in cats.items():
        keys = collections.defaultdict(collections.Counter)
        for kv in recs:
            for k, v in kv.items():
                keys[norm(k)][v] += 1
        out[cat] = {'read': len(recs), 'keys': {k: (sum(c.values()), len(c), max(c.values())) for k, c in keys.items()}}
    return out

def cat_of(tab, item):
    best, score = None, 0
    for cat in tab:
        s = len(toks(cat) & toks(item or ''))
        if s > score:
            best, score = cat, s
    return best

def main():
    runs = pickle.load(open(sys.argv[1], 'rb'))
    ctx = core.annotate(runs)
    core.annotate_refined(runs, ctx)
    rows = []
    reads = collections.defaultdict(list)
    for r in runs:
        if r['agent'] not in AG or not r['msgs']:
            continue
        tab = table(r, r['msgs'][0]['step'])
        for cat, t in tab.items():
            reads[(r['agent'], r['world'])].append(t['read'])
        seen_items = collections.OrderedDict()
        for mi, m in enumerate(r['msgs']):
            if not m['props']:
                continue
            seen_items.setdefault(m['ikey'], []).extend(p for p in m['props'] if p not in seen_items.get(m['ikey'], []))
        for ikey, labels in seen_items.items():
            phrase = next((m['item'] for m in r['msgs'] if m['ikey'] == ikey), ikey)
            cat = cat_of(tab, phrase)
            if not cat:
                continue
            t = tab[cat]
            for rank, lab in enumerate(labels):
                k = t['keys'].get(norm(lab))
                rows.append({'agent': r['agent'], 'world': r['world'], 'task': r['task'], 'validator': r['validator'], 'item': ikey,
                             'rank': rank, 'label': lab, 'read': t['read'], 'in_table': k is not None,
                             'carried': k[0] if k else 0, 'distinct': k[1] if k else 0, 'top': k[2] if k else 0,
                             'held': lab in r['held2']})
    pickle.dump(rows, open('keytable_rows.pkl', 'wb'))
    print('records with a key table read before the first message, per category (median, max, share >= 30):')
    for (a, w), v in sorted(reads.items()):
        print(f'  {a:8s} {w[:6]} n={len(v):3d} median {statistics.median(v):5.1f} max {max(v):3d} >=30: {sum(x >= 30 for x in v)}')

    def prof(g):
        n = len(g)
        if not n:
            return 'n=0'
        inT = [x for x in g if x['in_table']]
        many = [x for x in inT if x['distinct'] >= max(3, 0.6 * x['carried'])]
        few = [x for x in inT if 2 <= x['distinct'] <= 6 and x['distinct'] < 0.6 * x['carried']]
        one = [x for x in inT if x['distinct'] <= 1]
        md = statistics.mean([x['distinct'] / max(x['carried'], 1) for x in inT]) if inT else float('nan')
        return (f"n={n:3d} in-table {len(inT) / n:4.0%} many-valued {len(many) / max(len(inT), 1):4.0%} handful {len(few) / max(len(inT), 1):4.0%} "
                f"single {len(one) / max(len(inT), 1):4.0%} mean distinct/carried {md:.2f} held {sum(x['held'] for x in g)}")

    for w in sorted({x['world'] for x in rows}) + ['ALL']:
        for rk in ('lead (rank 0)', 'rank 1-2', 'all'):
            for a in AG:
                g = [x for x in rows if x['agent'] == a and (w == 'ALL' or x['world'] == w) and
                     (rk == 'all' or (rk.startswith('lead') and x['rank'] == 0) or (rk.startswith('rank 1') and x['rank'] in (1, 2)))]
                print(f'  {w[:6]:6s} {rk:13s} {a:8s} {prof(g)}')
    # paired: lead label distinct ratio, train vs sasu same task/item, shared validator and both
    print('\npaired by (task, item): lead label many-valued? train vs sasu_v8')
    for vm in ('5FRa6j', ''):
        for w in sorted({x['world'] for x in rows}) + ['ALL']:
            lead = collections.defaultdict(dict)
            for x in rows:
                if x['rank'] == 0 and x['in_table'] and x['validator'].startswith(vm) and (w == 'ALL' or x['world'] == w):
                    lead[(x['task'], x['item'])].setdefault(x['agent'], []).append(x['distinct'] / max(x['carried'], 1))
            more = less = same = 0
            for k, d in lead.items():
                if 'train' in d and 'sasu_v8' in d:
                    a, b = statistics.mean(d['train']), statistics.mean(d['sasu_v8'])
                    more += a > b; less += a < b; same += a == b
            print(f'  validator {vm or "both":6s} {w[:6]:6s} train lead more-valued {more}, less-valued {less}, same {same}; sign p={sign_p(more, less):.3f}')


if __name__ == '__main__':
    main()
