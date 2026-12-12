"""My own loader (read-only on the harvest). Returns episode dicts for selected agents/tasks."""
import json, gzip, os, collections
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
def index(race):
    RAW = RAWS[race]
    sel = json.load(open(RAW + '/race-selection.json'))['agents']
    out = []
    for a in sel:
        doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        groups = doc.get('generated_results') or doc.get('validator_results') or []
        for run_i, g in enumerate(groups):
            for it in g['items']['items']:
                out.append(dict(agent=a['agent_name'], run=run_i, val=g['identity'].get('validator_hotkey'), task=it['item_id'],
                                verdict=it.get('verdict_status'), eid=it.get('episode_result_id')))
    return out
def body(race, eid):
    p = f"{RAWS[race]}/feedback/{eid[:2]}/{eid}.json.gz"
    return json.load(gzip.open(p))['body'] if eid and os.path.exists(p) else None
