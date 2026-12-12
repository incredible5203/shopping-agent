import sys, collections, json
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/scripts')
from loader import *
race = int(sys.argv[1])
keyvals = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
for p in feedback_paths(race):
    b = json.load(gzip.open(p))['body']
    fam = b['family']
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            for rec in product_records(c.get('observation')):
                for k, v in rec.items():
                    if isinstance(v, (str, int, float, bool)) or v is None:
                        keyvals[fam][k][str(v)[:80]] += 1
for fam in sorted(keyvals):
    print('== race', race, fam)
    for k, cnt in sorted(keyvals[fam].items(), key=lambda kv: -sum(kv[1].values())):
        tot = sum(cnt.values())
        print('   %-28s occurrences %6d distinct %6d  top %s' % (k, tot, len(cnt), [x for x, _ in cnt.most_common(3)]))
