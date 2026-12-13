"""End-stage messages: in runs that ended without a purchase (termination 'declined'), messages not in the interview
form sent after the last property question and after the first cart write or within the last 5 steps; per agent.
These are what an end-stage reserve (v14: max(order, end)) would protect and v15/the source leave unreserved.
Usage: python3 -I -B end_msgs.py PKL"""
import sys, pickle, collections, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann
runs, by, budget = ann.annotate(pickle.load(open(sys.argv[1], 'rb')))
print('=====', os.path.basename(sys.argv[1]))
for a in ('train', 'sasu_v8', 'Curlew2', 'emerald', 'Pinnacle'):
    g = [r for r in runs if r['agent'] == a]
    dec = [r for r in g if r.get('term') == 'declined']
    em = []
    for r in dec:
        for i, m in enumerate(r['m']):
            if not ann.STRICT.match(m['text']) and (not m['pre'] or m['step'] >= (r['nsteps'] - 5)):
                em.append((r['task'], r['validator'], m['text'][:110], m['reply'][:60]))
    print(f"  {a:10s} declined runs {len(dec):3d}; end-stage non-interview messages {len(em)}; declined runs with all messages used {sum(r['n'] == r['budget'] for r in dec)}")
    for x in em:
        print('      ', x)
