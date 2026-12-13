"""Distinct observation key shapes for cart/order/decline tools in a race. Read-only."""
import json, gzip, glob, sys, collections
raw = sys.argv[1]; tools = set(sys.argv[2].split(','))
sel = json.load(open(raw + '/race-selection.json'))['agents']
shapes = collections.Counter(); ex = {}
def shape(o):
    if isinstance(o, dict):
        return '{' + ','.join(f'{k}:{shape(v) if isinstance(v,(dict,)) else type(v).__name__}' for k, v in sorted(o.items())) + '}'
    return type(o).__name__
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            body = json.load(gzip.open(ps[0]))['body']
            for s in body['interaction']:
                for c in s.get('calls') or []:
                    if c.get('tool_name') in tools:
                        k = (c['tool_name'], shape(c.get('observation')))
                        shapes[k] += 1
                        ex.setdefault(k, json.dumps(c.get('observation'))[:250])
for k, v in shapes.most_common():
    print(v, k[0], k[1][:200]); print('      ', ex[k])
