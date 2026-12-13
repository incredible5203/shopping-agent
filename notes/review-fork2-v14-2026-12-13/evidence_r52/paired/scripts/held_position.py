"""Where each held-back property sits in an agent's questions: never asked / asked only behind another property /
listed first in some question; and heard. Ordered parse = race_process_probe.asked_properties' regex with the listed
order kept. Per agent and world, passable and all tasks. Usage: held_position.py RAW [--validator PREFIX]"""
import argparse, collections, os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402


def ordered(message):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()] if m else []


ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('--validator', default='')
ap.add_argument('--agents', nargs='*', default=['train', 'sasu_v8'])
args = ap.parse_args()
runs = R.load(args.raw)
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
print(f'== {os.path.basename(os.path.dirname(args.raw.rstrip("/")))}' + (f' on {args.validator}' if args.validator else ' (all runs)'))
tab = collections.defaultdict(collections.Counter)
for r in runs:
    if r['agent'] not in args.agents or not r['validator'].startswith(args.validator):
        continue
    qs = [ordered(m) for m, _ in r['pairs']]
    for p in held[r['task']]:
        pos = [q.index(p) for q in qs if p in q]
        where = 'never asked' if not pos else 'listed first' if min(pos) == 0 else 'only behind another'
        for key in ((r['agent'], 'all'), (r['agent'], family[r['task']][:6])):
            tab[key]['pairs'] += 1
            tab[key][where] += 1
            tab[key]['heard'] += p in r['heard']
            tab[key][where + ' & heard'] += p in r['heard']
for key in sorted(tab):
    c = tab[key]
    n = c['pairs']
    print(f'   {key[0]:8s} {key[1]:6s} pairs {n:4d}  never {c["never asked"] / n:5.1%}  behind {c["only behind another"] / n:5.1%}  '
          f'first {c["listed first"] / n:5.1%}  heard {c["heard"] / n:5.1%}   heard|first {c["listed first & heard"] / max(1, c["listed first"]):5.1%}  '
          f'heard|behind {c["only behind another & heard"] / max(1, c["only behind another"]):5.1%}')
