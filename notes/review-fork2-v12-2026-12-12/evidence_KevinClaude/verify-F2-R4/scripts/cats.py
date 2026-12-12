# Per-race, per-world category values from product records; cross-race overlap (exact, normalized, token-level).
import sys, collections, json, pickle, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/scripts')
from loader import *
CATKEY = {'w-0e005e1ce82b': 'category', 'w-823bc041ccd4': 'kind', 'w-9f10cef41426': 'area',
          'w-211220fc0605': 'category', 'w-9cae654f0769': 'category', 'w-fd20e8e53ab7': 'item_section',
          'w-4b2b46dc392f': 'category', 'w-6000c8c0d806': 'category', 'w-796213a6028e': 'category'}
out = {}
for race in (49, 50, 51):
    percat = collections.defaultdict(collections.Counter)
    for p in feedback_paths(race):
        b = json.load(gzip.open(p))['body']
        fam = b['family']
        key = CATKEY[fam]
        for st in b.get('interaction') or []:
            for c in st.get('calls') or []:
                for rec in product_records(c.get('observation')):
                    v = rec.get(key)
                    if isinstance(v, str) and v.strip():
                        percat[fam][v.strip()] += 1
    out[race] = {f: dict(c) for f, c in percat.items()}
pickle.dump(out, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/cats.pkl', 'wb'))
