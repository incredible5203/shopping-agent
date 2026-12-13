import gzip, json, glob, sys, collections
raw, needle = sys.argv[1], sys.argv[2].lower()
hits = collections.Counter(); ex = []
for f in glob.glob(raw + '/feedback/**/*.json.gz', recursive=True):
    try: d = json.load(gzip.open(f))
    except Exception: continue
    b = d.get('body') or {}
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            obs = json.dumps(c.get('observation') or c.get('result') or '')
            if needle in obs.lower():
                args = c.get('arguments') or c.get('args') or {}
                hits[(b.get('task_id'), b.get('passed'))] += 1
                if len(ex) < 6: ex.append((b.get('task_id'), json.dumps(args)[:200], obs[:200]))
print(hits.most_common(10))
for e in ex: print(e)
