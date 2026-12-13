"""Share of held-back properties each agent's runs heard, by task shape (one item or several), against `sasu_v8`.

Held-back properties and heard properties follow field_divergence.py (shopper_replies.py's classes; held back = stated
to at least two runs of the task). A task is a several-item task when its most common placed order has more than
one line. For each agent: the share of (run, held-back property) pairs heard, by shape, and the paired difference to
`sasu_v8` on the tasks both ran (task-level mean of the per-task differences).

Usage: python3 -I heard_by_shape.py RAW_DIR [--agents NAME ...]
"""
import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='*', default=[])
    args = ap.parse_args()
    runs = FD.load(args.raw)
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
    shape, held = {}, {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several items' if sizes and sizes.most_common(1)[0][0] > 1 else 'one item'
        held[t] = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs:
        if held[r['task']]:
            per[(r['agent'], shape[r['task']])][r['task']].append(len(r['heard'] & held[r['task']]) / len(held[r['task']]))
    names = args.agents or sorted({r['agent'] for r in runs})
    print('==', os.path.basename(os.path.dirname(args.raw.rstrip('/'))), '(share of held-back properties heard; paired difference to sasu_v8)')
    for name in names:
        for sh in ('one item', 'several items'):
            mine = per.get((name, sh), {})
            if not mine:
                continue
            share = sum(sum(v) for v in mine.values()) / sum(len(v) for v in mine.values())
            ref = per.get(('sasu_v8', sh), {})
            diffs = [sum(mine[t]) / len(mine[t]) - sum(ref[t]) / len(ref[t]) for t in mine if t in ref]
            d = f'{sum(diffs) / len(diffs) * 100:+.1f} points over {len(diffs)} tasks' if diffs and name != 'sasu_v8' else ''
            print(f'   {name[:20]:20s} {sh:13s} heard {share:5.1%} ({len(mine)} tasks)  {d}')


if __name__ == '__main__':
    main()
