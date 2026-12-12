"""Task shape from cart views of passing (else placed) runs; width of the first property question for train and sasu_v8."""
import pickle, collections, re, sys
CART = {'current_selection', 'your_trolley', 'selection_items', 'basket_lines', 'selection', 'trolley_lines', 'your_bag'}
QTY = ('item_amount', 'count_total', 'amount_total', 'item_count', 'count', 'pieces', 'number', 'qty_total')
Q = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?$')

def lines(run):
    last = None
    for step, tool, k, v in run['lists']:
        if k in CART:
            last = v
    if last is None:
        return None
    n = 0
    for x in last:
        q = next((x[f] for f in QTY if f in x and isinstance(x[f], (int, float))), 1)
        n += q > 0
    return n

def width(text):
    m = Q.match(text.strip())
    if not m:
        return None, None
    labels = [p for p in re.split(r',\s*|\s+or\s+', m.group(1)) if p.strip()]
    return len(labels), m.group(2)

def main(race, agents):
    runs = pickle.load(open(f'{sys.argv[1]}/out/runs_{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape = {}
    for t, g in by.items():
        p = [lines(r) for r in g if r['passed'] and r['term'] == 'placed_order']
        p = [x for x in p if x]
        if p:
            shape[t] = ('several' if max(p) >= 2 else 'one', 'pass')
        else:
            q = [lines(r) for r in g if r['term'] == 'placed_order']
            q = [x for x in q if x]
            shape[t] = (('several' if collections.Counter(q).most_common(1)[0][0] >= 2 else 'one') if q else 'unknown', 'placed')
    cnt = collections.Counter(s for s, _ in shape.values())
    print(f'== {race}: tasks {len(shape)} shapes {dict(cnt)}')
    for name in agents:
        mine = [r for r in runs if r['agent'] == name]
        for sh in ('one', 'several'):
            c = collections.Counter(); bad = []
            for r in mine:
                if shape[r['task']][0] != sh:
                    continue
                c['runs'] += 1
                qs = [(m, rep) for m, rep in r['pairs'] if m]
                c['with messages'] += bool(qs)
                first = next(((m, width(m)) for m, _ in qs if width(m)[0]), None)
                if first is None:
                    if qs:
                        c['messages but no property question'] += 1
                    continue
                c['first property q'] += 1
                c[f'first width {min(first[1][0], 4)}'] += 1
                if first[1][0] != 2:
                    bad.append((r['task'], r['validator'][:6], first[0][:110], len(qs)))
            print(f'  {name} {sh}-item: ' + ', '.join(f'{k} {v}' for k, v in sorted(c.items())))
            for b in bad[:12]:
                print('     not 2:', b)
    return shape

if __name__ == '__main__':
    import json
    allshape = {}
    for race in ('race49', 'race50', 'race51'):
        allshape[race] = main(race, ['train', 'sasu_v8'])
    pickle.dump(allshape, open(f'{sys.argv[1]}/out/shapes.pkl', 'wb'))
