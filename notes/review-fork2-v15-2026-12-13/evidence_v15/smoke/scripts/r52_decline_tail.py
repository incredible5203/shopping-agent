# Race 52: for declined runs (and runs ending without an order), messages after the last search/open/cart call and at or
# before the finishing call (the brief's 'end' stage: "just before ending without a purchase").
import json, collections
rows = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/r52_end_msgs.json'))
import gzip, glob
RAW = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
MSG = {'ask_shopper', 'BuyerSay', 'message'}
END = {'order_item', 'pass_request', 'TaskWrapUp', 'order_end'}
sel = json.load(open(RAW + '/race-selection.json'))['agents']
out = collections.defaultdict(list)
for a in sel:
    if a['agent_name'] not in ('train', 'sasu_v8'):
        continue
    doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            b = json.load(gzip.open(glob.glob(f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz")[0]))['body']
            if b.get('termination_code') == 'placed_order':
                continue
            calls = [(st['step_index'], c['tool_name'], c.get('args') or {}, st.get('shopper_message')) for st in b['interaction'] for c in st.get('calls') or []]
            ends = [i for i, c in enumerate(calls) if c[1] in END]
            fin = ends[-1] if ends else len(calls) - 1
            last_act = max([i for i, c in enumerate(calls[:fin]) if c[1] not in MSG and c[1] not in END] or [-1])
            tail = [c for c in calls[last_act + 1:fin + 1] if c[1] in MSG]
            out[a['agent_name']].append((b['task_id'], b['termination_code'], b.get('failure_category'), bool(b.get('passed')), len(calls), [(c[0], ' '.join(str(v) for v in c[2].values() if isinstance(v, str))[:120], str(c[3])[:60]) for c in tail]))
for ag, R in out.items():
    T = [r for r in R if r[5]]
    print(f'== {ag}: runs ending without an order {len(R)} (terminations {dict(collections.Counter(r[1] for r in R))}); with a message right before the finishing call: {len(T)}')
    print('   grading of runs ending without an order:', dict(collections.Counter((r[3], r[2]) for r in R)))
    for r in T:
        print('   ', r[0], r[1], r[2], r[3], r[5])
