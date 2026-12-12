# LI-5 verification: exposure of merge_twins' same_kind rule (agent_v12.py:2478, 2491-2493) in races 50/51:
# several-item tasks whose passing orders hold two lines from one store category (same-shelf items, where the source's
# shelf-only merge and v12's same-kind merge can differ), and how many lines sasu_v8 / train ordered there.
import json, gzip, glob, re, collections, pickle
RAW = {'r49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
CATKEYS = ('category', 'item_section', 'kind', 'area')


def cats_in(obs, out):
    def walk(x):
        if isinstance(x, dict):
            pid = next((x[k] for k in ('id', 'key', 'catalog_product_id', 'catalog_pid', 'pid_ref', 'product_id', 'item_id', 'listing_id', 'sku') if isinstance(x.get(k), str) and re.match(r'p-[0-9a-f]{12}', x[k])), None)
            for k in CATKEYS:
                if isinstance(x.get(k), str) and isinstance(pid, str):
                    out[pid] = x[k]
                    break
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str) and ' | ' in x:
            parts = dict(p.split(': ', 1) for p in x.split(' | ') if ': ' in p)
            ident = parts.get('id') or parts.get('pid_ref') or parts.get('key')
            for k in CATKEYS:
                if k in parts and ident:
                    out[ident.strip()] = parts[k].strip()
                    break
    walk(obs)


shapes = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/shapes.json'))
for race in ('r49', 'r50', 'r51'):
    pcat = {}
    for f in glob.glob(RAW[race] + '/feedback/*/*.json.gz'):
        b = json.load(gzip.open(f))['body']
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                cats_in(c.get('observation'), pcat)
    runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/{race}_runs.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    exposed = []
    for t, g in by.items():
        if shapes[race][t] != 'several':
            continue
        passing = [r for r in g if r['passed'] and r['placed'] and r['order']]
        dup = [r for r in passing if len({pcat.get(i) for i in r['order']}) < len(r['order'])]
        if passing and len(dup) * 2 > len(passing):
            exposed.append(t)
    print(f'== {race}: product categories known {len(pcat)}; several-item tasks {sum(v == "several" for v in shapes[race].values())}; '
          f'tasks whose passing orders mostly hold two lines of one category: {len(exposed)}')
    for t in sorted(exposed):
        g = by[t]
        line = []
        for ag in ('sasu_v8', 'train'):
            for r in g:
                if r['agent'] == ag:
                    line.append(f"{ag}:{r['validator'][:4]}:{'P' if r['passed'] else 'F'}{len(r['order']) if r['placed'] else 'x'}")
        pas = [r for r in g if r['passed'] and r['placed']]
        cats = collections.Counter(pcat.get(i) for i in pas[0]['order'])
        print('   ', t, 'passing runs', len(pas), 'order size', collections.Counter(len(r['order']) for r in pas).most_common(2), dict(cats), ' '.join(line))
