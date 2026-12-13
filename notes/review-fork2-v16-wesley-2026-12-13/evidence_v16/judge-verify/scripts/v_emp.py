"""EMP: last cart write before the first finishing call empties the cart (empty-aware states), per agent, races 50-52."""
import sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/scripts')
import g1load as L, v_rc as RC
for race in (50, 51, 52):
    runs = L.load(race)
    per = collections.defaultdict(collections.Counter)
    for r in runs:
        seq, ends = RC.states(r['_raw'])
        emp = False
        if ends:
            before = [s for s in seq if (s[0], s[1]) < ends[0][:2]]
            emp = bool(before) and not before[-1][2] and any(s[2] for s in before)
        per[r['agent']]['EMP'] += emp
        per[r['agent']]['EMP & E-1'] += emp and r['term'] == 'no_final_order'
    f = sorted(per[a]['EMP'] for a in per if a not in ('train', 'sasu_v8'))
    print(f"== race {race}: train {dict(per['train'])} sasu_v8 {dict(per['sasu_v8'])} field EMP per agent {f}; field EMP&E-1 {sum(per[a]['EMP & E-1'] for a in per if a not in ('train','sasu_v8'))}")
