"""Within several-item tasks: runs that asked mostly single-property questions against runs that asked mostly stacked
ones, on the same task.

A run is "single" when at least two thirds of its property questions name one property, "stacked" when at most one
third do. For every several-item task with both kinds of run, the difference (single minus stacked) in the share of
the task's held-back properties heard and in the pass rate is averaged over tasks.

Usage: python3 -I width_within_task.py RAW_DIR [RAW_DIR ...]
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
        diffs, counts = [], collections.Counter()
        for t, g in by.items():
            sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
            if not sizes or sizes.most_common(1)[0][0] <= 1:
                continue
            held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
            if not held:
                continue
            groups = {'single': [], 'stacked': []}
            for r in g:
                widths = [len(P.asked_properties(m)) for m, _ in r['pairs']]
                widths = [w for w in widths if w]
                if not widths:
                    continue
                share = sum(w == 1 for w in widths) / len(widths)
                if share >= 2 / 3:
                    groups['single'].append(r)
                elif share <= 1 / 3:
                    groups['stacked'].append(r)
            if groups['single'] and groups['stacked']:
                def rates(rs):
                    return (sum(len(r['heard'] & held) / len(held) for r in rs) / len(rs), sum(r['passed'] for r in rs) / len(rs))
                a, b = rates(groups['single']), rates(groups['stacked'])
                diffs.append((a[0] - b[0], a[1] - b[1]))
                counts['single runs'] += len(groups['single'])
                counts['stacked runs'] += len(groups['stacked'])
        name = os.path.basename(os.path.dirname(raw.rstrip('/')))
        if diffs:
            print(f'{name}: {len(diffs)} several-item tasks with both kinds ({dict(counts)}); single minus stacked: '
                  f'held-back heard {sum(d[0] for d in diffs) / len(diffs):+.0%}, passed {sum(d[1] for d in diffs) / len(diffs):+.0%}')
        else:
            print(f'{name}: no several-item task with both kinds')


if __name__ == '__main__':
    main()
