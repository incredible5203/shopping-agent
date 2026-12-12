"""Decline rescues the field replay leaves out: failed placed orders that an arm turns into a decline, on tasks where a
decline passed in the field (a run that ended without a purchase and passed). Usage: RACE VERSION [VERSION ...]"""
import collections, pickle, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD
race = sys.argv[1]
raw = {'49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw', '50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       '51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}[race]
runs = FD.load(raw)
decline_ok = collections.Counter(r['task'] for r in runs if r['passed'] and not r['placed'])
print(f'race {race}: tasks where a decline passed: {len(decline_ok)} ({sum(decline_ok.values())} passing declines)')
for ver in sys.argv[2:]:
    ex = pickle.load(open(f'/tmp/claude-0/s/593366673341/scratchpad/e2/e2-veto/field_own{race}_{ver}.pkl', 'rb'))
    for which, idx in (('inferred steps', 1), ('20 steps left', 2)):
        c = collections.Counter()
        for x in ex:
            passed, lab = x[0], x[idx]
            task = x[3][0]
            if not passed and lab and 'declined' in lab and 'bought' not in lab:
                c['failed order declined'] += 1
                c['... on a task where a decline passed (rescue)'] += task in decline_ok
        print(f'   {ver:6s} {which:15s} {dict(c)}')
