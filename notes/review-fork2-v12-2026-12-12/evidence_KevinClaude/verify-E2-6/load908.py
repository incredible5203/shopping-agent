"""Independent loader: race 51, task t-908d998fcc, all agents. Read-only on the harvest."""
import json, gzip, os, pickle, sys
RAW = '/work/_tensor/oro/harvest/race51-2026-12-12/raw'
T = 't-908d998fcc'
sel = json.load(open(RAW + '/race-selection.json'))['agents']
out = []
for a in sel:
    p = f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(p):
        continue
    doc = json.load(gzip.open(p))['body']
    groups = doc.get('generated_results') or doc.get('validator_results') or []
    for gi, g in enumerate(groups):
        ident = g.get('identity', {})
        for it in g['items']['items']:
            if it.get('item_id') != T:
                continue
            eid = it.get('episode_result_id')
            fp = f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
            body = json.load(gzip.open(fp))['body'] if fp and os.path.exists(fp) else None
            out.append(dict(agent=a['agent_name'], group=gi, val=ident.get('validator_hotkey'), ident={k: v for k, v in ident.items() if k != 'validator_hotkey'}, item=it, eid=eid, body=body))
pickle.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eps908.pkl'), 'wb'))
for e in out:
    b = e['body'] or {}
    print(e['agent'], e['group'], (e['val'] or '')[:8], e['item'].get('verdict_status'), 'passed', b.get('passed'), b.get('failure_category'), b.get('termination_code'), 'steps', b.get('step_count'))
