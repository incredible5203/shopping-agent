"""Independent spot check: is the shopper's first reply fixed per agent across validator runs?"""
import json, gzip, os, collections
RAW = '/work/_tensor/oro/harvest/race50-2026-12-11/raw'
sel = json.load(open(RAW + '/race-selection.json'))['agents']

def steps(body):
    inter = body.get('interaction') or {}
    if isinstance(inter, dict):
        for k in ('steps', 'turns', 'events'):
            if k in inter: return inter[k]
    return inter if isinstance(inter, list) else []

def first_exchange(body):
    # find the first contact/message call and the reply that follows
    for s in steps(body):
        txt = json.dumps(s)
        if 'contact_customer' in txt or 'send_message' in txt or 'message_customer' in txt:
            return txt
    return None

rows = collections.defaultdict(dict)
sample_keys = None
for a in sel:
    doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
    for run_i, g in enumerate(doc.get('generated_results') or []):
        for it in g['items']['items']:
            eid = it.get('episode_result_id')
            p = f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
            if not p or not os.path.exists(p): continue
            body = json.load(gzip.open(p))['body']
            if sample_keys is None:
                sample_keys = list(body.keys()); st = steps(body)
                print('body keys', sample_keys); print('n steps', len(st)); print(json.dumps(st[:3])[:1500] if st else json.dumps(body.get('interaction'))[:1500])
            rows[(a['agent_name'], it['item_id'])][run_i] = body
print(len(rows))
