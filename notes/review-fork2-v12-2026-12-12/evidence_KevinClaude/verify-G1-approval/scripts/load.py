"""Independent loader for races 49-51 public feedback (read-only). Writes a compact pickle.
For every episode: race, agent id/name, validator, task, passed, category, termination, steps.
Steps keep tool name, args, the agent message, the shopper reply, and the observation for non-search/view tools."""
import gzip, json, os, pickle, sys
from concurrent.futures import ProcessPoolExecutor

H = '/work/_tensor/oro/harvest'
RACES = {'49': 'race49-2026-12-10', '50': 'race50-2026-12-11', '51': 'race51-2026-12-12'}


def episodes_of(race):
    raw = os.path.join(H, RACES[race], 'raw')
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))
    names = {a['agent_version_id']: a['agent_name'] for a in sel['agents']}
    out = []
    rdir = os.path.join(raw, 'race')
    for rid in os.listdir(rdir):
        for av in os.listdir(os.path.join(rdir, rid)):
            p = os.path.join(rdir, rid, av, 'problems.json.gz')
            if not os.path.exists(p):
                continue
            b = json.load(gzip.open(p))['body']
            for g in b.get('generated_results') or []:
                hk = g['identity'].get('validator_hotkey')
                for it in g['items']['items']:
                    out.append((race, av, names.get(av, '?'), hk, it['item_id'], it['episode_result_id'], it.get('verdict_status')))
            for pr in b.get('problems') or []:
                for vr in pr.get('validator_results') or []:
                    out.append((race, av, names.get(av, '?'), vr.get('validator_hotkey'), vr.get('item_id') or pr.get('problem_id'), vr.get('episode_result_id'), vr.get('verdict_status')))
    return out


def read_one(args):
    race, av, name, hk, item, eid, verdict = args
    raw = os.path.join(H, RACES[race], 'raw')
    f = os.path.join(raw, 'feedback', eid[:2], eid + '.json.gz')
    if not os.path.exists(f):
        return {'race': race, 'av': av, 'agent': name, 'validator': hk, 'task': item, 'eid': eid, 'missing': True}
    b = json.load(gzip.open(f))['body']
    steps = []
    for st in b.get('interaction') or []:
        msg = st.get('message')
        rep = st.get('shopper_message')
        for c in st.get('calls') or []:
            o = c.get('observation')
            js = json.dumps(o)
            if len(js) > 4000:
                o = {'_big': True, '_keys': list(o) if isinstance(o, dict) else type(o).__name__, '_len': len(js)}
            steps.append({'i': st.get('step_index'), 'tool': c.get('tool_name'), 'args': c.get('args'),
                          'msg': msg, 'reply': rep, 'obs': o})
    return {'race': race, 'av': av, 'agent': name, 'validator': hk, 'task': b.get('task_id'), 'item': item, 'eid': eid,
            'passed': b.get('passed'), 'cat': b.get('failure_category'), 'term': b.get('termination_code'),
            'end': b.get('end_reason'), 'outcome': b.get('outcome'), 'nsteps': b.get('step_count'), 'query': b.get('query'),
            'issues': b.get('observable_issues'), 'verdict': verdict, 'steps': steps}


if __name__ == '__main__':
    allep = []
    for r in RACES:
        allep += episodes_of(r)
    print('episode refs', len(allep), file=sys.stderr)
    with ProcessPoolExecutor(16) as ex:
        eps = list(ex.map(read_one, allep, chunksize=32))
    pickle.dump(eps, open(sys.argv[1], 'wb'), protocol=5)
    print('done', len(eps), sum(1 for e in eps if e.get('missing')), file=sys.stderr)
