"""Can every held-back requirement of a task be heard within its message limit?

Uses field_divergence.py's loader and shopper_replies.py's reply classes.
- **Held-back properties:** stated to at least two runs of the task (a lower bound on the task's points).
- **Message limit:** the most messages any run of the task sent.

Tasks are grouped by shape (one item or several) and by held-back count minus message limit. Each group reports the
field's pass rate and the share of runs that heard every held-back property. Several-item tasks are also grouped by
item count (the most common placed order size) against the message limit, with the pass rate of runs that heard every
known held-back property; and the failed runs that heard every known held-back property, by label and ending.

Usage: python3 -I points_vs_messages.py RAW_DIR [RAW_DIR ...]
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402


def main():
    for raw in sys.argv[1:]:
        runs = FD.load(raw)
        spread = S.reply_spread(runs)
        by = collections.defaultdict(list)
        for r in runs:
            by[r['task']].append(r)
        vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
                 for t, g in by.items()}
        for r in runs:
            r['heard'] = set()
            for _, reply in r['pairs']:
                kind, props = S.reply_class(reply, spread, vocab[r['task']])
                if kind == 'requirement':
                    r['heard'] |= props
        table = collections.defaultdict(lambda: [0, 0, 0, 0])
        limits = collections.Counter()
        items_table = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
        after_full = collections.defaultdict(collections.Counter)
        for t, g in by.items():
            sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
            shape = 'several items' if sizes and sizes.most_common(1)[0][0] > 1 else 'one item'
            held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
            limit = max(len(r['pairs']) for r in g)
            limits[(shape, limit)] += 1
            gap = len(held) - limit
            key = (shape, 'no held-back property known' if not held else
                   'fewer than the limit' if gap < 0 else 'equal to the limit' if gap == 0 else 'more than the limit')
            cell = table[key]
            cell[0] += 1
            cell[1] += len(g)
            cell[2] += sum(r['passed'] for r in g)
            cell[3] += sum(bool(held) and held <= r['heard'] for r in g)
            for r in g:
                if held and held <= r['heard'] and not r['passed']:
                    after_full[shape][(r['category'], 'placed' if r['placed'] else 'declined')] += 1
            n_items = sizes.most_common(1)[0][0] if sizes else 0
            if shape == 'several items':
                gap_items = n_items - limit
                cell = items_table['items fewer than the limit' if gap_items < 0 else 'items equal to the limit' if gap_items == 0 else 'items more than the limit']
                full = [r for r in g if held and held <= r['heard']]
                cell[0] += 1
                cell[1] += len(g)
                cell[2] += sum(r['passed'] for r in g)
                cell[3] += len(full)
                cell[4] += sum(r['passed'] for r in full)
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        print('   message limits (shape, limit: tasks):', dict(sorted(limits.items())))
        print('   held-back properties known against the message limit: tasks, field pass rate, runs that heard every one')
        for k in sorted(table):
            n_tasks, n_runs, passed, full = table[k]
            print(f'     {k[0]:13s} {k[1]:28s} tasks {n_tasks:3d}  passed {passed / n_runs:4.0%}  heard every one {full / n_runs:4.0%}')
        print('   failed runs that heard every known held-back property, by label and ending:')
        for shape, c in sorted(after_full.items()):
            n = sum(c.values())
            print(f'     {shape:13s} {n:4d}  ' + ', '.join(f'{k[0]} ({k[1]}) {v / n:.0%}' for k, v in c.most_common(4)))
        print('   several-item tasks by items (most common order size) against the message limit:')
        for k in sorted(items_table):
            n_tasks, n_runs, passed, full, full_passed = items_table[k]
            print(f'     {k:26s} tasks {n_tasks:3d}  passed {passed / n_runs:4.0%}  runs that heard every known held-back property {full:4d}, '
                  f'of which passed {full_passed / max(full, 1):4.0%}')


if __name__ == '__main__':
    main()
