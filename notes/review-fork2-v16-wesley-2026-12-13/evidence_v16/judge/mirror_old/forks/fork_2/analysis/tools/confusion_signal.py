"""Does a confused reply mean "I hold nothing you asked about"? Replies by task shape and by whether the question named
a held-back property of the task.

Uses field_divergence.py's loader and shopper_replies.py's reply classes. A task is a several-item task when its most
common placed order has more than one line. A held-back property is one stated to at least two runs of the task.

Also: after a confused reply, what the next message did (asked again some property already in the confused question,
or only new properties), and how often that next message drew out a requirement.

Usage: python3 -I confusion_signal.py RAW_DIR [RAW_DIR ...]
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
        size = {}
        for t, g in by.items():
            sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
            size[t] = 'several items' if sizes and sizes.most_common(1)[0][0] > 1 else 'one item'
        heard = collections.defaultdict(collections.Counter)
        for r in runs:
            got = set()
            for _, reply in r['pairs']:
                kind, props = S.reply_class(reply, spread, vocab[r['task']])
                if kind == 'requirement':
                    got |= props
            heard[r['task']].update(got)
        held = {t: {p for p, n in c.items() if n >= 2} for t, c in heard.items()}
        table = collections.defaultdict(collections.Counter)
        after = collections.defaultdict(collections.Counter)
        for r in runs:
            pairs = r['pairs']
            for i, (message, reply) in enumerate(pairs):
                props = P.asked_properties(message)
                if not props:
                    continue
                kind = S.reply_class(reply, spread, vocab[r['task']])[0]
                named = 'names a held-back property' if set(props) & held[r['task']] else 'names none'
                table[(size[r['task']], named)][kind] += 1
                if kind == 'confused' and i + 1 < len(pairs):
                    nxt = P.asked_properties(pairs[i + 1][0])
                    move = 'not a question' if not nxt else 'asks a property again' if set(nxt) & set(props) else 'asks only new properties'
                    nkind = S.reply_class(pairs[i + 1][1], spread, vocab[r['task']])[0]
                    after[(size[r['task']], move)][nkind] += 1
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        for k in sorted(table):
            c = table[k]
            n = sum(c.values())
            print(f'   {k[0]:13s} question {k[1]:27s} n={n:5d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common(5)))
        print('   after a confused reply, the next message:')
        for k in sorted(after):
            c = after[k]
            n = sum(c.values())
            print(f'   {k[0]:13s} {k[1]:25s} n={n:5d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common(4)))


if __name__ == '__main__':
    main()
