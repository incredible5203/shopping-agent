import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Tasks whose shopper stated a requirement by reference to another listing (cross-reference phrasing), and each
agent's pass rate on them, and in runs that heard such a requirement.
Usage: python3 -I -B xref.py RUNS.pkl [...]"""
import collections, re
from common import *
X = re.compile(r"on the page of|partner to the value|the very same as what the listing|anything but the value for|the value for|whatever is on|compatible with", re.I)
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    tasks = {r['task'] for r in runs for m, rep in r['pairs'] if X.search(rep)}
    print('==', path, 'tasks with a cross-reference reply in some run:', len(tasks), collections.Counter(shape[t] for t in tasks))
    for a in AG:
        g = [r for r in runs if r['agent'] == a and r['task'] in tasks]
        h = [r for r in g if any(X.search(rep) for m, rep in r['pairs'])]
        print(f'  {a:8s} runs on those tasks {len(g)} passed {sum(r["passed"] for r in g)}; runs that heard one {len(h)} passed {sum(r["passed"] for r in h)}, declined {sum(not r["placed"] for r in h)}, categories {collections.Counter(r["category"] for r in h).most_common()}')
    f = [r for r in runs if r['task'] in tasks]
    print(f'  field: runs {len(f)} passed {sum(r["passed"] for r in f)} ({sum(r["passed"] for r in f) / len(f):.0%})')
