"""List messages not in the interview template, with position relative to the first cart write."""
import sys, collections, re
sys.dont_write_bytecode = True
sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/v15wf/race-judge-verify/scripts")
from vload import load
from basic import CART, budgets, nmsg, first_cart

STD = re.compile(r"^(What|Which) .{0,200}(would you like|do you want|do you prefer|would you prefer).{0,120}\?\s*$", re.I)

race = int(sys.argv[1])
runs = load(race)
B = budgets(runs)
for agent in ('train', 'sasu_v8'):
    rs = sorted([r for r in runs if r['agent'] == agent], key=lambda r: (r['world'], r['task'], r['val']))
    pre_runs = collections.Counter(); post_runs = collections.Counter()
    print('=====', agent)
    for r in rs:
        fc = first_cart(r)
        for s in r['steps']:
            if s['msg'] is None:
                continue
            m = str(s['msg'])
            if STD.match(m.strip()):
                continue
            tag = 'PRE' if (fc is None or s['i'] < fc) else 'POST'
            (pre_runs if tag == 'PRE' else post_runs)[(r['task'], r['val'][:6])] += 1
            print(f"{tag} {r['world'][:6]} {r['task']} {r['val'][:6]} s{s['i']} fc={fc} n={nmsg(r)}/{B[r['world']]} pass={r['passed']} :: {m[:200]}  ->  {str(s['reply'])[:120]}")
    print(agent, 'runs with nonstd PRE msgs', len(pre_runs), 'msgs', sum(pre_runs.values()), '; POST runs', len(post_runs))
