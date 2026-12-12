"""Independent raw loader: per race, per run: agent, task, list of (agent message text, shopper reply).
Reads harvest problems.json.gz (generated_results or validator_results) and feedback episodes. No code from the harvest is run."""
import glob, gzip, json, pickle, sys, collections
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
        50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
def episodes(doc):
    body = doc.get('body') or {}
    out = []
    for key in ('generated_results', 'validator_results'):
        for group in body.get(key) or []:
            items = group.get('items')
            if isinstance(items, dict):
                items = items.get('items')
            for it in items or []:
                if isinstance(it, dict) and it.get('episode_result_id'):
                    out.append((key, it))
    return out
for race, raw in RAWS.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    runs = []
    srcs = collections.Counter()
    for a in sel:
        p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
        try:
            doc = json.load(gzip.open(p))
        except FileNotFoundError:
            continue
        seen = set()
        for key, it in episodes(doc):
            eid = it['episode_result_id']
            if eid in seen:
                continue
            seen.add(eid)
            srcs[key] += 1
            fs = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not fs:
                continue
            b = json.load(gzip.open(fs[0]))['body']
            pairs = []
            for s in b.get('interaction') or []:
                if s.get('shopper_message'):
                    txt = ' '.join(str(v) for c in s.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                    pairs.append((txt, str(s['shopper_message'])))
            runs.append({'agent': a['agent_name'], 'avid': a['agent_version_id'], 'task': b['task_id'], 'eid': eid,
                         'validator': it.get('validator_hotkey'), 'passed': bool(b.get('passed')),
                         'term': b.get('termination_code'), 'pairs': pairs})
    pickle.dump(runs, open(f'raw{race}.pkl', 'wb'))
    print(race, len(runs), 'runs', dict(srcs), len({r['task'] for r in runs}), 'tasks')
