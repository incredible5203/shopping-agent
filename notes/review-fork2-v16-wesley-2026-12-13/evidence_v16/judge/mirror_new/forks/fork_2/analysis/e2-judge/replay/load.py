"""Load one race's harvested episodes into eps<RACE>.pkl in the working directory (the shape the replay expects).
Read-only on the harvest. Usage (run in the working directory): python3 -I load.py RACE RAW_DIR"""
import collections, gzip, json, os, pickle, sys
race, raw = int(sys.argv[1]), sys.argv[2]
sel = json.load(open(raw + '/race-selection.json'))['agents']
eps = []
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
    for run_i, g in enumerate(doc.get('generated_results') or doc.get('validator_results') or []):
        ident = g['identity']
        for it in g['items']['items']:
            eid = it.get('episode_result_id')
            p = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
            body = json.load(gzip.open(p))['body'] if p and os.path.exists(p) else None
            eps.append(dict(agent=a['agent_name'], aid=a['agent_version_id'], run=run_i, val=ident['validator_hotkey'],
                            run_score=ident['score'], task=it['item_id'], verdict=it['verdict_status'], eid=eid, body=body))
pickle.dump(eps, open(f'eps{race}.pkl', 'wb'))
print(race, len(eps), 'missing bodies', sum(e['body'] is None for e in eps))
