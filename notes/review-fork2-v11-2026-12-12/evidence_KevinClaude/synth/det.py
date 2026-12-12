"""Spot check of F2 (race50-paired): first-message reply identical within agent across runs vs across agents."""
import pickle, collections, json, gzip, os
RAW = '/work/_tensor/oro/harvest/race50-2026-12-11/raw'
d = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/paired50/dialog.pkl','rb'))['dlg']
sel = json.load(open(RAW + '/race-selection.json'))['agents']
meta = {}
for a in sel:
    doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
    for run_i, g in enumerate(doc.get('generated_results') or []):
        v = g['identity']['validator_hotkey']
        for it in g['items']['items']:
            if it.get('episode_result_id'):
                meta[it['episode_result_id']] = (a['agent_name'], run_i, v[:6], it['item_id'])
by = collections.defaultdict(list)  # (task, first msg) -> [(agent, run, val, reply)]
for eid, rows in d.items():
    if not rows or eid not in meta: continue
    ag, run, val, task = meta[eid]
    by[(task, rows[0]['msg'].strip())].append((ag, run, val, rows[0]['reply'].strip()))
same_agent = [0,0]; cross = [0,0]; cross_sameval=[0,0]
for key, lst in by.items():
    for i in range(len(lst)):
        for j in range(i+1, len(lst)):
            a, b = lst[i], lst[j]
            eq = a[3] == b[3]
            if a[0] == b[0]:
                same_agent[0] += eq; same_agent[1] += 1
            else:
                cross[0] += eq; cross[1] += 1
                if a[2] == b[2]: cross_sameval[0] += eq; cross_sameval[1] += 1
print('same agent, other run: identical first reply', same_agent)
print('different agents:', cross, ' same validator:', cross_sameval)
