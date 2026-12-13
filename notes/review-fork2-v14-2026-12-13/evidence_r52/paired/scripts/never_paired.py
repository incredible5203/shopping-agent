"""Paired test of 'held-back property never asked' and 'heard': per (task, held-back property), the number of the agent's
runs that never asked it (or heard it), train vs sasu_v8; exact sign test over the (task, property) pairs that differ.
Usage: never_paired.py RAW [--validator PREFIX]"""
import argparse, collections, math, os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402


def ordered(message):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()] if m else []


def sign_p(w, l):
    n = w + l
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)


ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('--validator', default='')
args = ap.parse_args()
runs = R.load(args.raw)
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
cnt = collections.defaultdict(lambda: collections.Counter())
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8') or not r['validator'].startswith(args.validator):
        continue
    qs = [ordered(m) for m, _ in r['pairs']]
    for p in held[r['task']]:
        k = (r['task'], p)
        cnt[k][(r['agent'], 'never')] += not any(p in q for q in qs)
        cnt[k][(r['agent'], 'heard')] += p in r['heard']
        cnt[k][(r['agent'], 'runs')] += 1
print(f'== {os.path.basename(os.path.dirname(args.raw.rstrip("/")))}' + (f' on {args.validator}' if args.validator else ' (all runs)'))
for what in ('never', 'heard'):
    for scope in ('all', 'w'):
        groups = collections.defaultdict(list)
        for (t, p), c in cnt.items():
            if c[('train', 'runs')] and c[('sasu_v8', 'runs')]:
                groups['all' if scope == 'all' else family[t][:6]].append(c[('train', what)] - c[('sasu_v8', what)])
        for g, d in sorted(groups.items()):
            hi, lo = sum(x > 0 for x in d), sum(x < 0 for x in d)
            print(f'   {what:5s} {g:6s} (task, property) pairs {len(d):3d}: train minus sasu runs {sum(d):+3d}; train more {hi}, fewer {lo}, sign-p {sign_p(hi, lo):.3f}')
