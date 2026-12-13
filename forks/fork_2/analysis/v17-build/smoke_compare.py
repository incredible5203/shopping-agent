"""Task-by-task comparison of two smokes: the replica run and the four-goal basket run of each version.

Usage (from forks/fork_2): python3 -I -B analysis/v17-build/smoke_compare.py OLD_REPLICA NEW_REPLICA OLD_BASKET NEW_BASKET
"""
import json
import sys


def replica(run):
    out = {}
    for line in open(f'eval/{run}/episodes.jsonl'):
        e = json.loads(line)
        v = e.get('verdict') or {}
        lines = [x['id'] for o in e.get('orders') or [] for x in o.get('lines') or []]
        out[e['task']] = (v.get('category'), lines, bool(e.get('declines')))
    return out


def basket(run):
    out = {}
    for line in open(f'eval/{run}/episodes.jsonl'):
        e = json.loads(line)
        v = e.get('verdict') or {}
        for d in v.get('details') or []:
            for p in d.get('parts') or []:
                out[p['task']] = (p.get('category'), e['task'], d.get('declined'))
    return out


def main():
    old_r, new_r, old_b, new_b = sys.argv[1:5]
    a, b = replica(old_r), replica(new_r)
    print(f'replica: {old_r} correct {sum(v[0] == "correct" for v in a.values())}/{len(a)}, '
          f'{new_r} correct {sum(v[0] == "correct" for v in b.values())}/{len(b)}')
    for t in sorted(set(a) | set(b)):
        x, y = a.get(t), b.get(t)
        if (x and x[0]) != (y and y[0]):
            kind = 'LOST' if x and x[0] == 'correct' else 'gained' if y and y[0] == 'correct' else 'changed'
            print(f'  {kind:<7} {t}: {x} -> {y}')
    a, b = basket(old_b), basket(new_b)
    print(f'baskets: {old_b} goals correct {sum(v[0] == "correct" for v in a.values())}/{len(a)}, '
          f'{new_b} goals correct {sum(v[0] == "correct" for v in b.values())}/{len(b)}')
    for t in sorted(set(a) | set(b)):
        x, y = a.get(t), b.get(t)
        if (x and x[0]) != (y and y[0]):
            kind = 'LOST' if x and x[0] == 'correct' else 'gained' if y and y[0] == 'correct' else 'changed'
            print(f'  {kind:<7} {t}: {x} -> {y}')


if __name__ == '__main__':
    main()
