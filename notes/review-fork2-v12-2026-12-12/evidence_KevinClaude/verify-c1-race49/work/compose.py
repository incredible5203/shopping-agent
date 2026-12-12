"""Part B: who is in width_within_task's 'single' group (several-item tasks with held-back properties, tasks where
both groups exist), and in what order did their questions and pacing replies come."""
import collections
import sys

sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-race49/work')
import verify as V  # noqa: E402


def pattern(r):
    """Sequence label: for each message with a property question, S (single) or K (stacked); P for a pacing reply,
    C confused, R requirement, N no preference, o other."""
    out = []
    for w, kind, props, m, reply in r['seq']:
        q = '' if not w else ('S' if w == 1 else 'K')
        k = {'pacing': 'P', 'confused': 'C', 'requirement': 'R', 'no preference': 'N'}.get(kind, 'o')
        out.append((q or '-') + k)
    return ' '.join(out)


def first_single_after_pacing(r):
    """True when the run's first single question comes after a pacing reply and the first question was stacked."""
    seen_p = False
    first = None
    for w, kind, props, m, reply in r['seq']:
        if w:
            if first is None:
                first = w
            if w == 1:
                return first >= 2 and seen_p
        if kind == 'pacing':
            seen_p = True
    return False


def adaptive(r):
    """stacked before any pacing reply, single after it (the source's width rule), at least one property question."""
    seen_p, any_q = False, False
    for w, kind, props, m, reply in r['seq']:
        if w:
            any_q = True
            if not seen_p and w == 1:
                return False
            if seen_p and w >= 2:
                return False
        if kind == 'pacing':
            seen_p = True
    return any_q


def main():
    for race in (49, 50, 51):
        runs, by, shape, held = V.prep(race)
        groups = collections.Counter()
        agents = collections.defaultdict(collections.Counter)
        pats = collections.Counter()
        examples = []
        both_tasks = set()
        for t, g in by.items():
            if shape[t] <= 1 or not held[t]:
                continue
            S = [r for r in g if V.width_class(r) == 'single']
            K = [r for r in g if V.width_class(r) == 'stacked']
            if S and K:
                both_tasks.add(t)
                for r in S:
                    fw = V.first_width(r)
                    paced = any(x[1] == 'pacing' for x in r['seq'])
                    key = ('first stacked' if fw >= 2 else 'first single',
                           'paced before first single' if first_single_after_pacing(r) else ('paced (other order)' if paced else 'not paced'),
                           'adaptive' if adaptive(r) else 'not adaptive')
                    groups[key] += 1
                    agents[key][r['agent']] += 1
                    if fw >= 2:
                        pats[pattern(r)] += 1
                        if len(examples) < 6 and race == 49:
                            examples.append(r)
        print(f'== race {race}: single group, tasks with both groups: {len(both_tasks)}; total single runs {sum(groups.values())}')
        for k, v in sorted(groups.items(), key=lambda kv: -kv[1]):
            print(f'   {v:4d}  {k}  agents: {dict(agents[k].most_common())}')
        if race == 49:
            print('   sequences of first-stacked single-group runs (Q: S/K/-, reply: P/C/R/N/o), most common:')
            for p, n in pats.most_common(12):
                print(f'      {n:3d}  {p}')
            print('   examples:')
            for r in examples[:4]:
                print(f'    -- {r["agent"]} task {r["task"]} passed={r["passed"]}')
                for w, kind, props, m, reply in r['seq']:
                    print(f'       [w={w} {kind}] Q: {m[:150]!r}')
                    print(f'                 A: {reply[:150]!r}')
        print()


if __name__ == '__main__':
    main()
