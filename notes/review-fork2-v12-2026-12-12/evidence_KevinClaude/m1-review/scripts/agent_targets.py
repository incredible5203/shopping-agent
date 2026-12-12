"""Observed per-agent targets in several-item tasks that M1 (run with v0 = train v1, v8 = train v2 and the control copy
= sasu_v8, and with a single-property policy stub for Star's pattern) should reproduce. Split by task persona."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
P = C.P
AG = {49: ['sasu_v8'], 50: ['train', 'sasu_v8', 'Star'], 51: ['train', 'sasu_v8', 'Star']}
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    pers = PM.persona_of(runs)
    print(f'===== race {race}')
    for name in AG[race]:
        for part in ('all', 'pacing', 'no pacing'):
            mine = [r for r in runs if r['agent'] == name and tasks[r['task']]['shape'] == 'several'
                    and (part == 'all' or (pers.get(r['task'], ('', False))[1] == (part == 'pacing')))]
            if not mine:
                continue
            q = collections.Counter(); single = 0; nq = 0; props = []; pts_heard = []; full = [0, 0]
            for r in mine:
                task = tasks[r['task']]
                asked = set()
                for (m, rep), (kind, ps), asks in zip(r['pairs'], r['rc'], r['asks']):
                    a = P.asked_properties(m)
                    if a:
                        nq += 1; single += len(a) == 1; asked |= a
                        q[kind if kind in ('confused', 'pacing', 'nopref', 'requirement') else 'other'] += 1
                props.append(len(asked))
                if task['held']:
                    pts_heard.append(len(r['heard'] & task['held']) / len(task['held']))
                    full[0] += 1; full[1] += task['held'] <= r['heard']
            n = sum(q.values())
            print(f'   {name:8s} {part:9s} runs {len(mine):3d} pass {sum(r["passed"] for r in mine):3d} | single share {single / max(nq, 1):4.0%} | '
                  f'distinct props/run {sum(props) / len(props):4.2f} | known held-back heard {sum(pts_heard) / max(len(pts_heard), 1):4.0%}, '
                  f'every one {full[1]}/{full[0]} | replies ' + ', '.join(f'{k} {v / n:.0%}' for k, v in q.most_common()))
