"""Independent raw-data check of the 27 claimed late-declined passes (case list taken from the reviewer's output;
every fact below is re-read from the public harvest)."""
import sys, json, re, collections, pickle
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-7/tools')
import ep
CASES = []
for race in (49, 50, 51):
    ex = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/field_own{race}.pkl', 'rb'))
    for passed, lab, lab20, info in ex:
        if passed and lab == 'late: declined':
            t, agent, run, left, rl, items = info
            CASES.append((race, t, agent, run, left, rl, items))
BUY = {'finalizeOrder', 'finalize_order', 'finalizeNow', 'CheckoutNow', 'orderNow', 'BuySelection', 'buy', 'buyItem', 'OrderItem'}
ASK = {'say', 'message', 'userSay', 'shopperSay', 'UserAsk', 'MessageUser', 'sayBuyer', 'MessageBuyer', 'buyerMessage'}
def okbuy(o):
    s = json.dumps(o)
    return any(k in s for k in ('true',))
metas = {r: ep.meta(r) for r in (49, 50, 51)}
for race, t, agent, run, left, rl, items in CASES:
    rows = [r for r in metas[race] if r[-1]['task_id'] == t]
    steps = [r[-1]['steps'] for r in rows]
    mx = max(steps)
    at = sum(1 for s in steps if s == mx)
    at1 = sum(1 for s in steps if s >= mx - 1)
    mine = [r for r in rows if r[1] == agent and r[2] == run]
    if len(mine) != 1:
        print('?? no unique run', race, t, agent, run, len(mine)); continue
    r = mine[0]
    b = ep.body(race, r[5])
    buys = []
    replies = []
    for s in b['interaction']:
        for c in s['calls']:
            if c['tool_name'] in BUY:
                buys.append((s['step_index'], json.dumps(c['observation'])[:80]))
            if c['tool_name'] in ASK:
                replies.append((s['step_index'], json.dumps(c['args'])[:90], str((c['observation'] or {}).get('value') if isinstance(c['observation'], dict) else c['observation'])[:160]))
    last = buys[-1][0] if buys else None
    need = rl[0][1]; val = need.split(':', 1)[1].strip()
    hit = [x for x in replies if val.split()[0].lower()[:5] in x[2].lower()]
    print(f"{race} {t} {agent:<20} run{run} passed={r[-1]['passed']} steps={r[-1]['steps']} lastbuy@{last} MAXS={mx} (runs at max {at}, at max-1+ {at1} of {len(rows)}) reviewer_left={left} need='{need}' line={rl[0][0]}")
    for x in hit[:2]:
        print('      heard:', x[0], x[2][:150])
    if not hit:
        print('      heard: NONE matching', [x[2][:80] for x in replies][:4])
