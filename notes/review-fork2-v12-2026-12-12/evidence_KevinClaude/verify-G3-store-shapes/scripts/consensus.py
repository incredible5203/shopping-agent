"""Orders with no passing reference: the order's quantity profile and line count against every other agent's orders on
the same task (pass or fail). Flags profiles no other agent placed, and profiles unlike the task's modal profile."""
import collections, pickle, sys
orders = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/orders.pkl', 'rb'))
by_task = collections.defaultdict(list)
for o in orders:
    by_task[(o['race'], o['task'])].append(o)
passing = {k for k, v in by_task.items() if any(x['passed'] for x in v)}
out = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list)
for o in orders:
    if o['group'] == 'field': continue
    key = (o['race'], o['task'])
    others = [x for x in by_task[key] if x['agent'] != o['agent']]
    ref = 'with_pass_ref' if any(x['passed'] and x is not o for x in by_task[key]) else 'no_pass_ref'
    c = out[(o['race'], o['group'], ref)]
    c['orders'] += 1
    if not others:
        c['no_other_orders'] += 1; continue
    qp = tuple(sorted(o['cart'].values()))
    profs = collections.Counter(tuple(sorted(x['cart'].values())) for x in others)
    mode, mn = profs.most_common(1)[0]
    share = profs[qp] / len(others)
    c['profile_equals_mode'] += (qp == mode)
    if profs[qp] == 0:
        c['PROFILE_NO_OTHER_AGENT'] += 1
        ex[o['group']].append((o['race'], o['task'], o['cat'], qp, mode, f'{mn}/{len(others)}', ref))
    elif qp != mode:
        c['profile_minority'] += 1
        if share < 0.2:
            c['PROFILE_SHARE_UNDER_20pct'] += 1
            ex[o['group']].append((o['race'], o['task'], o['cat'], qp, mode, f'{profs[qp]} vs mode {mn}/{len(others)}', ref))
    # total units
    tu = sum(o['cart'].values())
    tus = collections.Counter(sum(x['cart'].values()) for x in others)
    if tus[tu] == 0:
        c['TOTAL_UNITS_NO_OTHER_AGENT'] += 1
for k in sorted(out):
    print(k, dict(out[k]))
for g, v in ex.items():
    print('==', g, len(v))
    for x in v:
        print('   ', x)
