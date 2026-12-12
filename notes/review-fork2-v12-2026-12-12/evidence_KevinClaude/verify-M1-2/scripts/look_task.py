import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import lib
race = int(sys.argv[1]); task = sys.argv[2]; nmax = int(sys.argv[3]) if len(sys.argv) > 3 else 30
runs = lib.load(race)
gen, fam, cnt, tasks = lib.pools(runs)
g = [r for r in runs if r['task'] == task]
print(task, 'family', g[0]['family'], 'runs', len(g), 'passed', sum(r['passed'] for r in g))
c = collections.Counter()
i = 0
for r in g:
    for _, m, rep in r['pairs']:
        cl = lib.rclass(rep, gen)
        c[(lib.width(m) >= 2, cl)] += 1
        if i < nmax:
            print(f'  {r["agent"][:10]:10s} w={lib.width(m)} [{cl:8s}] {str(m)[:110]} || {str(rep)[:110]}')
            i += 1
print(dict(c))
