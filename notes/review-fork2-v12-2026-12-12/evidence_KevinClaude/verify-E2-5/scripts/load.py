"""Independent loader for race-51 public feedback (read-only). Writes a compact pickle of episodes."""
import json, gzip, os, pickle, sys, collections
RAW = '/work/_tensor/oro/harvest/race51-2026-12-12/raw'
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/eps.pkl'
def main():
    sel = json.load(open(RAW + '/race-selection.json'))['agents']
    eps = []
    miss = 0
    for a in sel:
        doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        groups = doc.get('generated_results') or []
        if not groups:
            print('no generated_results for', a['agent_name'], list(doc.keys()))
        for g in groups:
            ident = g['identity']
            for it in g['items']['items']:
                eid = it.get('episode_result_id')
                p = f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                body = json.load(gzip.open(p))['body'] if p and os.path.exists(p) else None
                if body is None: miss += 1
                eps.append(dict(agent=a['agent_name'], aid=a['agent_version_id'], val=ident['validator_hotkey'],
                                completed=ident.get('completed_at'), run_score=ident.get('score'),
                                task=it['item_id'], verdict=it['verdict_status'], steps_item=it.get('step_count'),
                                eid=eid, body=body))
    pickle.dump(eps, open(OUT, 'wb'))
    print('episodes', len(eps), 'missing bodies', miss)
    c = collections.Counter((e['agent'], e['val'][:8]) for e in eps)
    for k, v in sorted(c.items()): print(k, v)
main()
