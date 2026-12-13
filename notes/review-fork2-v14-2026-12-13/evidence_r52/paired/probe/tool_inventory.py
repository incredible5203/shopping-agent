"""Tool names per world per race, with an example args/obs shape. Read-only."""
import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
names = collections.defaultdict(collections.Counter)
example = {}
for a in sel:
    p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    try:
        doc = json.load(gzip.open(p))
    except Exception:
        continue
    n = 0
    for g in (doc.get('body') or {}).get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            eid = it.get('episode_result_id')
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
            if not ps: continue
            n += 1
            if n > 12: break
            body = json.load(gzip.open(ps[0]))['body']
            for s in body.get('interaction') or []:
                for c in s.get('calls') or []:
                    k = (it.get('family'), c.get('tool_name'))
                    names[it.get('family')][c.get('tool_name')] += 1
                    if k not in example:
                        example[k] = (json.dumps(c.get('args'))[:160], json.dumps(c.get('observation'))[:260])
for fam, c in sorted(names.items(), key=lambda x: str(x[0])):
    print('==', fam)
    for t, n in c.most_common():
        print(f'   {t:28s} {n:5d}  args={example[(fam,t)][0]}')
        print(f'   {"":28s}        obs={example[(fam,t)][1]}')
