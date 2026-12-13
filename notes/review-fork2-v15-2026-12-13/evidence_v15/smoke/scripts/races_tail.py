# Races 50-52, train and sasu_v8, world-agnostic: a 'message call' is a call in a step that carries shopper_message.
# (a) Messages after the run's last non-message, non-finishing call and at or before the finishing (last) call:
#     split by termination (declined / placed_order / other).
# (b) Grading of those runs.
import json, gzip, glob, collections, sys
H = '/work/_tensor/oro/harvest/'
RACES = {50: 'race50-2026-12-11/raw', 51: 'race51-2026-12-12/raw', 52: 'race52-2026-12-13/raw2'}
for rn, d in RACES.items():
    sel = json.load(open(H + d + '/race-selection.json'))['agents']
    for a in sel:
        if a['agent_name'] not in ('train', 'sasu_v8'):
            continue
        doc = json.load(gzip.open(f"{H}{d}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        res = collections.Counter(); ex = []
        for g in doc['body']['generated_results']:
            for it in g['items']['items']:
                eid = it['episode_result_id']
                p = glob.glob(f"{H}{d}/feedback/{eid[:2]}/{eid}.json.gz")
                if not p:
                    res['no feedback'] += 1
                    continue
                b = json.load(gzip.open(p[0]))['body']
                calls = []
                for st in b.get('interaction') or []:
                    cs = st.get('calls') or []
                    for j, c in enumerate(cs):
                        calls.append((st['step_index'], c['tool_name'], bool(st.get('shopper_message')) and j == len(cs) - 1, c.get('args') or {}))
                if not calls:
                    continue
                msg_tools = {c[1] for c in calls if c[2]}
                fin = len(calls) - 1
                last_act = max([i for i, c in enumerate(calls[:fin]) if c[1] not in msg_tools] or [-1])
                tail = [c for c in calls[last_act + 1:fin + 1] if c[1] in msg_tools]
                term = b.get('termination_code')
                res[(term, 'runs')] += 1
                if tail:
                    res[(term, 'runs with tail message')] += 1
                    res[(term, 'tail passed')] += bool(b.get('passed'))
                    ex.append((b['task_id'], term, b.get('failure_category'), bool(b.get('passed')), [' '.join(str(v) for v in c[3].values() if isinstance(v, str))[:90] for c in tail]))
        print(f'race {rn} {a["agent_name"]}:', {f'{k[0]}|{k[1]}' if isinstance(k, tuple) else k: v for k, v in sorted(res.items(), key=str)})
        for e in ex:
            if e[1] != 'placed_order':
                print('     ', e)
