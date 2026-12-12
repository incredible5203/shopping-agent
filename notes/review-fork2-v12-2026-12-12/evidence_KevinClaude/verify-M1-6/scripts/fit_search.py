"""Several-item tasks where independent agents search by a compatibility code (series/model code seen on a listing of
the same run), a sign the request asks one item to fit another. Also orders where a part's bracket code carries the
series of a device in the same order."""
import pickle, collections, re
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
CODE = re.compile(r'\b([A-Z]{2,4}-?\d{1,4}(?:x{1,3})?)\b')
SERIES = re.compile(r'(?:Fits part series|Fits:|Goes with|Compatible with:?\s*(?:every)?)\s+([A-Z]{2,4}-?\d{1,5}(?:x{1,3})?)', re.I)
BRACKET = re.compile(r'\[([A-Z]{2,3}\d)-\d{3,6}\]|\(part ([A-Z]{2,3}\d)\d*\)')
for race in (49, 50, 51):
    eps = pickle.load(open(f'{C}/eps{race}.pkl', 'rb'))
    per_task, texts = pickle.load(open(f'{C}/labels{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for e in eps:
        by[e['task']].append(e)
    code_agents = collections.defaultdict(set); orders_match = collections.Counter(); match_tasks = set()
    sev = 0
    for t, g in by.items():
        sizes = collections.Counter(len(e['order']) for e in g if e['term'] == 'placed_order' and e['order'])
        if not sizes or sizes.most_common(1)[0][0] < 2:
            continue
        sev += 1
        for e in g:
            for s in e['searches']:
                if CODE.search(s) and re.search(r'[A-Z]{2,4}-?\d', s):
                    code_agents[t].add(e['agent'])
            if e['term'] == 'placed_order' and len(e['order']) >= 2:
                blob = {p: ' '.join(texts.get(p, {}).values()) for p in e['order']}
                ser = {p: {x.upper().rstrip('X') for x in SERIES.findall(b)} for p, b in blob.items()}
                br = {p: {(a or b2).upper() for a, b2 in BRACKET.findall(b)} for p, b in blob.items()}
                ok = any(s and any(c.startswith(s.replace('-', '')) or s.startswith(c) for c in br[q]) for d in e['order'] for q in e['order'] if d != q for s in ser[d])
                orders_match[(e['passed'], ok)] += 1
                if ok:
                    match_tasks.add(t)
    many = [t for t, a in code_agents.items() if len(a) >= 3]
    print(f'== race {race}: several-item tasks {sev}; tasks where >= 3 agents searched by a code: {len(many)}; '
          f'orders with a series-matched device-part pair: passed {orders_match[(True, True)]}/{orders_match[(True, True)] + orders_match[(True, False)]}, '
          f'failed {orders_match[(False, True)]}/{orders_match[(False, True)] + orders_match[(False, False)]}; tasks with such orders {len(match_tasks)}')
