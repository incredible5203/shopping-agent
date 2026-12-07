import sys, json, collections
sys.path.insert(0, '.')
import teamlabel as TL, churn
import hs_common as H
inv = int(sys.argv[1])
A, B = TL.label(inv, 'control'), TL.label(inv, 'current')
EA, EB = H.trace('control', inv)['episodes'], H.trace('current', inv)['episodes']
c = collections.Counter()
grp = collections.defaultdict(list)
for a, b, ea, eb in zip(A, B, EA, EB):
    if a['slot'] not in ('S0', 'S1'): continue
    d = (b['steps'] or 0) - (a['steps'] or 0)
    di = (b['inf'] or 0) - (a['inf'] or 0)
    if b['verdict'] == 'correct' and a['verdict'] == 'correct' and a['roles'] != b['roles']:
        print('TARGET', a['k'], a['slot'], a['job'], a['roles'], '->', b['roles'])
    if d > 0:
        grp[(a['slot'], a['regime'], a['verdict'], b['verdict'])].append((d, di, churn.muts(eb), b['steps']))
for k, v in sorted(grp.items()):
    print(k, len(v), 'dsteps', sorted(set(x[0] for x in v)), 'dinf', sorted(set(x[1] for x in v))[:6], 'max muts', max(x[2] for x in v), 'max steps', max(x[3] for x in v))
