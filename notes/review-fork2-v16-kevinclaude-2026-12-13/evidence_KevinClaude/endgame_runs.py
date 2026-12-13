"""List, run by run, which train and sasu_v8 runs count under E-1, E-2 and E-3 (the builder's definitions).
Imports the builder's frozen tool read-only. Run: python3 -I endgame_runs.py <tools dir> <raw dir>"""
import sys
sys.path.insert(0, sys.argv[1])
import g1_race_measures as g
runs = g.load(sys.argv[2])
by = g.annotate(runs)
for who in ('train', 'sasu_v8'):
    for r in sorted((r for r in runs if r['agent'] == who), key=lambda r: (r['task'], r['validator'])):
        e1, e2, e3 = g.endgame(r)
        if e1 or e2 or e3:
            first = r['ends'][0] if r['ends'] else None
            print(who, r['task'], r['validator'][:5], 'E-1' if e1 else '   ', 'E-2' if e2 else '   ', 'E-3' if e3 else '   ',
                  'term', r['term'], 'passed', r['passed'], 'limit', r['limit'], 'first finish step', first[0] if first else None)
