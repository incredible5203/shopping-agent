import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade-verify/scripts')
import race_load
for race in (50, 51, 52):
    by = collections.defaultdict(list)
    for who, it, b in race_load.bodies(race):
        seq = tuple((c.get('tool_name'), json.dumps(c.get('args'), sort_keys=True)) for st in b['interaction'] for c in st.get('calls') or [])
        by[(who, b['task_id'])].append(seq)
    for who in ('train', 'sasu_v8'):
        pairs = [v for (w, t), v in by.items() if w == who and len(v) == 2]
        same = sum(v[0] == v[1] for v in pairs)
        pref = []
        for a, b in pairs:
            k = 0
            while k < min(len(a), len(b)) and a[k] == b[k]: k += 1
            pref.append(k / max(len(a), len(b)))
        print(f'race {race} {who}: tasks with 2 runs {len(pairs)}, identical call sequences {same}, mean shared-prefix fraction {sum(pref)/len(pref):.2f}')
