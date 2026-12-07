import json, collections, sys
rows=[json.loads(l) for l in open('digest-tests.jsonl')]
m=[r for r in rows if r.get('family')=='multi' and r['node'].startswith('pytest::')]
O=collections.defaultdict(list)
for l in open('verdicts-live.jsonl'):
    v=json.loads(l)
    if v['identity'] in ('multi_optimizer.constraint_table.v21','multi_optimizer.basket_frontier.v19'):
        O[v['node']].append(v)
def fn(r): return r['node'].split('::')[2].split('[')[0]
cl=collections.defaultdict(list)
for r in m: cl[(fn(r), r['cat'])].append(r)
for k,rs in sorted(cl.items()):
    kinds=collections.Counter()
    ocs=collections.Counter()
    for r in rs:
        o=r.get('order')
        if o is None: kinds['no_order_diff']+=1
        else:
            a,b=o.get('a'),o.get('b')
            kinds[('a' if a else '-')+('b' if b else '-')+('=' if a==b else '!')]+=1
        nk=r['node'][len('pytest::'):]
        for v in O.get(nk,[]):
            ocs[(v['harness'],v['verdict']['category'])]+=1
        if nk not in O: ocs['NO_ORACLE']+=1
    files=collections.Counter(r['file'].split('/')[-1] if r['file'] else None for r in rs)
    outs=collections.Counter(json.dumps(r['outcomes'],sort_keys=True) for r in rs)
    print(len(rs), k, dict(kinds), dict(ocs), dict(files), dict(outs))
