"""End-time refusals: an order or decline call whose observation carries a 'refusal' list. Per agent: runs with one,
outcomes after it, what the agent did next. Usage: end_refusals.py RAW [AGENT ...]"""
import collections, glob, gzip, json, os, sys
raw = sys.argv[1]; agents = sys.argv[2:] or ['train', 'sasu_v8']
sel = json.load(open(raw + '/race-selection.json'))['agents']
print(f'== {os.path.basename(os.path.dirname(raw.rstrip("/")))}')
for a in sel:
    if a['agent_name'] not in agents:
        continue
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    c = collections.Counter(); after = collections.Counter()
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            b = json.load(gzip.open(ps[0]))['body']
            calls = [cc for s in b['interaction'] for cc in s.get('calls') or []]
            hits = [i for i, cc in enumerate(calls) if isinstance(cc.get('observation'), dict) and 'refusal' in cc['observation']]
            if not hits:
                continue
            c['runs with an end-time refusal'] += 1
            c[f"  outcome {b.get('termination_code')} / {b.get('failure_category') or 'correct'}"] += 1
            i = hits[0]
            kind = 'decline refused' if any(k in json.dumps(calls[i].get('args')) for k in ('no_order', 'Sorry', 'not buying', 'nothing')) or calls[i]['tool_name'] in ('pass_request',) else 'order refused'
            c[f'  first refusal: {kind}'] += 1
            nxt = [cc['tool_name'] for cc in calls[i + 1:]]
            after[f"{kind}: calls after {min(len(nxt), 9) if len(nxt) < 9 else '9+'}"] += 1
    print(f'-- {a["agent_name"]}')
    for k, v in sorted(c.items()):
        print(f'   {k:60s} {v}')
    for k, v in sorted(after.items()):
        print(f'      {k:57s} {v}')
