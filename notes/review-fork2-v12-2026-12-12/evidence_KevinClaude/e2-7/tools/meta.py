"""Load per-episode metadata (no interactions) for races 49-51 from the public harvests. Writes meta{race}.pkl."""
import sys, os, json, gzip, pickle, collections
from concurrent.futures import ProcessPoolExecutor
H = '/work/_tensor/oro/harvest/'
RACES = {49: 'race49-2026-12-10', 50: 'race50-2026-12-11', 51: 'race51-2026-12-12'}
def agents(race):
    root = H + RACES[race] + '/raw/'
    sel = json.load(open(root + 'race-selection.json'))['agents']
    names = {a['agent_version_id']: a['agent_name'] for a in sel}
    out = []
    rid = os.listdir(root + 'race')[0]
    for aid in os.listdir(root + 'race/' + rid):
        p = root + 'race/' + rid + '/' + aid + '/problems.json.gz'
        body = json.load(gzip.open(p))['body']
        runs = body.get('generated_results') or []
        for ri, run in enumerate(runs):
            hot = run['identity']['validator_hotkey']
            for it in run['items']['items']:
                out.append((aid, names.get(aid, aid), ri, hot, it['item_id'], it['episode_result_id'], it.get('verdict_status'), it.get('step_count')))
    return root, out
def load(args):
    root, rec = args
    eid = rec[5]
    p = root + 'feedback/' + eid[:2] + '/' + eid + '.json.gz'
    if not os.path.exists(p):
        return rec + (None,)
    b = json.load(gzip.open(p))['body']
    inter = b.get('interaction') or []
    last = inter[-1] if inter else None
    lastcalls = [c['tool_name'] for c in (last or {}).get('calls') or []]
    nmsg = sum(1 for s in inter if s.get('shopper_message') or s.get('message'))
    return rec + ({'task_id': b['task_id'], 'passed': b['passed'], 'fc': b['failure_category'], 'tc': b['termination_code'], 'end': b.get('end_reason'), 'steps': b['step_count'], 'tools': b['tool_call_count'], 'nsteps': len(inter), 'lastcalls': lastcalls, 'issues': b.get('observable_issues')},)
if __name__ == '__main__':
    race = int(sys.argv[1])
    root, recs = agents(race)
    with ProcessPoolExecutor(12) as ex:
        res = list(ex.map(load, [(root, r) for r in recs], chunksize=20))
    pickle.dump(res, open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-7/meta{race}.pkl', 'wb'))
    print(race, len(res), sum(1 for r in res if r[-1] is None))
