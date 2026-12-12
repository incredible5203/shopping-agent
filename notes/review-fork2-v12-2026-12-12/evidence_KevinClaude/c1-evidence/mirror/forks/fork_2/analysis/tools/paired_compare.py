"""Task-by-task comparison of two agents in one race (agent_v2 plan, Phase 0: `train` v1 against `sasu_v8`).

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). For every
task, both agents' runs are set side by side: the failure class, whether the final orders are the same, how each
held-back property was asked and whether it was heard (as in race_order_probe.py), the messages sent, and whether the
episode ended without a purchase.

Each task where the two agents' outcomes differ is put in one stage, the first that differs:
- **dialogue:** the same order, or both placed orders, but different held-back requirements heard;
- **choice:** the same requirements heard, different orders;
- **ending:** one declined or did not finish, the other ordered.

Usage: python3 -I paired_compare.py RAW_DIR AGENT_A AGENT_B
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import race_order_probe as O  # noqa: E402
import race_process_probe as P  # noqa: E402


def main():
    raw, a_name, b_name = sys.argv[1], sys.argv[2], sys.argv[3]
    episodes = O.load(raw)
    by_task = collections.defaultdict(list)
    for e in episodes:
        by_task[e['task']].append(e)
    vocab = {t: sorted({p for e in g for m, _ in e['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by_task.items()}

    def names(text, task):
        low, out, taken = text.lower(), set(), []
        for prop in vocab[task]:
            if re.search(r'\b' + re.escape(prop) + r'\b', low) and not any(prop in q for q in taken):
                out.add(prop)
                taken.append(prop)
        return out
    for e in episodes:
        e['heard'] = set().union(set(), *[names(r, e['task']) for _, r in e['pairs'] if O.reply_kind(r) == 'requirement'])
    held = {t: {p for p, n in collections.Counter(p for e in g for p in e['heard']).items() if n >= 2} for t, g in by_task.items()}

    def how(e, prop):
        forms = [P.asked_properties(m) for m, _ in e['pairs']]
        if any(f == {prop} for f in forms):
            return 'alone'
        return 'in a stack' if any(prop in f for f in forms) else 'never'

    def score(group):
        return sum(e['category'] == 'correct' for e in group)
    totals = collections.Counter()
    stages = collections.Counter()
    rows = []
    for task, group in sorted(by_task.items()):
        a = [e for e in group if e['agent'] == a_name]
        b = [e for e in group if e['agent'] == b_name]
        if not a or not b:
            continue
        totals['a'] += score(a)
        totals['b'] += score(b)
        if score(a) == score(b) and collections.Counter(e['category'] for e in a) == collections.Counter(e['category'] for e in b):
            continue
        ended_a = [e for e in a if not e['placed']]
        ended_b = [e for e in b if not e['placed']]
        heard_a = [sorted(held[task] & e['heard']) for e in a]
        heard_b = [sorted(held[task] & e['heard']) for e in b]
        if len(ended_a) != len(ended_b):
            stage = 'ending'
        elif sorted(map(tuple, heard_a)) != sorted(map(tuple, heard_b)):
            stage = 'dialogue'
        else:
            stage = 'choice'
        stages[(stage, 'better' if score(a) > score(b) else 'worse' if score(a) < score(b) else 'same score')] += 1
        rows.append({'task': task, 'stage': stage, 'held': sorted(held[task]),
                     a_name: [(e['category'], len(e['pairs']), {p: how(e, p) for p in held[task]}, sorted(held[task] & e['heard'])) for e in a],
                     b_name: [(e['category'], len(e['pairs']), {p: how(e, p) for p in held[task]}, sorted(held[task] & e['heard'])) for e in b]})
    print(f'passed episodes: {a_name} {totals["a"]}, {b_name} {totals["b"]}')
    print('tasks with different outcomes, by the first stage that differs and by how', a_name, 'did:')
    for (stage, side), n in sorted(stages.items()):
        print(f'  {stage:9s} {side:10s} {n}')
    for r in rows:
        print(json.dumps(r))


if __name__ == '__main__':
    main()
