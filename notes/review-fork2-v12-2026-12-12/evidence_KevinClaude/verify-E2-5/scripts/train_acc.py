"""For train v2's 180 race-51 runs: every event that touches a field-accepted line (independent of any replay)."""
import pickle, json, collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/scripts')
from trace import *
ACC, PASSED = pickle.load(open(BASE + 'acc_mine.pkl', 'rb'))
VAL = {'5CAQAgXx': 'Crucible', '5E2LP6En': 'tao.bot'}
cnt = collections.Counter()
for e in sorted(eps, key=lambda e: (e['val'], e['task'])):
    if e['agent'] != 'train': continue
    b = e['body']; t = b['task_id']; acc = ACC.get(t, set()); v = VAL[e['val'][:8]]
    rows = track(calls_of(b))
    buys = [r for r in rows if r['role'] == 'buy']
    cnt[(v, 'episodes')] += 1
    cnt[(v, 'executed checkout')] += int(b['termination_code'] == 'placed_order')
    cnt[(v, 'buy calls')] += len(buys)
    cnt[(v, 'passed')] += int(b['passed'])
    ever = set()
    for r in rows:
        ever |= {l for l in (r['before'] or {}) if l in acc}
        if r['after'] is not None: ever |= {l for l in r['after'] if l in acc}
        if r['role'] == 'cart' and r['after'] is not None:
            rem = [l for l in r['before'] if l not in r['after'] and l in acc]
            if rem:
                cnt[(v, 'cart call removing an accepted line')] += 1
                print(f"{v:8} {t} REMOVE step{r['step']} removed_acc={rem} before={list(r['before'])} after={list(r['after'])} passed={b['passed']} end={b['termination_code']}")
        if r['role'] == 'refuse':
            a = [l for l in r['before'] if l in acc]
            if a:
                cnt[(v, 'refuse with accepted line in cart')] += 1
                print(f"{v:8} {t} REFUSE step{r['step']} status={r['status']} acc_in_cart={a} cart={r['before']} passed={b['passed']} end={b['termination_code']} final={r is rows[-1]} refusal={r['refusal']}")
    if ever:
        cnt[(v, 'episodes where an accepted line was ever in cart')] += 1
        final = final_purchase(b, rows)
        bought_acc = [l for l in (final or {}) if l in acc]
        if not final or set(ever) - set(final):
            print(f"{v:8} {t} EVER-ACC={sorted(ever)} final={final} bought_acc={bought_acc} passed={b['passed']} end={b['termination_code']} steps={b['step_count']}")
for k in sorted(cnt): print(k, cnt[k])
