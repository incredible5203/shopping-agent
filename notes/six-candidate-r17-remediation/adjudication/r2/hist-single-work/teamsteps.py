import sys, json, collections
sys.path.insert(0, '.')
import teamlabel as TL, churn
import hs_common as H
inv = int(sys.argv[1])
A, B = TL.label(inv, 'control'), TL.label(inv, 'current')
EA, EB = H.trace('control', inv)['episodes'], H.trace('current', inv)['episodes']
c = collections.Counter()
for a, b, ea, eb in zip(A, B, EA, EB):
    if a['slot'] not in ('S0', 'S1'): continue
    key = (a['slot'], a['verdict'], b['verdict'])
    d = (b['steps'] or 0) - (a['steps'] or 0)
    tgt = 'same-order' if a['roles'] == b['roles'] else 'diff-order'
    c[(key, 'up' if d > 0 else 'down' if d < 0 else 'eq', tgt)] += 1
    if b['verdict'] == 'did_not_finish' and (d > 4 or churn.muts(eb) >= 5):
        print('UP', a['k'], a['slot'], a['job'], a['steps'], '->', b['steps'], 'muts', churn.muts(ea), churn.muts(eb), b['inf'])
for k, v in sorted(c.items()): print(k, v)
