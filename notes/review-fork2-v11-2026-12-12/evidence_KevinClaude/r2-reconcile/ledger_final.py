"""Corrected race-50 ledger after round-2 checks. Reads r2-ledger/ledger.json (read-only) and applies the
check corrections: t-3a2ae11311 unexplained -> luck (sasu reply-template read as exclusion);
t-7ba534058f stays mixed but run0 is train-systematic (2 messages in both runs, unique among 80 single-item
train/sasu episodes), so its fork share is bounded [-2, 0] with best -1.5 instead of -1;
t-aab0ad5754 stage split reported as a range (sasu r0 ending, sasu r1 dialogue)."""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(HERE, '..', 'r2-ledger', 'ledger.json')))
relabel = {'t-3a2ae11311': 'luck'}
lab = collections.defaultdict(lambda: [0, 0, []])
stage = collections.Counter()
for r in L:
    l = relabel.get(r['task'], r['label'])
    lab[l][0] += r['net']; lab[l][1] += 1; lab[l][2].append((r['task'], r['net']))
    for s, v in r['stage'].items(): stage[s] += v
tot = sum(r['net'] for r in L)
print('tasks', len(L), 'worse', sum(r['net'] < 0 for r in L), 'better', sum(r['net'] > 0 for r in L), 'net', tot)
for l, (n, k, ts) in sorted(lab.items()):
    print(f'{l:12s} tasks {k:2d} net {n:+d}  ', ts)
print('FD-IM stage (aab0 +1 in ending):', dict(stage))
print('  aab0 split 0.5/0.5: dialogue', stage['dialogue'] + 0.5, 'ending', stage['ending'] - 0.5,
      '; all to dialogue: dialogue', stage['dialogue'] + 1, 'ending', stage['ending'] - 1)
clean = lab['clean'][0]
mixed = {t: n for t, n in lab['mixed'][2]}
lo = clean + sum(min(0, n) for n in mixed.values()); hi = clean + sum(max(0, n) for n in mixed.values())
best = clean + (-1.5) + (+1.0)   # 7ba5: run1 gate -1 plus half of run0; 5d01: about half of +2
print('clean-only fork net', clean, '; range with mixed shares in [0, net]:', lo, '..', hi, '; best about', best)
