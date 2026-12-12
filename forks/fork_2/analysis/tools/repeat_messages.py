"""Whether identical messages get the same reply class: a test of whether the shopper's reply depends on the message
or on chance.

Messages are grouped by task, exact text (case and spacing ignored) and whether they were the run's first message.
For groups sent two or more times, the share whose reply classes differ (shopper_replies.py's classes; "generic
other" and "unclassed" count as one class), and among groups with a confused reply, the share that also got another
class. Split by tasks no run passed and tasks some run passed.

Usage: python3 -I repeat_messages.py RAW_DIR [RAW_DIR ...]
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
        groups = collections.defaultdict(list)
        for r in runs:
            for i, (message, reply) in enumerate(r['pairs']):
                kind = S.reply_class(reply, spread, vocab[r['task']])[0]
                kind = {'generic other': 'other', 'unclassed': 'other'}.get(kind, kind)
                groups[(r['task'], ' '.join(message.lower().split()), i == 0)].append(kind)
        stat = collections.Counter()
        for (task, _, _), kinds in groups.items():
            if len(kinds) < 2:
                continue
            tag = 'no run passed' if not passed[task] else 'some run passed'
            stat[(tag, 'repeated groups')] += 1
            stat[(tag, 'reply class differs')] += len(set(kinds)) > 1
            if 'confused' in kinds:
                stat[(tag, 'with a confused reply')] += 1
                stat[(tag, 'confused and another class')] += set(kinds) != {'confused'}
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))))
        for tag in ('no run passed', 'some run passed'):
            print(f'   {tag:15s} repeated groups {stat[(tag, "repeated groups")]:4d}; reply class differs {stat[(tag, "reply class differs")]:3d}; '
                  f'with a confused reply {stat[(tag, "with a confused reply")]:4d}, of which also another class {stat[(tag, "confused and another class")]:3d}')


if __name__ == '__main__':
    main()
