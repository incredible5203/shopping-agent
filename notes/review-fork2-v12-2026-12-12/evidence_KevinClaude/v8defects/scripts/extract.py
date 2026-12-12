"""Compact per-episode extraction of races 49-51 public feedback into a pickle (read-only over harvests).

Usage: python3 -I extract.py OUT.pkl RAW_DIR [RAW_DIR ...]
"""
import collections, glob, gzip, json, pickle, re, sys

ID = re.compile(r'p-[0-9a-f]{12}')


def jl(x):
    try:
        return json.dumps(x)
    except Exception:
        return str(x)


def episodes(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        body = doc.get('body') or {}
        groups = body.get('generated_results') or body.get('validator_results') or []
        for gi, g in enumerate(groups):
            items = (g.get('items') or {}).get('items') or []
            for it in items:
                eid = it.get('episode_result_id')
                if not eid:
                    continue
                ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if ps:
                    yield a, gi, it, json.load(gzip.open(ps[0]))['body']


def unwrap(obs):
    """Error-wrapped observations look like {'nube': [notes], 'tatoza': {...}}: return (inner, notes, refusal)."""
    if not isinstance(obs, dict):
        return obs, [], None
    refusal = obs.get('refusal')
    inner = obs.get('observation', obs) if 'refusal' in obs else obs
    notes = []
    if isinstance(inner, dict) and len(inner) == 2:
        ks = list(inner.keys())
        lists = [k for k in ks if isinstance(inner[k], list) and all(isinstance(x, str) for x in inner[k])]
        dicts = [k for k in ks if isinstance(inner[k], dict)]
        if len(lists) == 1 and len(dicts) == 1:
            notes = inner[lists[0]]
            inner = inner[dicts[0]]
    if isinstance(refusal, list):
        notes = list(refusal)
    return inner, notes, refusal


def main():
    out = sys.argv[1]
    rows = []
    for raw in sys.argv[2:]:
        race = re.search(r'race(\d+)', raw).group(1)
        for a, gi, it, b in episodes(raw):
            steps = []
            for s in b.get('interaction') or []:
                for c in s.get('calls') or []:
                    obs = c.get('observation')
                    inner, notes, refusal = unwrap(obs)
                    steps.append({'i': s.get('step_index'), 'tool': c.get('tool_name'), 'args': c.get('args') or {},
                                  'obs': inner, 'notes': notes, 'refusal': refusal is not None,
                                  'err': c.get('error_code'), 'msg': s.get('message'), 'reply': s.get('shopper_message')})
            rows.append({'race': race, 'agent': a['agent_name'], 'version': a['agent_version_id'], 'group': gi,
                         'validator': it.get('validator_hotkey'), 'task': b.get('task_id'), 'passed': bool(b.get('passed')),
                         'cat': b.get('failure_category') or ('correct' if b.get('passed') else None),
                         'term': b.get('termination_code'), 'nsteps': b.get('step_count'), 'end': b.get('end_reason'),
                         'issues': b.get('observable_issues') or [], 'steps': steps})
    pickle.dump(rows, open(out, 'wb'))
    print('episodes', len(rows))


if __name__ == '__main__':
    main()
