"""Per agent and task shape: messages per run, products per question, properties per question by message index,
and the width of the next question after a confused or pacing reply. Reads race harvests only.

Usage: python3 -I dialogue_shape.py RAW_DIR --agents NAME ...
"""
import argparse
import collections
import re
import statistics
import sys

TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

CLAUSE = re.compile(r'\bfor the\b', re.I)


def products(message):
    head = message.split('?')[0]
    return max(1, len(CLAUSE.findall(head))) if P.asked_properties(message) else 0


def widths(message):
    head = message.split('?')[0].lower()
    parts = re.split(r',\s*and\s+what\s+', head)
    out = []
    for part in parts:
        out.append(len(P.asked_properties(part if part.startswith(('what', 'which')) else 'what ' + part)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='+', required=True)
    args = ap.parse_args()
    runs = FD.load(args.raw)
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    for name in args.agents:
        for part in ('one', 'several'):
            mine = [r for r in runs if r['agent'] == name and shape[r['task']] == part]
            if not mine:
                continue
            msgs = [len(r['pairs']) for r in mine]
            qprod = collections.Counter()
            width_at = collections.defaultdict(list)
            after = collections.defaultdict(list)
            reqs = []
            for r in mine:
                k = 0
                prev = None
                got = 0
                for message, reply in r['pairs']:
                    n = len(P.asked_properties(message))
                    kind = S.reply_class(reply, spread, vocab[r['task']])[0]
                    if kind == 'requirement':
                        got += 1
                    if n == 0:
                        prev = None
                        continue
                    k += 1
                    qprod[products(message)] += 1
                    width_at[min(k, 4)].append(n)
                    if prev in ('confused', 'pacing', 'no preference'):
                        after[prev].append(n)
                    prev = kind
                reqs.append(got)
            passed = sum(r['passed'] for r in mine)
            total_q = sum(qprod.values()) or 1
            print(f'{name[:12]:12s} {part:7s} runs {len(mine):4d} pass {passed / len(mine):5.1%} msgs/run {statistics.mean(msgs):4.2f}'
                  f' | questions by products: ' + ', '.join(f'{p}:{c / total_q:.0%}' for p, c in sorted(qprod.items())) +
                  ' | median width by question index (n): ' + ', '.join(
                      f'q{i}{"+" if i == 4 else ""}={statistics.median(v):.0f} mean {statistics.mean(v):.1f} ({len(v)})' for i, v in sorted(width_at.items())) +
                  ' | next width after: ' + ', '.join(f'{k} mean {statistics.mean(v):.1f} ({len(v)})' for k, v in sorted(after.items()) if v) +
                  f' | requirement replies/run {statistics.mean(reqs):.2f}')


if __name__ == '__main__':
    main()
