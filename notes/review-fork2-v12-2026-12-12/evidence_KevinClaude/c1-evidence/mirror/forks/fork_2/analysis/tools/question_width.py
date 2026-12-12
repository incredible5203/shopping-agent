"""Per agent: the share of its questions that name one property, and the replies single and stacked questions got.

Uses field_divergence.py's loader and shopper_replies.py's dialect-free reply classes. Also splits by whether the
task's orders hold one line or several (the most common order size among the task's placed runs).

Usage: python3 -I question_width.py RAW_DIR [--agents NAME ...]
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
    size = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        size[t] = 'several items' if sizes and sizes.most_common(1)[0][0] > 1 else 'one item'
    table = collections.defaultdict(collections.Counter)
    for r in runs:
        if args.agents and r['agent'] not in args.agents:
            continue
        for message, reply in r['pairs']:
            n = len(P.asked_properties(message))
            if n == 0:
                continue
            kind = S.reply_class(reply, spread, vocab[r['task']])[0]
            width = 'single' if n == 1 else 'stacked'
            for key in ((r['agent'], 'all'), (r['agent'], size[r['task']])):
                table[key][width] += 1
                table[key][(width, kind)] += 1
    print('agent                 tasks          questions  single share | single: requirement confused | stacked: requirement confused pacing')
    agents = list(dict.fromkeys(r['agent'] for r in runs if not args.agents or r['agent'] in args.agents))
    for name in agents:
        for part in ('all', 'one item', 'several items'):
            c = table[(name, part)]
            single, stacked = c['single'], c['stacked']
            if single + stacked == 0:
                continue
            s1, s2 = max(single, 1), max(stacked, 1)
            print(f'{name[:20]:20s}  {part:13s}  {single + stacked:5d}     {single / (single + stacked):5.0%}   |'
                  f'   {c[("single", "requirement")] / s1:5.0%} {c[("single", "confused")] / s1:5.0%}   |'
                  f'   {c[("stacked", "requirement")] / s2:5.0%} {c[("stacked", "confused")] / s2:5.0%} {c[("stacked", "pacing")] / s2:5.0%}')


if __name__ == '__main__':
    main()
