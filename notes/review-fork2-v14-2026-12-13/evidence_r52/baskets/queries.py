"""Search queries (args) per run, for the given task(s), train / sasu_v8. Usage: queries.py runs52.pkl TASK..."""
import sys, os, json, gzip, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
D, runs, by, tasks = C.load(sys.argv[1])
RAW = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
for t in sys.argv[2:]:
    for r in by[t]:
        if r['agent'] not in ('train', 'sasu_v8'):
            continue
        b = json.load(gzip.open(glob.glob(f"{RAW}/feedback/{r['eid'][:2]}/{r['eid']}.json.gz")[0]))['body']
        qs = [(st['step_index'], c['tool_name'], json.dumps(c.get('args'))[:110]) for st in b['interaction'] for c in st['calls'] if c['tool_name'] in ('query_listings', 'sift_inventory', 'ItemsQuery', 'listings_query', 'shelf_narrow')]
        print(f"== {t} {r['agent']} {r['validator'][:6]} {'PASS' if r['passed'] else 'fail'}")
        for q in qs:
            print('   ', *q)
