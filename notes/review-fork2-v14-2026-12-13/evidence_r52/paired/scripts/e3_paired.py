"""E3-1, E3-2, E3-4, E3-5 recomputed with the frozen definitions (properties_per_run.py, question_width.py,
heard_by_shape.py, via the adapted loader), plus per-task paired differences and sign tests, and an optional filter of
the two agents' runs to one validator (DEPARTURE D4: field-level vocabulary, reply spread, held-back sets and task
shape stay computed over every run of the field, as field_divergence.py --validator does).

Usage: python3 -I -B e3_paired.py RAW_DIR [--validator PREFIX]
"""
import argparse
import collections
import math
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'adapted'))
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402


def sign_p(w, l):
    n = w + l
    if n == 0:
        return 1.0
    k = min(w, l)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def boot_ci(diffs, reps=4000, seed=7):
    import random
    rnd = random.Random(seed)
    if not diffs:
        return (float('nan'), float('nan'))
    means = sorted(sum(rnd.choice(diffs) for _ in diffs) / len(diffs) for _ in range(reps))
    return means[int(0.025 * reps)], means[int(0.975 * reps)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--validator', default='')
    ap.add_argument('--a', default='train')
    ap.add_argument('--b', default='sasu_v8')
    args = ap.parse_args()
    runs = FD.load(args.raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    spread = S.reply_spread(runs)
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
    mine = [r for r in runs if r['agent'] in (args.a, args.b) and r['validator'].startswith(args.validator)]
    tag = f' on {args.validator}' if args.validator else ' (all runs)'
    print(f'== {os.path.basename(os.path.dirname(args.raw.rstrip("/")))}{tag}: {args.a} {sum(r["agent"] == args.a for r in mine)} runs, '
          f'{args.b} {sum(r["agent"] == args.b for r in mine)} runs')

    # E3-1: distinct properties named per run, several-item tasks (properties_per_run.py)
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in mine:
        named = set()
        for message, _ in r['pairs']:
            named |= set(P.asked_properties(message))
        per[(r['agent'], shape[r['task']])][r['task']].append(len(named))
    for sh in ('one item', 'several items'):
        A, B = per[(args.a, sh)], per[(args.b, sh)]
        ma = sum(sum(v) for v in A.values()) / max(1, sum(len(v) for v in A.values()))
        mb = sum(sum(v) for v in B.values()) / max(1, sum(len(v) for v in B.values()))
        diffs = [sum(A[t]) / len(A[t]) - sum(B[t]) / len(B[t]) for t in A if t in B]
        w, l = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
        lo, hi = boot_ci(diffs)
        print(f'E3-1 {sh:13s} props/run {args.a} {ma:.2f} ({sum(len(v) for v in A.values())} runs)  {args.b} {mb:.2f}  diff {ma - mb:+.2f}; '
              f'per-task paired mean {sum(diffs) / max(1, len(diffs)):+.2f} [95% boot {lo:+.2f},{hi:+.2f}] over {len(diffs)} tasks; '
              f'tasks higher {w} lower {l} sign-p {sign_p(w, l):.2f}')

    # E3-2: share of questions naming one property, several-item tasks (question_width.py)
    for name in (args.a, args.b):
        for sh in ('one item', 'several items'):
            single = stacked = 0
            for r in mine:
                if r['agent'] != name or shape[r['task']] != sh:
                    continue
                for message, _ in r['pairs']:
                    n = len(P.asked_properties(message))
                    if n == 0:
                        continue
                    single += n == 1
                    stacked += n > 1
            tot = single + stacked
            print(f'E3-2 {name:8s} {sh:13s} questions {tot:4d} single {single:4d} share {single / max(1, tot):.1%}')

    # E3-4 / E3-5: share of held-back properties heard (heard_by_shape.py)
    hb = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in mine:
        if held[r['task']]:
            hb[(r['agent'], shape[r['task']])][r['task']].append(len(r['heard'] & held[r['task']]) / len(held[r['task']]))
    for sh, code in (('one item', 'E3-4'), ('several items', 'E3-5')):
        A, B = hb[(args.a, sh)], hb[(args.b, sh)]
        sa = sum(sum(v) for v in A.values()) / max(1, sum(len(v) for v in A.values()))
        sb = sum(sum(v) for v in B.values()) / max(1, sum(len(v) for v in B.values()))
        diffs = [sum(A[t]) / len(A[t]) - sum(B[t]) / len(B[t]) for t in A if t in B]
        w, l = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
        lo, hi = boot_ci(diffs)
        print(f'{code} {sh:13s} heard {args.a} {sa:.1%} ({len(A)} tasks) {args.b} {sb:.1%}; paired {sum(diffs) / max(1, len(diffs)) * 100:+.1f} points '
              f'[95% boot {lo * 100:+.1f},{hi * 100:+.1f}] over {len(diffs)} tasks; tasks higher {w} lower {l} tied {len(diffs) - w - l} sign-p {sign_p(w, l):.2f}')


if __name__ == '__main__':
    main()
