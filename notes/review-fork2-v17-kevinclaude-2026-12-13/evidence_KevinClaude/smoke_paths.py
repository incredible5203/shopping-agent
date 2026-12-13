"""v16 smoke against v17 smoke (run74/run76 replica, run75/run77 baskets): tasks whose verdict changed, and the
end-path, decline-path and silent_hold events in each run (the paths DF, V1c and SR touch). Also every v17 run in
which one of those events fired. Run: python3 -I -B smoke_paths.py <forks/fork_2/eval>"""
import glob, json, os, sys
E = sys.argv[1]
KINDS = {'cart_rebuilt', 'rebuilt_buy', 'decline_bought', 'decline_cart_judged', 'decline_filled', 'decline_fill_late',
         'decline_judged_fill', 'decline_proven_basket', 'filled_empty_cart', 'filled_line', 'forced_buy', 'forced_buy_held',
         'forced_refuse', 'proven_order', 'proven_order_held', 'proven_order_no_room', 'proven_order_refused',
         'silent_search', 'swap_refused', 'surplus_dropped', 'refusal_stands', 'decline_held'}


def verdicts(run):
    out = {}
    for l in open(os.path.join(E, run, 'episodes.jsonl')):
        e = json.loads(l)
        out[e['task']] = (e.get('verdict') or {}).get('category')
    return out


def events(run, task):
    for f in glob.glob(os.path.join(E, run, 'events', '*-' + task + '.json')):
        ev = json.load(open(f))
        return [(x['kind'], {k: v for k, v in x.items() if k in ('filled', 'lines', 'line', 'best', 'moved', 'picks', 'dropped', 'ok')})
                for x in ev if isinstance(x, dict) and x.get('kind') in KINDS]
    return None


for a, b in (('run74-f2v16-subject-replica', 'run76-f2v17-subject-replica'), ('run75-f2v16-basket4-subject', 'run77-f2v17-basket4-subject')):
    va, vb = verdicts(a), verdicts(b)
    print(f'== {a} -> {b}')
    for t in sorted(set(va) | set(vb)):
        if va.get(t) != vb.get(t):
            print(f'  CHANGED {t[:52]:52s} v16 {va.get(t)!s:20s} v17 {vb.get(t)!s:20s}')
            print(f'      v16 events {events(a, t)}')
            print(f'      v17 events {events(b, t)}')
    for t in sorted(vb):
        ev = events(b, t)
        if ev:
            print(f'  v17 path events {t[:52]:52s} {vb.get(t)!s:20s} {ev}')
