"""Confused and requirement replies by message form, in tasks no run passed against tasks some run passed.

Forms: properties named in the question (0, 1, 2, 3+), length in words, example values given, a raw catalogue key
(underscore, camel case, "gr", "closuretype", "fa"), several question marks.

Usage: python3 -I confusion_by_form.py RAW_DIR [RAW_DIR ...]
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_divergence as FD  # noqa: E402
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402


def forms(message):
    n = len(P.asked_properties(message))
    words = len(message.split())
    return {'properties': '0' if n == 0 else '1' if n == 1 else '2' if n == 2 else '3+',
            'words': '<=10' if words <= 10 else '11-20' if words <= 20 else '21+',
            'example values': bool(re.search(r'\(|e\.g\.|such as|like |for example|options? (?:are|include)|:', message)),
            'raw key': bool(re.search(r'_|\b[a-z]+[A-Z]|\bgr\b|closuretype|\bfa\b', message)),
            'several questions': message.count('?') > 1}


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
        table = collections.defaultdict(lambda: [0, 0, 0])
        for r in runs:
            group = 'no run passed' if not passed[r['task']] else 'some passed'
            for message, reply in r['pairs']:
                kind = S.reply_class(reply, spread, vocab[r['task']])[0]
                for name, value in forms(message).items():
                    cell = table[(group, name, str(value))]
                    cell[0] += 1
                    cell[1] += kind == 'confused'
                    cell[2] += kind == 'requirement'
        print('==', os.path.basename(os.path.dirname(raw.rstrip('/'))), '(messages, confused share, requirement share)')
        for k in sorted(table):
            n, confused, requirement = table[k]
            if n >= 30:
                print(f'   {k[0]:13s} {k[1]:17s} {k[2]:6s} n={n:5d}  confused {confused / n:4.0%}  requirement {requirement / n:4.0%}')


if __name__ == '__main__':
    main()
