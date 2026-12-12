"""Per-run deficits vs the noise band. Race 50 (harvest): train v1 (v0) vs sasu_v8 in every run pairing, and vs the
sasu derivatives that ran on the SAME validator; paired-difference SD ~ sqrt(discordant tasks). Race 51 Crucible
(public aggregate quoted in notes/review-fork2-v11-2026-12-12/race51-and-v11-review_KevinClaude.md:18): train v2 (v8)
22 vs sasu 27, discordant 8 + 3."""
import pickle, collections, math
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v8exposure/c50.pkl', 'rb'))
runs = collections.defaultdict(dict)
for e in eps: runs[(e['agent'], e['validator'][:8], e['run'])][e['task']] = int(e['passed'])
def sign(w, l):
    n = w + l; k = min(w, l); return min(1, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1
def pair(a, b):
    A, B = runs[a], runs[b]; ao = sum(A[t] and not B[t] for t in A); bo = sum(B[t] and not A[t] for t in A)
    return ao - bo, ao, bo
tr = [k for k in runs if k[0] == 'train']
print('race 50 runs:', {k: sum(v.values()) for k, v in runs.items() if k[0] in ('train', 'sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater', 'Star')})
d = []
for a in tr:
    for b in [k for k in runs if k[0] == 'sasu_v8']:
        x = pair(a, b); d.append(x[0]); print(f'  train {a[1]} vs sasu {b[1]}: diff {x[0]:+d} (train-only {x[1]}, sasu-only {x[2]}), sd~{math.sqrt(x[1]+x[2]):.1f}, sign p {sign(x[1], x[2]):.2f}')
print(f'  mean per-run deficit vs sasu {sum(d)/len(d):+.2f}')
s = []
for a in tr:
    for b in [k for k in runs if k[1] == a[1] and k[0] in ('ORO8', 'WinWinWin', 'Tidewater', 'Star')]:
        x = pair(a, b); s.append(x[0]); print(f'  same validator {a[1]}: train vs {b[0]} {x[0]:+d} (sd~{math.sqrt(x[1]+x[2]):.1f})')
print(f'  mean same-validator deficit vs sasu derivatives {sum(s)/len(s):+.2f}')
clone = []
for v in {k[1] for k in runs}:
    ks = [k for k in runs if k[1] == v and k[0] in ('ORO8', 'WinWinWin', 'Tidewater', 'Star', 'sasu_v8')]
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            x = pair(ks[i], ks[j]); clone.append(x[0]); print(f'  clone-vs-clone same validator {v}: {ks[i][0]} vs {ks[j][0]} {x[0]:+d}')
sd = math.sqrt(sum(c * c for c in clone) / len(clone)) if clone else float('nan')
print(f'  RMS clone-vs-clone same-validator difference {sd:.2f} (n={len(clone)})')
v8 = -5; sd8 = math.sqrt(8 + 3); v0 = sum(d) / len(d); sd0 = math.sqrt(sum(x * x for x in [math.sqrt(sum(pair(a, b)[1:])) for a in tr for b in [k for k in runs if k[0] == 'sasu_v8']]) / 4) / math.sqrt(2)
print(f'race 51 Crucible v8 vs sasu {v8:+d}, sd~{sd8:.1f}, sign p {sign(3, 8):.2f}')
dd = v8 - v0; sdd = math.sqrt(sd8 ** 2 + sd0 ** 2)
print(f'v8 minus v0 per-run deficit {dd:+.2f}, sd~{sdd:.1f}, z {dd/sdd:+.2f}')
