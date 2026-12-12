"""Independent loader for race harvests (own code; does not import the analysis tools).
Per run: agent, task, validator, passed, term, msgs [(agent_text, reply)], cart views, cart-mutating calls."""
import json, gzip, os, sys, pickle, re, collections
PID = re.compile(r'\bp-[0-9a-f]{12}\b')

QTY = re.compile(r'count|qty|quant|pieces|units|item_amount|amount_total|number|how_many|howmany', re.I)
def cart_view_lines(obs):
    """Cart view: an observation (of a no-argument call) holding a list of dicts each with a p-id.
    A line counts unless a quantity-like int field is 0."""
    if not isinstance(obs, dict):
        return None
    for k, v in obs.items():
        if isinstance(v, list) and all(isinstance(x, dict) for x in v):
            if not v:
                return {}
            ids = {}
            for x in v:
                pid = [vv for vv in x.values() if isinstance(vv, str) and PID.fullmatch(vv)]
                if not pid:
                    return None
                q = [vv for kk, vv in x.items() if isinstance(vv, int) and not isinstance(vv, bool) and QTY.search(kk)]
                ids[pid[0]] = ids.get(pid[0], 0) + (q[0] if q else 1)
            return ids
    return None

def load(raw):
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    runs = []
    for a in sel:
        doc = json.load(gzip.open(os.path.join(raw, 'race', a['race_id'], a['agent_version_id'], 'problems.json.gz')))
        for grp in doc['body'].get('generated_results') or []:
            for it in (grp.get('items') or {}).get('items') or []:
                eid = it['episode_result_id']
                fp = os.path.join(raw, 'feedback', eid[:2], eid + '.json.gz')
                if not os.path.exists(fp):
                    runs.append({'agent': a['agent_name'], 'task': it['item_id'], 'validator': it['validator_hotkey'], 'missing': True,
                                 'verdict': it.get('verdict_status')})
                    continue
                b = json.load(gzip.open(fp))['body']
                msgs, views, muts = [], [], []
                for st in b.get('interaction') or []:
                    for c in st.get('calls') or []:
                        args = c.get('args') or {}
                        obs = c.get('observation')
                        if not args:
                            v = cart_view_lines(obs)
                            if v is not None:
                                views.append((st['step_index'], v))
                        aj = json.dumps(args)
                        if PID.search(aj) and isinstance(obs, dict) and any(x is True for x in obs.values()) and not PID.search(json.dumps(obs)):
                            muts.append((st['step_index'], c['tool_name'], args))
                    if st.get('shopper_message') is not None:
                        msgs.append((str(st.get('message')), str(st['shopper_message'])))
                runs.append({'agent': a['agent_name'], 'task': b['task_id'], 'validator': it['validator_hotkey'],
                             'passed': bool(b.get('passed')), 'verdict': it.get('verdict_status'), 'term': b.get('termination_code'),
                             'fail': b.get('failure_category'), 'steps': b.get('step_count'), 'msgs': msgs, 'views': views, 'muts': muts,
                             'missing': False})
    return runs

if __name__ == '__main__':
    raw, out = sys.argv[1], sys.argv[2]
    runs = load(raw)
    pickle.dump(runs, open(out, 'wb'))
    c = collections.Counter((r['agent']) for r in runs)
    print(len(runs), 'runs;', sum(r['missing'] for r in runs), 'missing feedback;', len(c), 'agents')
