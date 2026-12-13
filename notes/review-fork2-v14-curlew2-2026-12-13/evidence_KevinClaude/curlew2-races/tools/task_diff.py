"""List tasks where Curlew2 and another agent differ in passes, with each run's category, held-back heard, and order."""
import sys, collections, json
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import lib
race, other = sys.argv[1], sys.argv[2]
runs, by_task, task, pool, pw = lib.prep(race)
for r in runs: r['who'] = lib.who(race, r)
def desc(r):
    qs=[e for e in r['msgs'] if e['props']]
    return (f"{'PASS' if r['passed'] else r['cat'][:14]:14s} {r['term'][:7]} heard={sorted(r['heard'] & task[r['task']]['held'])} "
            f"q={[len(e['props']) for e in qs]} cls={[e['rclass'][:4] for e in r['msgs']]} ord={len(r['order'])}L acc={bool({i for i,q in r['order']} & task[r['task']]['accepted'])} "
            f"srch={sum(e['role']=='search' for e in r['ev'])} open={len(r['opened'])} steps={r['steps']}")
for t, g in sorted(by_task.items()):
    C=[r for r in g if r['who']=='C']; O=[r for r in g if r['who']==other]
    if not C or not O: continue
    pc=sum(r['passed'] for r in C)/len(C); po=sum(r['passed'] for r in O)/len(O)
    if pc==po: continue
    T=task[t]
    print(f"== {t} {T['shape']} items={T['items']} world={T['world'][-4:]} held={sorted(T['held'])} C {pc:.1f} vs {other} {po:.1f}  field pass {sum(r['passed'] for r in g)}/{len(g)}")
    for r in C: print('   C', desc(r))
    for r in O: print('   '+other, desc(r))
