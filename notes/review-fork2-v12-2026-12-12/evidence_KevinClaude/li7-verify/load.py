# Independent loader: per run of the named agents, the agent's messages to the shopper (args text of the step that got
# a shopper reply, or of any call whose tool name looks like a message tool), shopper replies, step_count, outcome.
import gzip, json, glob, os, re, sys, pickle, collections
AG = {'train': None, 'sasu_v8': '06b18422-cab0-7988-8000-c61201e76116'}
TRAIN = {'r50': '06b1a93e-1129-7e5d-8000-8f587de472cd', 'r51': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'}
RAW = {'r49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
def load(race, agents):
    raw = RAW[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = []
    for a in sel:
        if a['agent_version_id'] not in agents:
            continue
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for group in doc['body'].get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                p = f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz"
                if not os.path.exists(p):
                    continue
                body = json.load(gzip.open(p))['body']
                msgs = []
                for step in body.get('interaction') or []:
                    if step.get('shopper_message'):
                        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        msgs.append((step.get('step_index'), text, str(step['shopper_message'])))
                out.append({'agent': agents[a['agent_version_id']], 'task': body['task_id'], 'validator': item['validator_hotkey'],
                            'passed': bool(body.get('passed')), 'steps': body.get('step_count'), 'term': body.get('termination_code'),
                            'msgs': msgs, 'interaction': body.get('interaction')})
    return out
if __name__ == '__main__':
    res = {}
    for race in ('r50', 'r51'):
        res[race] = load(race, {TRAIN[race]: 'train', AG['sasu_v8']: 'sasu_v8'})
        print(race, collections.Counter((r['agent'], r['validator'][:8]) for r in res[race]))
    pickle.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'runs.pkl'), 'wb'))
