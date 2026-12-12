"""G1 sensitivity: an agent's several-item confused share as observed, and as it would read if the pacing replies to
stacked questions naming no held-back property had been confused replies (M1's pacing dialect gives pacing only to
questions naming 2+ subjects; a question naming no subject is confused). Rough bound; decoys ignored."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-4/scripts')
import targets as T
P = T.P
for race in (49, 50, 51):
    runs, by, held, shape, pacing = T.prep(race)
    for name in T.AGENTS[race] + ['field']:
        n = conf = moved = 0
        for r in runs:
            if (name != 'field' and r['agent'] != name) or shape[r['task']] != 'several':
                continue
            for (m, _), k in zip(r['pairs'], r['cls']):
                a = P.asked_properties(m)
                if not a:
                    continue
                n += 1; conf += k == 'confused'
                moved += k == 'pacing' and len(a) >= 2 and not (a & held[r['task']])
        print(f'race {race} {name:8s} several-item property questions {n:5d}: confused observed {conf / n:4.0%}, counterfactual {(conf + moved) / n:4.0%}')
