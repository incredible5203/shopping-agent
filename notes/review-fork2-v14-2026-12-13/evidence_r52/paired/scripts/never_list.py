"""List (task, held-back property) pairs where train's and sasu_v8's never-asked counts differ, with what each asked
in its first message. Usage: never_list.py RAW"""
import collections, os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402


def ordered(message):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()] if m else []


runs = R.load(sys.argv[1])
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
for t, g in sorted(by_task.items()):
    for p in sorted(held[t]):
        n = {}
        asked = collections.defaultdict(list)
        for a in ('train', 'sasu_v8'):
            rs = [r for r in g if r['agent'] == a]
            n[a] = sum(not any(p in ordered(m) for m, _ in r['pairs']) for r in rs)
            for r in rs:
                asked[a].append(' / '.join(','.join(ordered(m)) or '(other)' for m, _ in r['pairs']))
        if n['train'] != n['sasu_v8']:
            print(f"{t} {family[t][:6]} {shape[t]:7s} held '{p}': never train {n['train']} sasu {n['sasu_v8']}")
            for a in ('train', 'sasu_v8'):
                for s in asked[a]:
                    print(f'      {a:8s} {s[:170]}')
