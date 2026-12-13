"""Summary tables from baskets_rows.jsonl (several-item tasks, race 52):
1. per agent x world: failed placed runs, wrong/missing item lines, how far the run got with that item's accepted
   listing, and whether the item's held-back pair was heard;
2. w-8e8a 3-line carts: accepted lines per cart and failure category;
3. 5FRa6j task-paired outcomes train vs sasu_v8 (several-item), with a two-sided sign test.
Usage: python3 -I -B summary.py baskets_rows.jsonl"""
import sys, json, collections, math
rows = [json.loads(l) for l in open(sys.argv[1])]
print('## 1. wrong/missing item lines in failed runs (tasks with a pass)')
for fam in ('w-8e8a', 'w-0a1d', 'w-b8a5', 'all'):
    for ag in ('train', 'sasu_v8', 'Curlew2'):
        c = collections.Counter(); n = 0
        for x in rows:
            if x['agent'] != ag or x['passed'] or (fam != 'all' and x['family'] != fam):
                continue
            n += 1
            for it, v in x['items'].items():
                if v['status'] == 'accepted':
                    continue
                heard = 'held pair heard' if v['held'] and set(v['held']) <= set(v['heard']) else 'held pair NOT heard' if v['held'] else 'no held pair'
                c[(v['status'], v['reach'], heard)] += 1
        print(f'  {fam} {ag}: failed runs {n}; wrong/missing item lines {sum(c.values())}')
        for k, v in sorted(c.items(), key=lambda kv: -kv[1]):
            print(f'      {v:3d} {k}')
print('## 2. w-8e8a final carts by line count (placed runs on several-item tasks)')
for ag in ('train', 'sasu_v8', 'Curlew2'):
    c = collections.Counter()
    for x in rows:
        if x['agent'] == ag and x['family'] == 'w-8e8a' and x['placed']:
            c[(x['n_lines'], x['n_ok'], x['n_items'], 'PASS' if x['passed'] else x['category'])] += 1
    print(f'  {ag}: ' + '; '.join(f'{k[0]} lines, {k[1]}/{k[2]} accepted, {k[3]}: {v}' for k, v in sorted(c.items())))
print('## 3. 5FRa6j paired (several-item tasks with a pass)')
for fam in ('w-8e8a', 'w-0a1d', 'w-b8a5', 'all'):
    t = {(x['task']): x['passed'] for x in rows if x['agent'] == 'train' and x['validator'] == '5FRa6j' and (fam == 'all' or x['family'] == fam)}
    s = {(x['task']): x['passed'] for x in rows if x['agent'] == 'sasu_v8' and x['validator'] == '5FRa6j' and (fam == 'all' or x['family'] == fam)}
    both = sorted(set(t) & set(s))
    ot = [k for k in both if t[k] and not s[k]]; os_ = [k for k in both if s[k] and not t[k]]
    n = len(ot) + len(os_); k = min(len(ot), len(os_))
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    print(f'  {fam}: tasks {len(both)}, train {sum(t[k] for k in both)}, sasu {sum(s[k] for k in both)}, only-train {len(ot)} {ot}, only-sasu {len(os_)} {os_}, sign test p={p:.3f}')
