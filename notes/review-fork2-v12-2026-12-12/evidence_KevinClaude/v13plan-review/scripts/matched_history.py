"""History-matched pairs for R3: two runs of the same task whose dialogue up to and including a confused reply is
identical (same message texts and same reply classes), whose next questions differ in kind (re-ask vs only new).
Counts such pairs within agent (the agent's two validator runs) and across agents, and their outcome difference."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import common as C  # noqa: E402


def key_msg(m):
    return ' '.join(m.lower().split())


for race in (49, 50, 51):
    runs, by, vocab, size, held, spread = C.prepare(race)
    events = collections.defaultdict(list)  # history key -> list of (agent, run id, reask, y)
    for r in runs:
        if size[r['task']] != 'several':
            continue
        pairs = r['pairs']
        for i in range(len(pairs) - 1):
            props = C.P.asked_properties(pairs[i][0])
            if not props or r['classes'][i][0] != 'confused':
                continue
            nxt = C.P.asked_properties(pairs[i + 1][0])
            if not nxt:
                continue
            hist = (r['task'],) + tuple((key_msg(m), r['classes'][j][0]) for j, (m, _) in enumerate(pairs[:i + 1]))
            reask = bool(set(nxt) & set(props))
            y = r['classes'][i + 1][0] == 'requirement'
            events[hist].append((r['agent'], id(r), reask, y))
    within = across = 0
    dw = []
    da = []
    for hist, ev in events.items():
        if len(ev) < 2:
            continue
        for a in range(len(ev)):
            for b in range(a + 1, len(ev)):
                if ev[a][2] == ev[b][2]:
                    continue
                re_, new_ = (ev[a], ev[b]) if ev[a][2] else (ev[b], ev[a])
                d = int(re_[3]) - int(new_[3])
                if ev[a][0] == ev[b][0]:
                    within += 1
                    dw.append(d)
                else:
                    across += 1
                    da.append(d)
    nhist = sum(1 for ev in events.values() if len(ev) >= 2)
    print(f'race {race}: histories shared by >= 2 runs {nhist}; discordant-action pairs within agent {within} '
          f'(mean outcome diff re-ask minus new {sum(dw) / max(1, len(dw)):+.2f}), across agents {across} '
          f'(mean diff {sum(da) / max(1, len(da)):+.2f})')
