# Independent loader: raw harvest -> per-run records (agent, validator, task, passed, messages, replies, tool calls)
import json, gzip, os, sys, pickle, collections, glob
H = '/work/_tensor/oro/harvest'
RACES = {'r49': 'race49-2026-12-10', 'r50': 'race50-2026-12-11', 'r51': 'race51-2026-12-12'}
def load_race(name):
    root = f'{H}/{RACES[name]}/raw'
    sel = json.load(open(f'{root}/race-selection.json'))['agents']
    names = {a['agent_version_id']: a['agent_name'] for a in sel}
    runs = []
    for prob in glob.glob(f'{root}/race/*/*/problems.json.gz'):
        avid = prob.split('/')[-2]
        body = json.load(gzip.open(prob))['body']
        gen = body.get('generated_results') or []
        eps = []
        for g in gen:
            items = (g.get('items') or {}).get('items') or []
            for it in items:
                eps.append((it.get('validator_hotkey') or g['identity'].get('validator_hotkey'), it))
        if not eps:
            for p in body.get('problems', []):
                for vr in p.get('validator_results') or []:
                    eps.append((vr.get('validator_hotkey'), vr))
        for vh, it in eps:
            eid = it.get('episode_result_id')
            if not eid:
                continue
            f = f'{root}/feedback/{eid[:2]}/{eid}.json.gz'
            if not os.path.exists(f):
                continue
            b = json.load(gzip.open(f))['body']
            steps = []
            for st in b.get('interaction') or []:
                for c in st.get('calls') or []:
                    steps.append((st['step_index'], c.get('tool_name'), c.get('args'), c.get('observation'), st.get('message'), st.get('shopper_message')))
            runs.append({'agent': names.get(avid, avid), 'avid': avid, 'validator': vh, 'task': b['task_id'],
                         'passed': bool(b.get('passed')), 'term': b.get('termination_code'), 'fail': b.get('failure_category'),
                         'steps': steps, 'step_count': b.get('step_count')})
    return runs
if __name__ == '__main__':
    for name in sys.argv[1:]:
        runs = load_race(name)
        pickle.dump(runs, open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1/data/{name}.pkl', 'wb'))
        c = collections.Counter((r['agent'], r['validator'][:8] if r['validator'] else None) for r in runs)
        print(name, len(runs))
        for k, v in sorted(c.items()):
            print('  ', k, v)
