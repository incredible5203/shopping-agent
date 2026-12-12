"""Independent loader for race harvests (read-only)."""
import json, gzip, os, pickle, sys
BASE = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw/',
        50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw/',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw/'}
def names(race):
    d = json.load(open(BASE[race] + 'race-selection.json'))
    return {a['agent_version_id']: a['agent_name'] for a in d['agents'] if a['race_number'] == race}
def episodes(race, agents=None):
    base = BASE[race]
    rid = [x for x in os.listdir(base + 'race')][0]
    out = []
    nm = names(race)
    for ag in sorted(os.listdir(base + 'race/' + rid)):
        if agents and ag not in agents: continue
        p = json.load(gzip.open(base + f'race/{rid}/{ag}/problems.json.gz'))['body']
        res = p.get('generated_results') or []
        for r in res:
            val = r['identity']['validator_hotkey']
            items = r['items']['items']
            # deterministic run index by validator order
            for it in items:
                eid = it['episode_result_id']
                f = base + f'feedback/{eid[:2]}/{eid}.json.gz'
                body = json.load(gzip.open(f))['body'] if os.path.exists(f) else None
                out.append({'agent': ag, 'name': nm.get(ag, ag), 'val': val, 'task': it['item_id'], 'item': it, 'body': body})
        if not res:
            for prob in p['problems']:
                for vr in prob.get('validator_results') or []:
                    out.append({'agent': ag, 'name': nm.get(ag, ag), 'val': None, 'task': None, 'item': vr, 'body': None})
    return out
if __name__ == '__main__':
    race = int(sys.argv[1])
    eps = episodes(race)
    pickle.dump(eps, open(sys.argv[2], 'wb'))
    print(len(eps))
