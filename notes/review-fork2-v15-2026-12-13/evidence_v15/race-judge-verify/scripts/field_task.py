"""All agents' messages on one task, with position relative to first cart write and final buy/end."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/v15wf/race-judge-verify/scripts")
from vload import load
from basic import first_cart, budgets, nmsg

race = int(sys.argv[1]); task = sys.argv[2]
runs = load(race)
B = budgets(runs)
for r in sorted([r for r in runs if r['task'] == task], key=lambda r: (r['agent'], r['val'])):
    fc = first_cart(r)
    print(f"## {r['agent']:20s} {r['val'][:6]} pass={r['passed']} steps={len(r['steps'])} msgs={nmsg(r)}/{B[r['world']]} fc={fc} last={r['steps'][-1]['calls'][0][0] if r['steps'] and r['steps'][-1]['calls'] else None}")
    for s in r['steps']:
        if s['msg'] is not None:
            tag = 'PRE' if (fc is None or s['i'] < fc) else 'POST'
            print(f"    s{s['i']} {tag} {str(s['msg'])[:150]}  ->  {str(s['reply'])[:90]}")
