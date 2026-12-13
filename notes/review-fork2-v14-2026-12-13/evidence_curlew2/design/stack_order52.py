import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Within-stack order and carry-over.
1. Which position of a stacked question the shopper's stated requirement answers (field-wide).
2. Stacked questions that name a held-back property: reply class by the held-back property's position (first or later).
3. Per agent: share of questions whose first property is held back; share of task-held properties named in the run.
4. Carry-over: after a stacked question, the share of its properties not stated in the reply that the next question
   names again, by the reply's class.
Usage: python3 -I -B stack_order.py RUNS.pkl [...]"""
import collections, re
from common import *
AG = ["Curlew2", "sasu_v8"]


def ordered(message):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    if not m:
        return []
    out = []
    for p in re.split(r',| or ', m.group(1)):
        p = p.strip()
        if p and p not in out:
            out.append(p)
    return out


def main():
    for path in sys.argv[1:]:
        runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
        print('==', path)
        pos = collections.Counter(); posn = collections.Counter()
        first_tab = collections.defaultdict(collections.Counter)
        per_agent = collections.defaultdict(lambda: collections.Counter())
        carry = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
        for r in runs:
            th = held[r['task']]
            qs = [ordered(m) for m, _ in r['pairs']]
            named_all = set()
            for i, (q, cls, hp) in enumerate(zip(qs, r['classes'], r['heard_by_msg'])):
                named_all |= set(q)
                if len(q) >= 2 and cls == 'requirement' and hp:
                    for p in hp:
                        if p in q:
                            pos[(len(q) if len(q) < 4 else '4+', q.index(p))] += 1
                            posn[len(q) if len(q) < 4 else '4+'] += 1
                if len(q) >= 2 and set(q) & th:
                    where = 'held first' if q[0] in th else 'held later'
                    first_tab[(shape[r['task']], where)][cls] += 1
                if q:
                    per_agent[r['agent']]['questions'] += 1
                    per_agent[r['agent']]['first held'] += q[0] in th
                    per_agent[r['agent']]['any held'] += bool(set(q) & th)
                    per_agent[r['agent']]['two+ held'] += len(set(q) & th) >= 2
                if len(q) >= 2 and i + 1 < len(qs) and qs[i + 1]:
                    left = [p for p in q if p not in hp]
                    again = [p for p in left if p in qs[i + 1]]
                    c = carry[r['agent']][cls]
                    c[0] += len(again); c[1] += len(left)
            if th:
                per_agent[r['agent']]['held total'] += len(th)
                per_agent[r['agent']]['held named'] += len(th & named_all)
                per_agent[r['agent']]['held heard'] += len(th & r['heard'])
        print('  1. stated requirement answers stack position (stack size: position counts)')
        for size in (2, 3, '4+'):
            print(f'     size {size}: ' + ', '.join(f'pos{i + 1} {pos[(size, i)]}' for i in range(6) if pos[(size, i)]) + f'  (n={posn[size]})')
        print('  2. stacked questions naming a held-back property: reply classes by its position')
        for k in sorted(first_tab):
            c = first_tab[k]; n = sum(c.values())
            print(f'     {k[0]:8s} {k[1]:11s} n={n:5d} ' + ', '.join(f'{x} {v / n:.0%}' for x, v in c.most_common()))
        print('  3. per agent: questions, first property held back, any held back, 2+ held back; held-back properties named / heard per run with held')
        for a in AG + ['field']:
            if a == 'field':
                c = sum(per_agent.values(), collections.Counter())
            else:
                c = per_agent[a]
            print(f'     {a:8s} q={c["questions"]:5d} first held {c["first held"] / c["questions"]:.1%}  any held {c["any held"] / c["questions"]:.1%}  2+ held {c["two+ held"] / c["questions"]:.1%} | held named {c["held named"] / max(1, c["held total"]):.1%} heard {c["held heard"] / max(1, c["held total"]):.1%}')
        print('  4. carry-over: share of a stacked question\'s unstated properties named again in the next question, by reply class')
        for a in AG:
            print(f'     {a:8s} ' + '  '.join(f'{k} {v[0]}/{v[1]}={v[0] / max(1, v[1]):.0%}' for k, v in sorted(carry[a].items(), key=lambda kv: -kv[1][1])))


if __name__ == '__main__':
    main()
