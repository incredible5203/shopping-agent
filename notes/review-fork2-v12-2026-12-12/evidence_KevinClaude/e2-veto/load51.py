"""Load race-51 episodes (all harvested agents) into eps51.pkl, same shape as fork2-rca/rc3-data/load.py. Read-only on the harvest."""
import json, gzip, os, pickle, sys, collections
RAW = '/work/_tensor/oro/harvest/race51-2026-12-12/raw'
def load():
    sel = json.load(open(RAW + '/race-selection.json'))['agents']
    eps = []
    for a in sel:
        doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        groups = doc.get('generated_results') or doc.get('validator_results') or []
        for run_i, g in enumerate(groups):
            ident = g['identity']
            for it in g['items']['items']:
                eid = it.get('episode_result_id')
                p = f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                body = json.load(gzip.open(p))['body'] if p and os.path.exists(p) else None
                eps.append(dict(agent=a['agent_name'], aid=a['agent_version_id'], run=run_i, val=ident['validator_hotkey'],
                    run_score=ident['score'], task=it['item_id'], verdict=it['verdict_status'], eid=eid, body=body))
    return eps
if __name__ == '__main__':
    eps = load()
    pickle.dump(eps, open('eps51.pkl', 'wb'))
    c = collections.Counter((e['agent'], e['verdict']) for e in eps)
    print(len(eps), 'missing bodies', sum(e['body'] is None for e in eps))
    for k, v in sorted(c.items()): print(k, v)
