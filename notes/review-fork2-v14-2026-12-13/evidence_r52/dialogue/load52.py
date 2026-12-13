"""Loader: per run, messages in order with replies, records opened (particulars), cart, outcome. Cached to pickle."""
import json, gzip, glob, re, sys, os, pickle, collections
PID = re.compile(r'p-[0-9a-f]{12}')

def cart_from(call):
    name = str(call.get('tool_name')); obs = call.get('observation'); args = call.get('args') or {}
    return None

def load(raw, cache=None):
    if cache and os.path.exists(cache):
        return pickle.load(open(cache, 'rb'))
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    for a in sel:
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        if not os.path.exists(p):
            continue
        doc = json.load(gzip.open(p))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                if not eid: continue
                ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not ps: continue
                b = json.load(gzip.open(ps[0]))['body']
                steps = []
                for s in b.get('interaction') or []:
                    calls = [{'tool': str(c.get('tool_name')), 'args': c.get('args') or {}, 'obs': c.get('observation')} for c in s.get('calls') or []]
                    steps.append({'calls': calls, 'shopper': s.get('shopper_message')})
                runs.append({'agent': a['agent_name'], 'task': b['task_id'], 'world': b.get('family') or it.get('family'),
                             'validator': it.get('validator_hotkey') or '', 'passed': bool(b.get('passed')),
                             'category': b.get('failure_category'), 'term': b.get('termination_code'),
                             'steps': steps, 'step_count': b.get('step_count'), 'eid': eid})
    if cache:
        pickle.dump(runs, open(cache, 'wb'))
    return runs

if __name__ == '__main__':
    runs = load(sys.argv[1], sys.argv[2])
    print(len(runs), collections.Counter(r['agent'] for r in runs).most_common(5))
