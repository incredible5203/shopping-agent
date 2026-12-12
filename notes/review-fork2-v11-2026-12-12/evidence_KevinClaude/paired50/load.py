"""Load race-50 episodes for all harvested agents into a cache (read-only on the harvest)."""
import json, gzip, glob, os, pickle, sys
RAW = '/work/_tensor/oro/harvest/race50-2026-12-11/raw'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'episodes50.pkl')

def load(raw=RAW):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    eps = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for run_i, g in enumerate(doc.get('generated_results') or []):
            ident = g['identity']
            for it in g['items']['items']:
                eid = it.get('episode_result_id')
                p = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                body = json.load(gzip.open(p))['body'] if p and os.path.exists(p) else None
                eps.append({'agent': a['agent_name'], 'aid': a['agent_version_id'], 'run': run_i,
                            'validator': ident['validator_hotkey'], 'run_score': ident['score'],
                            'task': it['item_id'], 'family': it['family'], 'verdict': it['verdict_status'],
                            'item_step_count': it['step_count'], 'eid': eid, 'body': body})
    return eps

if __name__ == '__main__':
    eps = load()
    pickle.dump(eps, open(OUT, 'wb'))
    print(len(eps), sum(e['body'] is None for e in eps))
