"""Replies to questions that name one held-back property against questions that name two or more.

A held-back property is one stated to at least two runs of the task (shopper_replies.py's reply classes). A reply
"revealed one of them" when it states a requirement on a held-back property the question named.

Usage: python3 -I two_points.py RAW_DIR [RAW_DIR ...]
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
        heard = collections.defaultdict(collections.Counter)
        for r in runs:
            got = set()
            for _, reply in r['pairs']:
                kind, props = S.reply_class(reply, spread, vocab[r['task']])
                if kind == 'requirement':
                    got |= props
            heard[r['task']].update(got)
        held = {t: {p for p, n in c.items() if n >= 2} for t, c in heard.items()}
        out = collections.defaultdict(collections.Counter)
        for r in runs:
            for message, reply in r['pairs']:
                named = [p for p in P.asked_properties(message) if p in held[r['task']]]
                if not named:
                    continue
                kind, props = S.reply_class(reply, spread, vocab[r['task']])
                if kind == 'requirement':
                    kind = 'revealed one of them' if props & set(named) else 'revealed another'
                out['one held-back property named' if len(named) == 1 else 'two or more named'][kind] += 1
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        for k, c in out.items():
            n = sum(c.values())
            print(f'   {k:30s} n={n:4d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common()))


if __name__ == '__main__':
    main()
