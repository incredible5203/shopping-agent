"""Held-back property listed first in a question but the reply did not state it: the reply class and question width,
train vs sasu_v8, by world. Usage: first_not_heard.py RAW"""
import collections, os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402


def ordered(message):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()] if m else []


runs = R.load(sys.argv[1])
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
spread = R.S.reply_spread(runs)
c = collections.defaultdict(collections.Counter)
ex = collections.defaultdict(list)
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8'):
        continue
    for (m, rep), k in zip(r['pairs'], r['classes']):
        q = ordered(m)
        if q and q[0] in held[r['task']]:
            _, props = R.S.reply_class(rep, spread, vocab[r['task']])
            got = k == 'requirement' and q[0] in props
            key = (r['agent'], family[r['task']][:6])
            c[key]['first-listed held questions'] += 1
            c[key]['stated'] += got
            if not got:
                c[key][f'not stated: {k} (width {min(len(q), 3)}{"+" if len(q) >= 3 else ""})'] += 1
                if len(ex[key]) < 8:
                    ex[key].append(f'{r["task"]} {m[:90]} -> [{k}] {rep[:90]}')
for key in sorted(c):
    print(key, dict(c[key]))
    for e in ex[key]:
        print('      ', e)
