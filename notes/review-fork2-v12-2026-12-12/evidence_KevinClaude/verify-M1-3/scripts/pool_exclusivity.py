"""Claim A: in tasks whose no-subject pool is 'confused', do no-preference replies ever occur?
Per task: counts of generic confused / nopref / pacing replies (my classes; spread >= 5 tasks)."""
import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-3/scripts')
import vlib as V
for race in (49, 50, 51):
    runs, by, shp, sp = V.build(race)
    rows = []
    for t, g in by.items():
        c = collections.Counter(k for r in g for k, _, _ in r['cls'])
        rows.append((shp[t], c['confused'], c['nopref'], c['pacing'], c['confused?'], c['nopref?'], t))
    mixed = [x for x in rows if x[1] >= 3 and x[2] >= 3]
    print(f'== race {race}: tasks {len(rows)}; tasks with >=3 confused AND >=3 nopref replies: {len(mixed)}')
    for shape in ('one', 'several'):
        sub = [x for x in rows if x[0] == shape]
        conf_tasks = [x for x in sub if x[1] >= 3 and x[1] >= x[2]]
        np_tasks = [x for x in sub if not (x[1] >= 3 and x[1] >= x[2])]
        print(f'   {shape:7s}: confused-pool tasks {len(conf_tasks)} (their replies: confused {sum(x[1] for x in conf_tasks)}, '
              f'nopref {sum(x[2] for x in conf_tasks)}, nopref-like non-pool texts {sum(x[5] for x in conf_tasks)}); '
              f'nopref-pool tasks {len(np_tasks)} (confused {sum(x[1] for x in np_tasks)}, nopref {sum(x[2] for x in np_tasks)})')
        for x in conf_tasks:
            if x[2] or x[5]:
                print(f'      confused-pool task {x[6]} with nopref replies: confused {x[1]} nopref {x[2]} nopref? {x[5]}')
    for x in sorted(mixed):
        print('   mixed:', x)
