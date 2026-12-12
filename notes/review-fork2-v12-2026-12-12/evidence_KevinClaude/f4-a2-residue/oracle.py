"""Exact-rule oracle for reorder_lane: v12's real code against a restatement of the source rule.

v12 side: forks/fork_2/agent_v12.py Interview.reorder_lane, executed on a stub object (no model, no network).
Source side: my own restatement from reading control/agent_v8.py:7494-7507 (the source is NOT executed).

Enumerates every v12-reachable input state on small lanes:
 - the lane is a rank-ordered subset of the plan lane (v12 re-sorts by plan rank on every reorder);
 - some lane labels are dead (used or told) before the question;
 - the question's labels are the first k live labels (next_ask after C2), k = 2..4;
 - hit in {-1, 0..k-1}; previous consecutive misses 0..3;
 - after the reply, labels told by the reply (hit >= 0: labels[hit] plus any subset of later labels) are dead too.
Compares (a) the full lane list, (b) the live order, (c) the next question of width w = 1..4.
"""
import itertools
import runpy
import sys
from collections import Counter

REPO = '/work/_tensor/oro/private/oro'
LIB = runpy.run_path(f'{REPO}/forks/fork_2/checks/finish.py', run_name='lib')
m, _client = LIB['load'](f'{REPO}/forks/fork_2/agent_v12.py')
V12_REORDER = m.Interview.reorder_lane


def src_reorder(lane, labels, hit, misses_prev):
    # restated from control/agent_v8.py:7494-7507
    ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
    used_add = labels[:max(hit, 0) + 1]
    rest = [x for x in lane if x not in labels]
    misses = 0 if hit >= 0 else misses_prev + 1
    if misses and misses % 2 == 0:
        ahead = [x for _, _, x in sorted((abs(i - (len(ahead) - 1) / 2), i, x) for i, x in enumerate(ahead))]
        return rest + ahead, misses, used_add
    return ahead + rest, misses, used_add


class Stub:
    pass


def v12_reorder(plan, lane, labels, hit, misses_prev, new_nonempty, listing=True):
    s = Stub()
    s.listing = listing
    s.quiet_lists = []
    s.lanes = {1: list(lane)}
    s.lane_rank = {1: {x: i for i, x in enumerate(plan)}}
    s.lane_misses = {1: misses_prev}
    s.trace = []
    s.answered_label = lambda labels_, new_: hit
    used = set()
    new = ['prop: value'] if new_nonempty else []
    V12_REORDER(s, new, list(labels), 1, used)
    return s.lanes[1], s.lane_misses[1], used


def words(x):
    return m._words(x)


def main():
    rows = Counter()
    examples = {}
    for n in range(2, 8):
        plan = [f'p{i}' for i in range(n)]
        for size in range(2, n + 1):
            for lane in itertools.combinations(plan, size):
                lane = list(lane)
                for dmask in range(1 << size):
                    dead = {lane[i] for i in range(size) if dmask >> i & 1}
                    live = [x for x in lane if x not in dead]
                    for k in (2, 3, 4):
                        if len(live) < k:
                            continue
                        labels = live[:k]
                        for hit in range(-1, k):
                            for misses_prev in range(4):
                                news = (True, False) if hit < 0 else (True,)
                                for new_nonempty in news:
                                    # reachability: crowded+new (any k) or not crowded with k > list_short (3)
                                    if not new_nonempty and k <= 3:
                                        continue
                                    tells = [()]
                                    if hit >= 0:
                                        later = labels[hit + 1:]
                                        tells = [tuple(c) for r in range(len(later) + 1) for c in itertools.combinations(later, r)]
                                    for told_more in tells:
                                        v_lane, v_miss, v_used = v12_reorder(plan, lane, labels, hit, misses_prev, new_nonempty)
                                        s_lane, s_miss, s_used_add = src_reorder(lane, labels, hit if new_nonempty or hit >= 0 else -1, misses_prev)
                                        assert v_miss == s_miss, (lane, labels, hit)
                                        assert v_used == {words(x) for x in s_used_add}
                                        dead_after = dead | set(s_used_add) | ({labels[hit]} if hit >= 0 else set()) | set(told_more)
                                        v_live = [x for x in v_lane if x not in dead_after]
                                        s_live = [x for x in s_lane if x not in dead_after]
                                        full = v_lane != s_lane
                                        livediff = v_live != s_live
                                        nextdiff = {w: v_live[:w] != s_live[:w] for w in (1, 2, 3, 4)}
                                        setdiff = {w: set(v_live[:w]) != set(s_live[:w]) for w in (1, 2, 3, 4)}
                                        rest_live = [x for x in lane if x not in labels and x not in dead_after]
                                        key = ('hit>=0' if hit >= 0 else 'miss', 'even' if (hit < 0 and (misses_prev + 1) % 2 == 0) else ('odd' if hit < 0 else '-'),
                                               f'k={k}', 'rest_live' if rest_live else 'no_rest_live')
                                        rows[key + ('states',)] += 1
                                        rows[key + ('full_diff',)] += full
                                        rows[key + ('live_diff',)] += livediff
                                        for w in (1, 2, 3, 4):
                                            rows[key + (f'next{w}_order_diff',)] += nextdiff[w]
                                            rows[key + (f'next{w}_set_diff',)] += setdiff[w]
                                        if livediff and key not in examples:
                                            examples[key] = dict(lane=lane, dead=sorted(dead), labels=labels, hit=hit, misses_prev=misses_prev,
                                                                 v12=v_live, src=s_live)
                                        if full and not livediff and ('fullonly',) + key not in examples:
                                            examples[('fullonly',) + key] = dict(lane=lane, dead=sorted(dead), labels=labels, hit=hit,
                                                                                 told_more=told_more, v12_full=v_lane, src_full=s_lane, live=v_live)
    keys = sorted({k[:4] for k in rows})
    print('class | states | full_diff | live_diff | next1/2/3/4 order diff | next1/2/3/4 set diff')
    for key in keys:
        st = rows[key + ('states',)]
        print(' '.join(key), '|', st, '|', rows[key + ('full_diff',)], '|', rows[key + ('live_diff',)], '|',
              '/'.join(str(rows[key + (f'next{w}_order_diff',)]) for w in (1, 2, 3, 4)), '|',
              '/'.join(str(rows[key + (f'next{w}_set_diff',)]) for w in (1, 2, 3, 4)))
    print()
    for key, ex in examples.items():
        print(key, ex)


if __name__ == '__main__':
    main()
