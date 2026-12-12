# Own simulator of the v12 (source) and v8 question schedules, written from agent_v12.py:7880-8010 and
# agent_v8.py:7879-7975 (list_now, coverage_short, next_ask, lead_first, ask_next, settle). Exact expectation over the
# reply model's outcomes. A lane is a tuple of 'P'/'N' marks; labels are lane positions.
import functools, collections, pickle, sys
sys.dont_write_bytecode = True
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6'
_RM = pickle.load(open(f'{W}/replymodel.pkl', 'rb'))


def outcome_table(name='r51', variant='whole field, one-question messages'):
    tab = _RM[(name, variant)]

    @functools.lru_cache(maxsize=None)
    def dist(pattern):
        key = pattern[:3] + ('+' if len(pattern) > 3 else '')
        s = tab.get(key)
        if not s or sum(s.values()) < 15:
            k = pattern.find('P')
            alt = ''.join('P' if i == k else 'N' for i in range(len(pattern)))
            key = alt[:3] + ('+' if len(alt) > 3 else '')
            s = tab.get(key)
            if not s or sum(s.values()) < 15:
                s = tab.get(alt[:3]) or tab.get('N')
        n = sum(s.values())
        out = collections.Counter()
        for o, v in s.items():
            if o.startswith('reveal@'):
                k = int(o[7:])
                if k < len(pattern) and pattern[k] == 'P':
                    out[('reveal', k)] += v / n
                else:
                    out['nothing'] += v / n
            elif o == 'pacing':
                out['pacing'] += v / n
            else:
                out['nothing'] += v / n
        return tuple(sorted(out.items(), key=lambda kv: str(kv[0])))
    return dist


def simulate(lanes, M, schedule, dist, lead=True, follow_skip=True):
    """lanes: tuple (in plan order) of tuples of 'P'/'N'. Returns expected number of points revealed."""
    n = len(lanes)
    if n == 0 or M <= 0:
        return 0.0

    @functools.lru_cache(maxsize=None)
    def go(left, used, told, found, spent, single, follow, asked):
        if left <= 0:
            return 0.0
        live = {i: [k for k in range(len(lanes[i])) if k not in used[i] and k not in told[i]] for i in range(n)}
        live = {i: v for i, v in live.items() if v}
        fol = follow if (follow is not None and follow[1] not in told[follow[0]]) else None

        def coverage_short(other=None):
            waiting = [i for i in range(n) if i != other and spent[i] == 0]
            return bool(waiting) and left <= len(waiting) + (0 if other is not None else 1)

        def list_now():
            if schedule == 'v8' and n > 1 and coverage_short():
                return 1
            return 3 if left <= 1 else 2
        take_follow = fol is not None and (schedule == 'v12' or not follow_skip or not (n > 1 and coverage_short(fol[0])))
        if take_follow:
            it, labels = fol[0], [fol[1]]
            follow2 = None
        else:
            follow2 = fol
            if not live:
                return 0.0
            it = sorted(live, key=lambda i: (found[i] > 0, spent[i], i))[0]
            lv = live[it]
            width = list_now() if not single else 1
            if schedule == 'v8' and lead:
                if width <= 1:
                    labels = lv[:1]
                else:
                    share = -(-max(1, left) // len(live))
                    leads = max(1, share)
                    rest = lv[leads:]
                    fill = [k for k in rest if k not in asked[it]] + [k for k in rest if k in asked[it]]
                    labels = [lv[0]] + fill[:width - 1]
            else:
                labels = lv[:width]
        pattern = ''.join(lanes[it][k] for k in labels)
        spent2 = tuple(s + (1 if i == it else 0) for i, s in enumerate(spent))
        asked2 = tuple((a | frozenset(labels)) if i == it else a for i, a in enumerate(asked))
        ev = 0.0
        for outcome, p in dist(pattern):
            if p <= 0:
                continue
            u = set(used[it]); tl = set(told[it]); f = found[it]
            single2 = single; follow3 = follow2; gain = 0.0
            new = isinstance(outcome, tuple)
            crowded = outcome == 'pacing'
            if new:
                tl.add(labels[outcome[1]]); f += 1; gain = 1.0
            if len(labels) == 1:
                u.add(labels[0])
                if crowded:
                    single2 = True
            elif crowded and not new:
                single2 = True
                first = next((k for k in labels if k not in u), None)
                if first is not None:
                    follow3 = (it, first)
            elif not crowded and len(labels) <= 3:
                u.update(labels)
            used2 = tuple(frozenset(u) if i == it else x for i, x in enumerate(used))
            told2 = tuple(frozenset(tl) if i == it else x for i, x in enumerate(told))
            found2 = tuple(f if i == it else x for i, x in enumerate(found))
            ev += p * (gain + go(left - 1, used2, told2, found2, spent2, single2, follow3, asked2))
        return ev
    e = tuple(frozenset() for _ in range(n))
    z = tuple(0 for _ in range(n))
    return go(M, e, e, z, z, False, None, e)


if __name__ == '__main__':
    d = outcome_table()
    # sanity: two items, lanes P N / N P, three messages
    for lanes in ((('P', 'N', 'N', 'N'), ('N', 'P', 'N', 'N')), (('N', 'P', 'N', 'N'), ('N', 'N', 'P', 'N')), (('N', 'N', 'N', 'N'), ('N', 'N', 'N', 'N'))):
        for M in (2, 3, 4):
            print(lanes, M, {s: round(simulate(lanes, M, s, d), 3) for s in ('v12', 'v8')}, 'v8 no A\'/skip', round(simulate(lanes, M, 'v8', d, lead=False, follow_skip=False), 3))
