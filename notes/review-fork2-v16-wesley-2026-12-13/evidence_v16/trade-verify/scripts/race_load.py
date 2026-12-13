import json, gzip, glob, os
RACES = {50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw',
         52: '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'}
def bodies(race, names=('train', 'sasu_v8')):
    raw = RACES[race]
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    for a in sel:
        if names and a['agent_name'] not in names: continue
        path = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(path): continue
        doc = json.load(gzip.open(path))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                if not eid: continue
                f = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                if not os.path.exists(f): continue
                yield a['agent_name'], it, json.load(gzip.open(f))['body']
