"""Own loader: raw harvest -> episodes list (race, agent name, run index, task, body). Read-only."""
import json, gzip, os, glob, pickle, sys
ROOT = {50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw'}
def names(race):
    s = json.load(open(ROOT[race] + '/race-selection.json'))
    return {a['agent_version_id']: a['agent_name'] for a in s['agents']}
def episodes(race):
    nm = names(race); out = []; miss = 0
    for p in sorted(glob.glob(ROOT[race] + '/race/*/*/problems.json.gz')):
        aid = p.split('/')[-2]
        b = json.load(gzip.open(p))['body']
        runs = b.get('generated_results') or b.get('validator_results') or []
        for ri, r in enumerate(runs):
            items = (r.get('items') or {}).get('items') or []
            for it in items:
                eid = it.get('episode_result_id')
                f = '%s/feedback/%s/%s.json.gz' % (ROOT[race], eid[:2], eid) if eid else None
                body = json.load(gzip.open(f))['body'] if f and os.path.exists(f) else None
                if body is None: miss += 1
                out.append({'race': race, 'aid': aid, 'agent': nm.get(aid, aid), 'run': ri, 'task': it['item_id'], 'eid': eid,
                            'verdict': it.get('verdict_status'), 'body': body})
    return out, miss
if __name__ == '__main__':
    for race in (49, 50):
        eps, miss = episodes(race)
        print(race, 'episodes', len(eps), 'missing feedback', miss)
        pickle.dump(eps, open('eps%d.pkl' % race, 'wb'))
