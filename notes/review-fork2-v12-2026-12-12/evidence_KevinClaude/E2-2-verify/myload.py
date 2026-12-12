"""Independent loader for race harvests (read-only). Returns list of episode dicts."""
import json, gzip, os, pickle, sys
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
def load(race):
    RAW = RAWS[race]
    sel = json.load(open(RAW + '/race-selection.json'))['agents']
    eps = []
    for a in sel:
        p = f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p):
            print('missing problems', race, a['agent_name'], file=sys.stderr); continue
        doc = json.load(gzip.open(p))['body']
        groups = doc.get('generated_results') or doc.get('validator_results') or []
        for run_i, g in enumerate(groups):
            ident = g.get('identity') or {}
            items = (g.get('items') or {}).get('items') or []
            for it in items:
                eid = it.get('episode_result_id')
                fp = f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                body = json.load(gzip.open(fp))['body'] if fp and os.path.exists(fp) else None
                eps.append(dict(race=race, agent=a['agent_name'], aid=a['agent_version_id'], run=run_i, val=ident.get('validator_hotkey'),
                                task=it.get('item_id'), verdict=it.get('verdict_status'), eid=eid, body=body))
    return eps
if __name__ == '__main__':
    race = int(sys.argv[1])
    eps = load(race)
    pickle.dump(eps, open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps{race}.pkl', 'wb'))
    print(race, len(eps), 'no body', sum(e['body'] is None for e in eps))
