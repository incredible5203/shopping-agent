"""Local smokes: endgame trace kinds per run, episodes that ended at the step limit without an order, and the
fork-only endgame events. Read-only over forks/fork_2/eval/run*/events. Usage: python3 -I -B smoke_endgame.py"""
import json, glob, os, collections, re
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
KINDS = ['decline_proven_basket', 'decline_bought', 'proven_order', 'proven_order_no_room', 'proven_order_held', 'proven_order_unmatched',
         'proven_order_refused', 'cart_rebuilt', 'rebuilt_buy', 'surplus_dropped', 'late_decline_held', 'review_unproven', 'review_bought',
         'refusal_stands', 'forced_buy_held', 'forced_buy', 'forced_refuse', 'decline_filled', 'decline_fill_late', 'decline_held', 'late_unproven',
         'pick_swap', 'silent_search', 'judged_fill', 'bare_buy', 'bare_refuse', 'audit_fit_dropped']
tot = collections.defaultdict(collections.Counter)
cap_runs = []
for d in sorted(glob.glob(EV + '/run*')):
    run = os.path.basename(d)
    m = re.match(r'run(\d+)', run)
    if not m or int(m.group(1)) < 53:
        continue
    for f in sorted(glob.glob(d + '/events/*.json')):
        try:
            ev = json.load(open(f))
        except Exception:
            continue
        brief = next((e['brief'] for e in ev if e.get('kind') == 'brief'), {}) or {}
        end = next((e for e in ev if e.get('kind') == 'end'), None)
        c = tot[run]
        c['episodes'] += 1
        for e in ev:
            if e.get('kind') in KINDS:
                c[e['kind']] += 1
        lim = brief.get('steps')
        if end and lim and end.get('steps') is not None and end['steps'] >= lim:
            c['at_step_limit'] += 1
            cap_runs.append((run, os.path.basename(f), end.get('steps'), lim, end.get('finished'), [e['kind'] for e in ev if e.get('kind') in KINDS][-6:]))
        if end and not end.get('finished'):
            c['not_finished'] += 1
cols = ['episodes', 'at_step_limit', 'not_finished'] + KINDS
print('run', *[k[:14] for k in cols])
for run, c in tot.items():
    print(run[:36], *[c[k] for k in cols])
print('\nepisodes at the step limit:')
for x in cap_runs:
    print(' ', x)
