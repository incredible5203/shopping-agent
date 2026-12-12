"""(3) train vs sasu_v8, race-50 multi-item tasks: unstratified passes vs passes stratified by confusion draw (task level),
plus a pre-treatment stratification (task has a confused-shopper persona, from the other 12 agents)."""
import pickle, collections, math
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
IC = pickle.load(open(HERE + 'itemcount.pkl', 'rb'))[50]
rows, hs = pickle.load(open(HERE + 'rows50.pkl', 'rb'))
E = pickle.load(open(HERE + 'e50.pkl', 'rb'))
multi = sorted(t for t, v in IC.items() if (v or 1) >= 2)
A, B = 'train', 'sasu_v8'
P = {(e['agent'], e['task'], e['run']): e['passed'] for e in E}
conf = collections.Counter(); msgs = collections.Counter(); ans = collections.Counter()
for r in rows:
    conf[(r['agent'], r['task'], r['run'])] += r['kind'] == 'confused'
    msgs[(r['agent'], r['task'], r['run'])] += 1
    ans[(r['agent'], r['task'], r['run'])] += r['kind'] == 'answer'
field_conf = collections.defaultdict(lambda: [0, 0])
for r in rows:
    if r['agent'] in (A, B, 'cruz'): continue
    field_conf[r['task']][0] += r['kind'] == 'confused'; field_conf[r['task']][1] += 1
def sign_p(w, l):
    n = w + l
    if n == 0: return 1.0
    k = min(w, l)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
def summarize(tasks, name):
    a = sum(P[(A, t, r)] for t in tasks for r in (0, 1)); b = sum(P[(B, t, r)] for t in tasks for r in (0, 1))
    w = sum(1 for t in tasks if sum(P[(A, t, r)] for r in (0, 1)) > sum(P[(B, t, r)] for r in (0, 1)))
    l = sum(1 for t in tasks if sum(P[(A, t, r)] for r in (0, 1)) < sum(P[(B, t, r)] for r in (0, 1)))
    fr = sum(field_conf[t][0] for t in tasks) / max(1, sum(field_conf[t][1] for t in tasks))
    print(f'  {name:42s} tasks {len(tasks):2d}  train {a:2d}/{2*len(tasks):3d}  sasu {b:2d}/{2*len(tasks):3d}  diff {a-b:+d}  task W/L (train better/worse) {w}/{l} sign p={sign_p(w,l):.3f}  field conf share {fr:.2f}')
print('UNSTRATIFIED multi-item:'); summarize(multi, 'all multi-item')
print('A. task-level confusion draw: total confused replies over both runs (train vs sasu)')
tc = {t: (sum(conf[(A, t, r)] for r in (0, 1)), sum(conf[(B, t, r)] for r in (0, 1))) for t in multi}
summarize([t for t in multi if tc[t][0] > tc[t][1]], 'train more confused')
summarize([t for t in multi if tc[t][0] == tc[t][1]], 'equal confused (all)')
summarize([t for t in multi if tc[t][0] == tc[t][1] == 0], '   equal, both 0 (no-confusion tasks)')
summarize([t for t in multi if tc[t][0] == tc[t][1] > 0], '   equal, >0')
summarize([t for t in multi if tc[t][0] < tc[t][1]], 'sasu more confused')
print('   distribution of (train, sasu) total confused per task:', sorted(collections.Counter(tc.values()).items()))
# MH-like: within-stratum differences pooled
print('B. per-episode equal-confusion pairs (same task, run index paired 0-0, 1-1; runs on different validators):')
agg = collections.Counter()
for t in multi:
    for r in (0, 1):
        ka, kb = conf[(A, t, r)], conf[(B, t, r)]
        key = 'eq' if ka == kb else ('A>' if ka > kb else 'B>')
        agg[(key, 'pairs')] += 1; agg[(key, 'A')] += P[(A, t, r)]; agg[(key, 'B')] += P[(B, t, r)]
        if ka == kb: agg[('eq', ka, 'pairs')] += 1; agg[('eq', ka, 'A')] += P[(A, t, r)]; agg[('eq', ka, 'B')] += P[(B, t, r)]
for k in sorted(agg, key=str): print('    ', k, agg[k])
print('C. pre-treatment strata (persona from the field excluding train, sasu, cruz):')
CTf = {t for t in multi if field_conf[t][0] > 0}
summarize(sorted(CTf), 'confused-persona multi tasks')
summarize(sorted(set(multi) - CTf), 'no-confusion multi tasks')
# by field confusion intensity tertiles within persona tasks
srt = sorted(CTf, key=lambda t: field_conf[t][0] / field_conf[t][1])
k = len(srt) // 3
for i, part in enumerate((srt[:k], srt[k:2 * k], srt[2 * k:])):
    summarize(part, f'persona tasks, field-confusion tertile {i+1}')
print('D. answers heard per episode (multi-item):')
for ag in (A, B):
    for grp, ts in (('persona', CTf), ('no-conf', set(multi) - CTf)):
        n = sum(ans[(ag, t, r)] for t in ts for r in (0, 1)); m = sum(msgs[(ag, t, r)] for t in ts for r in (0, 1))
        c = sum(conf[(ag, t, r)] for t in ts for r in (0, 1))
        print(f'    {ag:8s} {grp:8s} answers {n}/{m} msgs  confused {c}/{m}  eps {2*len(ts)}')
print('E. task list, persona multi tasks: (task, items, train conf r0/r1, sasu conf r0/r1, train pass, sasu pass, field conf share)')
for t in sorted(CTf, key=lambda t: (tc[t][0] - tc[t][1])):
    print('    ', t, IC[t], [conf[(A, t, r)] for r in (0, 1)], [conf[(B, t, r)] for r in (0, 1)], [int(P[(A, t, r)]) for r in (0, 1)], [int(P[(B, t, r)]) for r in (0, 1)], round(field_conf[t][0] / field_conf[t][1], 2))
