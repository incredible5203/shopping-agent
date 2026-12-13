"""E-3r as the analyst proposes: within the 8 steps before the first finishing call, counting the state at the window start
and reading empty writes, some listing leaves the cart and comes back. Per agent, races 50-52."""
import sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/scripts')
import g1load as L, v_rc as RC
for race in (50, 51, 52):
    runs = L.load(race)
    per = collections.Counter(); tr = []
    for r in runs:
        seq, ends = RC.states(r['_raw'])
        hit = False
        if ends:
            f = ends[0]
            pre = [s for s in seq if (s[0], s[1]) < f[:2] and s[0] < f[0] - 8]
            win = [s for s in seq if (s[0], s[1]) < f[:2] and s[0] >= f[0] - 8]
            st = ([pre[-1][2]] if pre else []) + [s[2] for s in win]
            for i in range(len(st)):
                for j in range(i + 1, len(st)):
                    gone = st[i] - st[j]
                    if gone and any(gone & st[k] for k in range(j + 1, len(st))):
                        hit = True
        per[r['agent']] += hit
        if hit and r['agent'] == 'train': tr.append((r['task'], r['validator']))
    f = sorted(per[a] for a in per if a not in ('train', 'sasu_v8'))
    print(f"== race {race}: E-3r train {per['train']} sasu_v8 {per['sasu_v8']} field {f} (median {f[len(f)//2]}, max {f[-1]})")
    print('   train runs', tr)
