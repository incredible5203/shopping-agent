import sys, json, collections
sys.path.insert(0, '.')
import teamlabel as TL
inv = int(sys.argv[1])
A, B = TL.label(inv, 'control'), TL.label(inv, 'current')
tr = collections.Counter()
lost = []
for a, b in zip(A, B):
    if a['slot'] not in ('S0', 'S1'): continue
    tr[(a['slot'], a['verdict'], b['verdict'])] += 1
    if a['verdict'] == 'correct' and b['verdict'] != 'correct':
        lost.append((a['k'], a['slot'], a['job'], a['unit'], a['roles'], a['steps'], '->', b['verdict'], b['steps'], b['inf'], b['details']))
for k, v in sorted(tr.items()): print(k, v)
for l in lost: print('LOST', l)
