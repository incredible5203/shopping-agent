"""Shopper reply classes by task group: tasks no run passed, split by whether the field drew any requirement out,
against tasks some run passed.

Uses field_divergence.py's loader and shopper_replies.py's dialect-free reply classes. A task's held-back properties
are those stated to at least two runs.

Usage: python3 -I confusion_by_task.py RAW_DIR [RAW_DIR ...]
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
        passed = {t: any(r['passed'] for r in g) for t, g in by.items()}
        drawn = {}
        for t, g in by.items():
            c = collections.Counter()
            for r in g:
                for _, reply in r['pairs']:
                    kind, props = S.reply_class(reply, spread, vocab[t])
                    if kind == 'requirement':
                        c.update(props)
            drawn[t] = {p for p, n in c.items() if n >= 2}
        groups = {'no run passed, nothing drawn out': [t for t in by if not passed[t] and not drawn[t]],
                  'no run passed, something drawn out': [t for t in by if not passed[t] and drawn[t]],
                  'some run passed': [t for t in by if passed[t]]}
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        for name, tasks in groups.items():
            c = collections.Counter()
            for t in tasks:
                for r in by[t]:
                    for _, reply in r['pairs']:
                        c[S.reply_class(reply, spread, vocab[t])[0]] += 1
            n = max(sum(c.values()), 1)
            print(f'   {name:36s} tasks {len(tasks):3d}  replies: ' + ', '.join(f'{k} {v / n:.0%}' for k, v in c.most_common()))


if __name__ == '__main__':
    main()
