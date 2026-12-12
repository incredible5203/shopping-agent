"""Independent loader over raw race harvests (read-only). Writes a compact pickle of message-level and tool-level data.
Usage: python3 -I load.py OUT.pkl"""
import glob, gzip, json, pickle, sys, collections

RACES = {'49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
         '50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
         '51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}


def main():
    out = sys.argv[1]
    rows = []
    for race, raw in RACES.items():
        sel = json.load(open(raw + '/race-selection.json'))['agents']
        for a in sel:
            p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
            try:
                doc = json.load(gzip.open(p))
            except FileNotFoundError:
                print('missing', p); continue
            body = doc.get('body') or {}
            groups = body.get('generated_results') or body.get('validator_results') or []
            for gi, g in enumerate(groups):
                items = (g.get('items') or {}).get('items') or []
                for it in items:
                    eid = it.get('episode_result_id')
                    if not eid:
                        continue
                    fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                    try:
                        b = json.load(gzip.open(fp))['body']
                    except FileNotFoundError:
                        continue
                    steps = []
                    for s in b.get('interaction') or []:
                        calls = s.get('calls') or []
                        for c in calls:
                            obs = c.get('observation')
                            steps.append({'i': s.get('step_index'), 'tool': c.get('tool_name'),
                                          'args': c.get('args'), 'obs': json.dumps(obs)[:3000] if obs is not None else None,
                                          'err': c.get('error_code'),
                                          'msg': s.get('message'), 'reply': s.get('shopper_message')})
                        if not calls:
                            steps.append({'i': s.get('step_index'), 'tool': None, 'args': None, 'obs': None, 'err': None,
                                          'msg': s.get('message'), 'reply': s.get('shopper_message')})
                    rows.append({'race': race, 'agent': a['agent_name'], 'version': a['agent_version_id'], 'group': gi,
                                 'validator': it.get('validator_hotkey'), 'eid': eid, 'task': b.get('task_id'),
                                 'passed': bool(b.get('passed')), 'cat': b.get('failure_category'),
                                 'term': b.get('termination_code'), 'end': b.get('end_reason'), 'steps': steps})
    pickle.dump(rows, open(out, 'wb'))
    c = collections.Counter((r['race'], r['agent'] == 'train') for r in rows)
    print('episodes', len(rows), sorted(c.items()))


if __name__ == '__main__':
    main()
