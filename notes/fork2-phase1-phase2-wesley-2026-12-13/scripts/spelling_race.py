"""Does the wording of a property's name in a question change whether the shopper reveals it? Races 49-52, all agents.

For every question on a task with a known held-back property (the cached run records' held_spread, which are the
names the shoppers' own reveals use): each listed property is related to each held-back property of the task as
  exact      the same words (plural endings and -our/-or aside);
  wider      all of the held-back property's words and more ("shoes closure type" for "closure type");
  spelling   another spelling: the same letters once spaces are dropped, or two neighbouring letters swapped, or
             one letter added or left out (the helper _spelt_alike of arms/build_k.py);
  part       some of its words, not all ("type" for "heel type").
A reply reveals the property when it names its words and is not a stock reply (as scripts/questions.py).
Part 1: questions that list one property. Part 2: the first listed property of longer questions.
Part 3: keys shown in a run that spell another key of the run differently, and held-back properties that have
such a twin among the keys.

usage: python3 -I -B spelling_race.py CACHE_DIR
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import questions as Q  # noqa: E402
import racedata as R  # noqa: E402
import shopper_replies as SR  # noqa: E402

cache = sys.argv[1]


def plain(text):
    text = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(text))
    out = []
    for w in re.findall(r'[a-z0-9]+', text.lower()):
        w = re.sub(r'our$', 'or', w)
        out.append(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w)
    return tuple(out)


def spelt_alike(a, b):
    """the helper of arms/build_k.py (k2, k3), on word tuples"""
    p, q = ''.join(a), ''.join(b)
    if not p or not q:
        return False
    if p == q:
        return True
    if min(len(p), len(q)) < 5 or abs(len(p) - len(q)) > 1 or p[0] != q[0] or re.search('[0-9]', p + q):
        return False
    if len(p) == len(q):
        diff = [i for i in range(len(p)) if p[i] != q[i]]
        return len(diff) == 2 and diff[1] == diff[0] + 1 and p[diff[0]] == q[diff[1]] and p[diff[1]] == q[diff[0]]
    s, l = (p, q) if len(p) < len(q) else (q, p)
    i = next((i for i in range(len(s)) if s[i] != l[i]), len(s))
    return len(s) >= 6 and s[i:] == l[i + 1:]


def relation(label, held):
    a, h = plain(label), plain(held)
    if not a or not h:
        return None
    if a == h or sorted(a) == sorted(h):
        return 'exact'
    if set(h) < set(a):
        return 'wider'
    if spelt_alike(a, h):
        return 'spelling'
    if set(a) & set(h):
        return 'part'
    return None


KINDS = ['revealed', 'no preference', 'pacing', 'confused', 'other']
ORDER = ['exact', 'wider', 'spelling', 'part']
alone = collections.defaultdict(collections.Counter)
first = collections.defaultdict(collections.Counter)
examples = collections.defaultdict(collections.Counter)
twins = collections.Counter()
twin_examples = collections.Counter()
held_twin = collections.Counter()
for race in R.RACES:
    runs, task_keys = pickle.load(open(f'{cache}/ownnamed{race}.pkl', 'rb'))
    meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{cache}/runs{race}.pkl', 'rb'))}
    held_of = {}
    for m in meta.values():
        if m.get('held_spread'):
            held_of[m['task']] = set(m['held_spread'])
    reply_tasks = collections.defaultdict(set)
    for r in runs:
        for q, a, _ in r['msgs']:
            reply_tasks[' '.join(str(a).lower().split())].add(r['task'])
    for task, keys in task_keys.items():
        ks = sorted(k for k in keys if k)
        pairs = [(a, b) for i, a in enumerate(ks) for b in ks[i + 1:] if a != b and sorted(a) != sorted(b) and spelt_alike(a, b)]
        twins['tasks'] += 1
        twins['tasks with keys that spell another key differently'] += bool(pairs)
        for a, b in pairs:
            twin_examples[(' '.join(a), ' '.join(b))] += 1
        for h in held_of.get(task, ()):
            hp = plain(h)
            held_twin['held-back properties'] += 1
            alike = [k for k in ks if k != hp and sorted(k) != sorted(hp) and spelt_alike(k, hp)]
            wider = [k for k in ks if set(hp) < set(k)]
            held_twin['with a key that spells it differently'] += bool(alike)
            held_twin['with a key that holds its words and more'] += bool(wider)
    for r in runs:
        held = held_of.get(r['task'])
        if not held:
            continue
        for q, a, _ in r['msgs']:
            props = Q.listed(q)
            if not props:
                continue
            stock = len(reply_tasks[' '.join(str(a).lower().split())]) >= 5
            aw = Q.words(a)
            related = sorted((ORDER.index(relation(props[0], h)), h) for h in held if relation(props[0], h))
            if related:                      # the nearest held-back property of the task: exact before wider, spelling, part
                rel, h = ORDER[related[0][0]], related[0][1]
                revealed = (not stock) and Q.words(h) <= aw
                kind = Q.reply_kind(str(a), revealed, SR.generic_class)
                table = alone if len(props) == 1 else first
                table[rel]['questions'] += 1
                table[rel][kind] += 1
                if rel != 'exact':
                    examples[rel][(props[0], h, 'revealed' if revealed else 'not')] += 1
for title, table in (('1. questions that list one property', alone), ('2. the first listed property of questions that list two or more', first)):
    print(title)
    print('   how the question names the held-back property     questions   ' + ''.join(f'{k:>15s}' for k in KINDS))
    for rel in ('exact', 'wider', 'spelling', 'part'):
        c = table[rel]
        if c['questions']:
            print(f"   {rel:48s} {c['questions']:8d}   " + ''.join(f"{c[k] / c['questions']:15.0%}" for k in KINDS))
    print()
for rel in ('spelling', 'wider', 'part'):
    print(f'   {rel}: the most frequent (asked, held-back property, outcome)')
    for (p, h, out), n in examples[rel].most_common(16):
        print(f'      {n:4d}x  asked {p!r:36s} held back {h!r:24s} {out}')
print('\n3. spellings among the keys shown')
print('  ', dict(twins))
for (a, b), n in twin_examples.most_common(25):
    print(f'      {n:3d} tasks  {a!r:36s} {b!r}')
print('  ', dict(held_twin))
