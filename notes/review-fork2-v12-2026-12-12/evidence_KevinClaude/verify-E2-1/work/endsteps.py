import json, gzip, glob, collections, sys
RAW = sys.argv[1]; ROWS = sys.argv[2]
sel = json.load(open(RAW + '/race-selection.json'))['agents']
rows = [json.loads(l) for l in open(ROWS)]
want = {(r['agent'], r['task'], r['validator']) for r in rows if r['stage'] == 'ending' and r['agent'] in ('train', 'sasu_v8')}
ids = {x['agent_name']: x for x in sel}
out = []
for name in ('train', 'sasu_v8'):
    a = ids[name]
    doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for group in (doc.get('body') or {}).get('generated_results') or []:
        for item in (group.get('items') or {}).get('items') or []:
            key = (name, None, item['validator_hotkey'][:8])
            p = glob.glob(f"{RAW}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
            if not p: continue
            b = json.load(gzip.open(p[0]))['body']
            if (name, b['task_id'], item['validator_hotkey'][:8]) in want:
                msgs = sum(1 for s in b.get('interaction') or [] if s.get('shopper_message'))
                out.append((name, item['validator_hotkey'][:8], b['task_id'], b['termination_code'], b['step_count'], msgs))
for o in sorted(out): print(o)
