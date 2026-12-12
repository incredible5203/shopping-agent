"""(1) Is the reply fixed per agent? Same agent, same task, same message text in the agent's two runs: identical reply
text share; versus two different agents sending the same message on the same task.
(2) Where does the within agent x task variation of the R3 (ANY) contrast come from: the agent's two runs at the same
position, or different positions/histories within the same run(s)?
"""
import collections, itertools, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F5')
import common as C  # noqa: E402
import r3 as R3  # noqa: E402


def norm(s):
    return ' '.join(s.lower().split())


def main():
    for race in (49, 50, 51):
        runs, by, several, held = C.prepare(race)
        # (1) first message of each run
        first = collections.defaultdict(list)
        for r in runs:
            if r['pairs']:
                m, rep = r['pairs'][0]
                first[(r['task'], norm(m))].append((r['agent'], r['group'], norm(rep), r['cls'][0]))
        w_same = w_n = a_same = a_n = a_cls = 0
        for k, xs in first.items():
            for x, y in itertools.combinations(xs, 2):
                if x[0] == y[0]:
                    if x[1] != y[1]:
                        w_n += 1
                        w_same += x[2] == y[2]
                else:
                    a_n += 1
                    a_same += x[2] == y[2]
                    a_cls += x[3] == y[3]
        print(f'== race {race}: first message identical, same task: within agent (two runs) same reply text '
              f'{w_same}/{w_n}; across agents same text {a_same}/{a_n}, same class {a_cls}/{a_n}')
        # (2) R3 events: agent x task cells with both arms
        ev = R3.events(race)
        cells = collections.defaultdict(list)
        for x in ev:
            cells[(x['agent'], x['task'])].append(x)
        both = {k: v for k, v in cells.items() if 0 < sum(x['any'] for x in v) < len(v)}
        same_pos_runs = diff_pos = 0
        for k, v in both.items():
            arms = {(x['run'], x['pos'], x['any']) for x in v}
            # does any pair of events at the same position (different runs) differ in action?
            bypos = collections.defaultdict(set)
            for x in v:
                bypos[x['pos']].add(x['any'])
            if any(len(s) == 2 for s in bypos.values()):
                same_pos_runs += 1
            else:
                diff_pos += 1
        print(f'   R3 ANY agent x task cells with both arms: {len(both)}; with a same-position contrast (the two runs '
              f'differ) {same_pos_runs}; contrast only across positions within runs {diff_pos}')


if __name__ == '__main__':
    main()
