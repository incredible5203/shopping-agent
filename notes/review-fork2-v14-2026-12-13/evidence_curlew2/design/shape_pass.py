"""Pass rate by task shape for chosen agents, with task-level sign counts against a reference agent.
Usage: python3 -I -B shape_pass.py RAW_DIR REF AGENT [AGENT ...]"""
import collections, math, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD

raw, ref, agents = sys.argv[1], sys.argv[2], sys.argv[3:]
runs = FD.load(raw)
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
shape = {}
for t, g in by.items():
    sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'

def sign_p(a, b):
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

for ag in [ref] + agents:
    for sh in ('one', 'several'):
        rs = [r for r in runs if r['agent'] == ag and shape[r['task']] == sh]
        dec = sum(1 for r in rs if not r['placed'])
        print(f"{ag:10s} {sh:8s} pass {sum(r['passed'] for r in rs)}/{len(rs)} = {sum(r['passed'] for r in rs)/max(len(rs),1):.1%}  declined {dec}")
for ag in agents:
    for sh in ('one', 'several', 'all'):
        more = fewer = 0
        for t, g in by.items():
            if sh != 'all' and shape[t] != sh:
                continue
            a = sum(r['passed'] for r in g if r['agent'] == ag)
            b = sum(r['passed'] for r in g if r['agent'] == ref)
            if not any(r['agent'] == ag for r in g) or not any(r['agent'] == ref for r in g):
                continue
            more += a > b
            fewer += a < b
        print(f"{ag} vs {ref} {sh}: tasks more {more} fewer {fewer} sign p={sign_p(more, fewer):.3f}")
