"""Kept late cheaper swaps (left<13) for train and sasu_v8 per race, with pass/category; NBO counts per agent."""
import sys, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/scripts')
import g1load as L, v_rc as RC
for race in (50, 51, 52):
    runs = L.load(race)
    limit = collections.defaultdict(int)
    for r in runs: limit[r['task']] = max(limit[r['task']], r['steps'])
    nbo = collections.Counter(); passed = collections.Counter()
    print(f'== race {race}')
    for r in runs:
        nbo[r['agent']] += r['category'] == 'not_the_best_option'; passed[r['agent']] += r['passed']
        if r['agent'] not in ('train', 'sasu_v8'): continue
        pr = RC.prices(r['_raw'], race)
        sw, seq, ends = RC.swaps(r['_raw'], limit[r['task']], race, pr)
        kc = [s for s in sw if s['left'] < 13 and s['rel'] == 'cheaper' and not s['back']]
        if kc:
            print(f"   kept-cheaper {r['agent']:8s} {r['task']} {r['validator']} {r['world'][:8]} passed {r['passed']} cat {r['category']} " + '; '.join(f"step {s['step']} left {s['left']} {s['A']}->{s['B']} first {s['first']}" for s in kc))
    field = sorted(nbo[a] - nbo['sasu_v8'] for a in nbo if a not in ('train', 'sasu_v8'))
    print(f"   NBO train {nbo['train']} sasu_v8 {nbo['sasu_v8']} diff {nbo['train'] - nbo['sasu_v8']}; field minus sasu {field}; passes train {passed['train']} sasu {passed['sasu_v8']}")
