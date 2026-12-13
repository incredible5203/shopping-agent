import sys, json, collections, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade-verify/scripts')
import race_carts

def replacements(r):
    """Cart transitions where exactly one id leaves and one id enters (possibly over two consecutive incremental writes)."""
    out = []
    W = r['writes']
    i = 0
    while i < len(W):
        si, n, b, a = W[i]
        gone = set(b) - set(a); new = set(a) - set(b)
        if len(gone) == 1 and len(new) == 1:
            out.append((si, si, gone.pop(), new.pop(), 'one-write', b, a)); i += 1; continue
        if i + 1 < len(W) and W[i + 1][0] - si <= 2:
            si2, n2, b2, a2 = W[i + 1]
            gone = set(b) - set(a2); new = set(a2) - set(b)
            if len(gone) == 1 and len(new) == 1:
                order = 'add-then-drop' if (set(a) - set(b)) else 'drop-then-add'
                out.append((si, si2, gone.pop(), new.pop(), order, b, a2)); i += 2; continue
        i += 1
    return out

def first_finish(r):
    return r['ends'][0][0] if r['ends'] else None

def analyse(race):
    rows = []
    for r in race_carts.runs(race):
        reps = replacements(r)
        ff = first_finish(r)
        px = r['prices']
        undone = []
        kept_cheap_late = []
        for k, (s1, s2, old, new, order, b, a) in enumerate(reps):
            po, pn = px.get(old), px.get(new)
            cheaper = po is not None and pn is not None and pn < po
            back = [x for x in reps[k + 1:] if x[2] == new and x[3] == old]
            if cheaper and back:
                undone.append((s1, s2, old, new, order, back[0][0], back[0][4], po, pn))
            if cheaper and ff is not None and s2 < ff and ff - s2 <= 8 and new in r['final'] and not back:
                kept_cheap_late.append((s1, s2, old, new, order, po, pn))
        rows.append(dict(who=r['who'], task=r['task'], val=r['val'], world=r['world'], passed=r['passed'], cat=r['cat'], term=r['term'],
                         n=r['n'], ff=ff, ends=r['ends'], undone=undone, kept=kept_cheap_late, views_ok=r['views_ok'], views_bad=r['views_bad'],
                         reps=[(x[0], x[1], x[2], x[3], x[4], px.get(x[2]), px.get(x[3])) for x in reps]))
    return rows

def fisher(a, n1, b, n2):
    # two-sided Fisher exact for 2x2 [[a, n1-a],[b, n2-b]]
    from math import comb
    tot = a + b; N = n1 + n2
    def p(x): return comb(n1, x) * comb(n2, tot - x) / comb(N, tot)
    p0 = p(a)
    return sum(p(x) for x in range(max(0, tot - n2), min(tot, n1) + 1) if p(x) <= p0 + 1e-12)

if __name__ == '__main__':
    allrows = {}
    for race in (50, 51, 52):
        rows = analyse(race); allrows[race] = rows
        print(f'== race {race}')
        for who in ('train', 'sasu_v8'):
            g = [r for r in rows if r['who'] == who]
            print(f'  {who}: runs {len(g)} views ok {sum(r["views_ok"] for r in g)} bad {sum(r["views_bad"] for r in g)} | runs with undone cheaper swap {sum(bool(r["undone"]) for r in g)}'
                  f' | runs with kept cheaper swap within 8 steps before first finish {sum(bool(r["kept"]) for r in g)} | passed {sum(r["passed"] for r in g)}'
                  f' | no final order {sum(r["term"]=="no_final_order" for r in g)}')
            orders = collections.Counter(x[4] for r in g for x in r['reps'])
            print('     replacement write orders (all):', dict(orders))
            ou = collections.Counter(x[4] for r in g for x in r['undone'])
            print('     undone-swap forward write orders:', dict(ou), ' revert orders:', dict(collections.Counter(x[6] for r in g for x in r['undone'])))
        for who in ('train', 'sasu_v8'):
            for r in rows:
                if r['who'] == who and r['undone']:
                    print('   UNDONE', who, r['task'], r['val'], r['world'], 'n', r['n'], 'ff', r['ff'], 'term', r['term'], 'cat', r['cat'], 'passed', r['passed'], r['undone'])
        a = sum(bool(r['undone']) for r in rows if r['who'] == 'train'); b = sum(bool(r['undone']) for r in rows if r['who'] == 'sasu_v8')
        n1 = sum(r['who'] == 'train' for r in rows); n2 = sum(r['who'] == 'sasu_v8' for r in rows)
        print(f'  undone: train {a}/{n1} vs sasu {b}/{n2}, Fisher two-sided p={fisher(a, n1, b, n2):.3f}')
        ta = len({r['task'] for r in rows if r['who'] == 'train' and r['undone']}); tb = len({r['task'] for r in rows if r['who'] == 'sasu_v8' and r['undone']})
        print(f'  distinct tasks with an undone swap: train {ta}, sasu {tb}')
    json.dump({k: v for k, v in allrows.items()}, open(sys.argv[1], 'w'), default=str)
