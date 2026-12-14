"""The tables of analysis.md, section 4 and 6, as markdown, from the run pickles of build_runs.py.

usage: python3 -I -B tables.py CACHE RACES            (agents: XING, sasu_v8, train)
"""
import collections
import pickle
import re
import statistics
import sys

sys.dont_write_bytecode = True
cache, races = sys.argv[1], [int(x) for x in sys.argv[2].split(',')]
A = ('XING', 'sasu_v8', 'train')
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
by = collections.defaultdict(list)
lim = collections.defaultdict(int)
for r in runs:
    by[(r['race'], r['task'])].append(r)
    lim[(r['race'], r['task'])] = max(lim[(r['race'], r['task'])], r['steps'])
PACING = re.compile(r"one (?:at a time|thing at a time|question at a time|by one)|single file|single (?:matter|item|question|thing|query|enquiry)|(?:just|only) (?:the )?(?:one|a single|the first|the next)|on its own|one (?:thing|matter|question|query) (?:at|per|now|each)|"
                    r"don't stack|not stack|stack your|hold (?:back )?the (?:rest|others)|hold the rest|separate your|space (?:out|them)|between questions|each as it comes|first (?:matter|question|thing|one)|"
                    r"in order|slow down|take it gently|per round|one in front|queue|too many (?:questions|sails|things)|before the second|crowded plate|too much at once|all at once", re.I)
CONFUSED = re.compile(r"haven't a clue|what you meant|what you're getting at|give it (?:me )?(?:another go|again)|puzzle out|slipped through|didn't (?:catch|follow|quite)|did not (?:catch|follow)|lost me|"
                      r"make (?:head|sense)|beyond me|over my head|can't make out|couldn't make out|say (?:it|that) again|run that by me|not sure what you|don't (?:follow|understand)|do not (?:follow|understand)|rephrase|come again|"
                      r"what do you mean|mean by that|not following|simpler", re.I)
CAP = {'w-4b2b46': True, 'w-0a1d70': True, 'w-8e8aeb': True, 'w-b8a5cf': True, 'w-ee5000': True}   # from calls_by_world.out
pct = lambda a, b: f'{100 * a / b:.0f}%' if b else '-'


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    if not m:
        return []
    return [p for p in (x.strip(' ,.?').lower() for x in re.split(r',|\bor\b|\band\b|/', m.group(1))) if p]


sel = lambda a, pred=lambda r: True: [r for r in runs if r['agent'] == a and pred(r)]
P = lambda g: sum(r['passed'] for r in g)
worlds = sorted({(r['race'], r['world']) for r in runs})
print('### T1. The nine worlds\n')
print('| Race | World | Budget | Shopper | Price-cap search | Tasks of one item | Harvested agents | XING | `sasu_v8` | `train` | XING − source | `train` − source |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|')
tot = collections.Counter()
for n, w in worlds:
    g = [r for r in runs if r['world'] == w]
    lists = [m for r in g for m in r['msgs'] if len(listed(m['text'])) >= 2]
    allq = [m for r in g for m in r['msgs'] if listed(m['text'])]
    paced = sum(bool(PACING.search(m['reply'])) and not CONFUSED.search(m['reply']) for m in lists) / max(len(lists), 1)
    conf = sum(bool(CONFUSED.search(m['reply'])) for m in allq) / max(len(allq), 1)
    kind = f'pacing ({paced:.0%} of lists)' if paced > conf else f'confusion ({conf:.0%} of messages)'
    tasks = {r['task']: r for r in g}
    x, s, t = (P(sel(a, lambda r: r['world'] == w)) for a in A)
    b = g[0]['budget']
    tot[(b, 'x')] += x - s
    tot[(b, 't')] += t - s
    tot[(b, 'n')] += 1
    print(f"| {n} | {w[:8]} | {b} | {kind} | {'yes' if CAP.get(w[:8]) else 'no'} | {sum(1 for v in tasks.values() if v['shape'] == 'one')} of {len(tasks)} | {len({r['agent'] for r in g})} | {x} | {s} | {t} | {x - s:+d} | {t - s:+d} |")
for b in sorted({k[0] for k in tot}):
    print(f"| | **budget {b}: {tot[(b, 'n')]} worlds** | | | | | | | | | **{tot[(b, 'x')]:+d}** | **{tot[(b, 't')]:+d}** |")

print('\n### T2. Passes by budget, shape and step limit\n')
print('| | XING | `sasu_v8` | `train` | XING − source | `train` − source |')
print('|---|---|---|---|---|---|')
L = lambda r: lim[(r['race'], r['task'])]
rows = [('All runs', lambda r: True), ('Budget of two', lambda r: r['budget'] == 2), ('Budget of three', lambda r: r['budget'] == 3),
        ('One item, budget of two', lambda r: r['shape'] == 'one' and r['budget'] == 2), ('One item, budget of three', lambda r: r['shape'] == 'one' and r['budget'] == 3),
        ('Several items, budget of two', lambda r: r['shape'] != 'one' and r['budget'] == 2), ('Several items, budget of three', lambda r: r['shape'] != 'one' and r['budget'] == 3),
        ('Step limit under 60, budget of two', lambda r: L(r) < 60 and r['budget'] == 2), ('Step limit under 60, budget of three', lambda r: L(r) < 60 and r['budget'] == 3),
        ('Step limit 60 or more, budget of two', lambda r: L(r) >= 60 and r['budget'] == 2), ('Step limit 60 or more, budget of three', lambda r: L(r) >= 60 and r['budget'] == 3)]
for name, pred in rows:
    c = [sel(a, pred) for a in A]
    print(f"| {name} | {P(c[0])} of {len(c[0])} | {P(c[1])} of {len(c[1])} | {P(c[2])} of {len(c[2])} | {P(c[0]) - P(c[1]):+d} | {P(c[2]) - P(c[1]):+d} |")

print('\n### T3. By number of items: passes, and steps left at the end (median; share of endings with 10 or more left)\n')
bucket = lambda r: min(max(r['items'], 1), 4)
for title, pred in (('all worlds', lambda r: True), ('budget of two', lambda r: r['budget'] == 2), ('budget of three', lambda r: r['budget'] == 3)):
    print(f'**{title}**\n')
    print('| Items | Tasks | XING | `sasu_v8` | `train` |')
    print('|---|---|---|---|---|')
    for k in (1, 2, 3, 4):
        tasks = {(r['race'], r['task']) for r in runs if bucket(r) == k and pred(r)}
        cells = []
        for a in A:
            g = [r for r in sel(a) if (r['race'], r['task']) in tasks]
            done = [r for r in g if r['term'] in ('placed_order', 'declined')]
            left = [lim[(r['race'], r['task'])] - r['steps'] for r in done]
            cells.append(f"{P(g)} of {len(g)}; {statistics.median(left) if left else 0:.1f} left, {pct(sum(x >= 10 for x in left), len(left))}")
        print(f"| {'4 or more' if k == 4 else k} | {len(tasks)} | " + ' | '.join(cells) + ' |')
    print()

print('### T4. Outcomes and endings, per race\n')
print('| Race | Agent | Passed | Declined | Stopped by the validator | Request not met | Not the best option | Process requirement missed |')
print('|---|---|---|---|---|---|---|---|')
for n in races + ['all']:
    for a in A:
        g = sel(a, (lambda r: True) if n == 'all' else (lambda r, n=n: r['race'] == n))
        cc = collections.Counter(r['category'] for r in g if not r['passed'])
        print(f"| {'51 to 53' if n == 'all' else n} | {a} | {P(g)} | {sum(r['term'] == 'declined' for r in g)} | {sum(r['term'] not in ('placed_order', 'declined') for r in g)} | {cc['request_not_met']} | {cc['not_the_best_option']} | {cc['process_requirement_missed']} |")

print('\n### T5. Declines by what the cart held, and steps left\n')
print('| Races | Agent | Declines | Cart empty / short / complete | Declines on a task another run passed by ordering | Declines with 10 or more steps left | Steps left at a decline with a short cart (median) |')
print('|---|---|---|---|---|---|---|')


def state(r):
    last = dict(r['carts'][-1][2]) if r['carts'] else {}
    return 'empty' if not last else ('short' if len(last) < max(r['items'], 1) else 'complete')


for n in [53, 'all']:
    for a in A:
        d = [r for r in sel(a, (lambda r: True) if n == 'all' else (lambda r, n=n: r['race'] == n)) if r['term'] == 'declined']
        c = collections.Counter(state(r) for r in d)
        wrong = sum(1 for r in d if any(x['passed'] and x['term'] == 'placed_order' for x in by[(r['race'], r['task'])]))
        late = sum(1 for r in d if lim[(r['race'], r['task'])] - r['steps'] >= 10)
        short = [lim[(r['race'], r['task'])] - r['steps'] for r in d if state(r) == 'short']
        print(f"| {'51 to 53' if n == 'all' else n} | {a} | {len(d)} | {c['empty']} / {c['short']} / {c['complete']} | {wrong} | {late} ({pct(late, len(d))}) | {statistics.median(short) if short else 0:.1f} |")

print('\n### T6. The interview\n')
print('| Budget, shape | Agent | Commonest question sizes of a run | Held-back properties heard | Its first listing: first place of message 1 / later in message 1 / message 2 / message 3 / never | Heard when first listed in message 2 / message 3 |')
print('|---|---|---|---|---|---|')
words = lambda s: set(re.findall(r'[a-z0-9]+', str(s).lower()))
for budget in (2, 3):
    for shape in ('one', 'several'):
        for a in A:
            g = sel(a, lambda r: r['budget'] == budget and r['shape'] == shape)
            pat = collections.Counter('-'.join(str(min(len(listed(m['text'])), 9)) for m in r['msgs']) for r in g if r['msgs'])
            where, heard = collections.Counter(), collections.Counter()
            for r in g:
                for h in r['held_spread']:
                    hw = words(h)
                    slot = 'never'
                    for i, m in enumerate(r['msgs']):
                        props = listed(m['text'])
                        k = next((j for j, p in enumerate(props) if hw and hw <= words(p)), None)
                        if k is not None:
                            slot = ('p1' if k == 0 else 'm1') if i == 0 else ('m2' if i == 1 else 'm3')
                            break
                    where[slot] += 1
                    heard[slot] += h in r['heard_spread']
            n = sum(where.values())
            print(f"| {budget}, {'one item' if shape == 'one' else 'several'} | {a} | " + ', '.join(f'{k} ({v})' for k, v in pat.most_common(3))
                  + f" | {pct(sum(heard.values()), n)} of {n} | " + ' / '.join(pct(where[s], n) for s in ('p1', 'm1', 'm2', 'm3', 'never'))
                  + f" | {pct(heard['m2'], where['m2'])} of {where['m2']} / {pct(heard['m3'], where['m3'])} of {where['m3']} |")

print('\n### T7. The same tasks, where XING led with one property in every run (tasks that hold back a property)\n')
print('| Budget, shopper, shape | Tasks | XING: heard | XING: passed | `sasu_v8`: heard | `sasu_v8`: passed |')
print('|---|---|---|---|---|---|')
kindw = {}
for n, w in worlds:
    g = [r for r in runs if r['world'] == w]
    lists = [m for r in g for m in r['msgs'] if len(listed(m['text'])) >= 2]
    allq = [m for r in g for m in r['msgs'] if listed(m['text'])]
    paced = sum(bool(PACING.search(m['reply'])) and not CONFUSED.search(m['reply']) for m in lists) / max(len(lists), 1)
    conf = sum(bool(CONFUSED.search(m['reply'])) for m in allq) / max(len(allq), 1)
    kindw[w] = 'pacing' if paced > conf else 'confusion'
agg = collections.defaultdict(lambda: [0] * 9)
for key, g in by.items():
    x = [r for r in g if r['agent'] == 'XING' and r['msgs'] and r['held_spread']]
    s = [r for r in g if r['agent'] == 'sasu_v8']
    if not x or not s or not all(len(listed(r['msgs'][0]['text'])) == 1 for r in x):
        continue
    for k in ((x[0]['budget'], kindw[x[0]['world']], x[0]['shape']), (x[0]['budget'], 'all', x[0]['shape'])):
        c = agg[k]
        c[0] += 1
        for r in x:
            c[1] += len(r['held_spread'] & r['heard_spread']); c[2] += len(r['held_spread']); c[3] += r['passed']; c[4] += 1
        for r in s:
            c[5] += len(r['held_spread'] & r['heard_spread']); c[6] += len(r['held_spread']); c[7] += r['passed']; c[8] += 1
for k in sorted(agg):
    c = agg[k]
    print(f"| {k[0]}, {k[1]}, {'one item' if k[2] == 'one' else 'several'} | {c[0]} | {pct(c[1], c[2])} of {c[2]} | {c[3]} of {c[4]} | {pct(c[5], c[6])} of {c[6]} | {c[7]} of {c[8]} |")
