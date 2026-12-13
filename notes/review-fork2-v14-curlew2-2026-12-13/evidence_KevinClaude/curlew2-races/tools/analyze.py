"""Curlew2 against sasu_v8 and against train, task-paired, one race at a time.

Usage: python3 -I analyze.py RACE (r50|r51|r52)  -> prints tables; writes out/RACE_metrics.json (per-task values)

Every comparison is task-paired: each agent's runs on a task are averaged (its two validator runs share the
shopper's reply draw, so they are not independent), the per-task difference is taken, and reported with a 95%
task-bootstrap interval (10,000 resamples) and an exact two-sided sign test over tasks that differ.
Race 51 train: only the validator run on hotkey prefix 5CAQA (the other run had a model-credit outage).
Definitions of questions, reply classes, held-back properties, item count, accepted listings: lib.py.
"""
import collections
import json
import re
import sys

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import lib  # noqa: E402

RACE = sys.argv[1]
OUT = f'{lib.BASE}/out'
NAMES = {'C': 'Curlew2', 'S': 'sasu_v8', 'T': 'train'}
VERSION = {'r50': 'train v1 (fork_2 v0)', 'r51': 'train v2 (fork_2 v8), 5CAQA run only', 'r52': 'train v3 (fork_2 v13)'}

runs, by_task, task, pool, pacing_worlds = lib.prep(RACE)
allruns = lib.load(RACE, with_nofb=True)
for r in allruns:
    r['who'] = lib.who(RACE, r)
mine = {k: [r for r in runs if r['who'] == k] for k in 'CST'}
mine_all = {k: [r for r in allruns if r['who'] == k] for k in 'CST'}
metrics = {}  # name -> {agent: {task: value}}


def words(p):
    return {w[:-1] if len(w) > 3 and w.endswith('s') else w for w in re.findall(r'[a-z0-9]+', p.lower())}


def loose(q, h):
    a, b = words(q), words(h)
    return bool(a) and bool(b) and (a <= b or b <= a)


def names_any(props, held):
    return {h for h in held if any(loose(q, h) for q in props)}


def shape(r):
    return task.get(r['task'], {}).get('shape', 'unknown')


def put(name, k, fn, cond=None, src=None):
    metrics.setdefault(name, {})[k] = lib.per_task((src or mine)[k], fn, cond)


def compare(name, pct=False, digits=2, label=None, pairs=(('C', 'S'), ('C', 'T'))):
    out = []
    for a, b in pairs:
        A, B = metrics[name].get(a, {}), metrics[name].get(b, {})
        res = lib.paired(A, B) if A and B else None
        out.append(f'    {NAMES[a]} vs {NAMES[b]:8s} {lib.fmt(res, pct=pct, digits=digits)}')
        metrics.setdefault('_paired', {})[f'{name}|{a}{b}'] = res
    print(f'  {label or name}')
    print('\n'.join(out))


print(f'==== {RACE}: field {len({r["agent"] for r in runs})} agents with feedback, {len(runs)} runs; tasks {len(task)}; '
      f'train = {VERSION[RACE]}')
print(f'  runs with feedback: Curlew2 {len(mine["C"])}, sasu_v8 {len(mine["S"])}, train {len(mine["T"])};'
      f' verdicts: {len(mine_all["C"])}, {len(mine_all["S"])}, {len(mine_all["T"])}')
print(f'  pacing worlds (a pacing reply pool exists): {sorted(pacing_worlds)} of {sorted({t["world"] for t in task.values()})}')
shapes = collections.Counter(t['shape'] for t in task.values())
print(f'  task item count: {dict(shapes)}; tasks passable {sum(t["passable"] for t in task.values())}, '
      f'passable by an order {sum(t["passable_order"] for t in task.values())}; tasks with a held-back property '
      f'{sum(bool(t["held"]) for t in task.values())}')

# ============================================================================ 1. passes
print('\n## 1. Passes (share of runs; task-paired)')
for k in 'CST':
    put('pass', k, lambda r: float(r['passed']), src=mine_all)
    put('pass_one', k, lambda r: float(r['passed']), cond=lambda r: shape(r) == 'one', src=mine_all)
    put('pass_several', k, lambda r: float(r['passed']), cond=lambda r: shape(r) == 'several', src=mine_all)
for k in 'CST':
    rs = mine_all[k]
    print(f'  {NAMES[k]:8s} passed {sum(r["passed"] for r in rs)}/{len(rs)}; one-item {sum(r["passed"] for r in rs if shape(r) == "one")}/'
          f'{sum(shape(r) == "one" for r in rs)}; several-item {sum(r["passed"] for r in rs if shape(r) == "several")}/{sum(shape(r) == "several" for r in rs)}')
for k in 'CST':
    put('pass (pacing worlds)', k, lambda r: float(r['passed']), cond=lambda r: task.get(r['task'], {}).get('world') in pacing_worlds, src=mine_all)
    put('pass (non-pacing worlds)', k, lambda r: float(r['passed']), cond=lambda r: task.get(r['task'], {}).get('world') not in pacing_worlds, src=mine_all)
    put('held heard share (pacing worlds)', k, lambda r: len(r['heard'] & task[r['task']]['held']) / len(task[r['task']]['held']), cond=lambda r: task[r['task']]['held'] and r['world'] in pacing_worlds)
    put('held heard share (non-pacing worlds)', k, lambda r: len(r['heard'] & task[r['task']]['held']) / len(task[r['task']]['held']), cond=lambda r: task[r['task']]['held'] and r['world'] not in pacing_worlds)
compare('pass', pct=True, label='all tasks')
compare('pass (pacing worlds)', pct=True)
if metrics['pass (non-pacing worlds)'].get('C'):
    compare('pass (non-pacing worlds)', pct=True)
compare('pass_one', pct=True, label='one-item tasks')
compare('pass_several', pct=True, label='several-item tasks')

# ============================================================================ 2. failure categories


def fcat(r):
    c = r.get('cat')
    if r['passed']:
        return 'passed'
    if c == 'request_not_met':
        return 'wrong item ordered' if r['term'] == 'placed_order' else 'wrong decline' if r['term'] == 'declined' else 'request_not_met, no order'
    if c == 'process_requirement_missed':
        return 'process miss'
    if c == 'did_not_finish' or r['term'] == 'no_final_order':
        return 'did not finish'
    return c or 'unknown'


CATS = ['passed', 'wrong item ordered', 'wrong decline', 'process miss', 'not_the_best_option', 'did not finish', 'needs_not_found',
        'changes_missed']
print('\n## 2. Failure categories (runs)')
print('  ' + ' ' * 10 + ''.join(f'{c[:18]:>20s}' for c in CATS))
for k in 'CST':
    c = collections.Counter(fcat(r) for r in mine[k])
    print(f'  {NAMES[k]:10s}' + ''.join(f'{c.get(x, 0):20d}' for x in CATS) + (f'   other {dict((a, b) for a, b in c.items() if a not in CATS)}' if set(c) - set(CATS) else ''))
for shp in ('one', 'several'):
    for k in 'CST':
        c = collections.Counter(fcat(r) for r in mine[k] if shape(r) == shp)
        print(f'  {NAMES[k]:8s} {shp:8s}' + ''.join(f'{c.get(x, 0):20d}' for x in CATS))
pm = collections.Counter((fcat(r), r['term']) for k in 'CST' for r in mine[k] if fcat(r) == 'process miss')
print(f'  process misses by ending (all three agents): {dict(pm)}')
for x in ['wrong item ordered', 'wrong decline', 'process miss', 'not_the_best_option']:
    for k in 'CST':
        put('cat:' + x, k, lambda r, x=x: float(fcat(r) == x))
    compare('cat:' + x, pct=True, label=f'share of runs: {x}')

# ============================================================================ 3. first divergence


def how_asked(r, prop):
    forms = [e['props'] for e in r['msgs'] if e['props']]
    if any(len(f) == 1 and loose(f[0], prop) for f in forms):
        return 'alone'
    return 'in a stack' if any(any(loose(p, prop) for p in f) for f in forms) else 'never'


def stage(r):
    t = task[r['task']]
    passers = [x for x in by_task[r['task']] if x['passed'] and x is not r]
    if not passers:
        return None
    usual = {p for p in t['held'] if sum(p in x['heard'] for x in passers) * 2 > len(passers)}
    lacking = sorted(usual - r['heard'])
    placed = r['term'] == 'placed_order'
    order = {i for i, q in r['order']}
    if lacking:
        worst = sorted({how_asked(r, p) for p in lacking}, key=['never', 'in a stack', 'alone'].index)[0]
        return ('dialogue', f'asked {worst}')
    if not placed and any(x['term'] == 'placed_order' for x in passers):
        acc = t['accepted']
        reach = ('carted' if set(r['carted']) & acc else 'opened' if set(r['opened']) & acc else 'shown' if set(r['seen']) & acc else 'never shown')
        return ('ending', f'declined; accepted listing {reach}')
    if not placed:
        return ('ending', 'declined where passing runs declined too')
    if not any(x['term'] == 'placed_order' for x in passers):
        return ('choice', 'ordered where the field passed by declining')
    if json.dumps(sorted(order)) in t['passed_orders']:
        return ('same order', r.get('cat'))
    return ('choice', 'order holds an accepted listing' if order & t['accepted'] else 'no accepted listing in the order')


print('\n## 3. First divergence stage, failed runs on passable tasks')
STAGES = ['dialogue', 'choice', 'ending', 'same order']
for k in 'CST':
    rs = [r for r in mine[k] if task[r['task']]['passable']]
    st = collections.Counter()
    det = collections.Counter()
    for r in rs:
        if r['passed']:
            continue
        s = stage(r)
        st[s[0]] += 1
        det[s] += 1
    print(f'  {NAMES[k]:8s} runs on passable tasks {len(rs)}, failed {sum(not r["passed"] for r in rs)}: ' + ', '.join(f'{s} {st.get(s, 0)}' for s in STAGES))
    for s in STAGES:
        part = [(d, n) for d, n in det.items() if d[0] == s]
        if part:
            print(f'      {s:10s} ' + '; '.join(f'{d[1]} {n}' for d, n in sorted(part, key=lambda x: -x[1])))
for s in STAGES:
    for k in 'CST':
        put('stage:' + s, k, lambda r, s=s: float((not r['passed']) and stage(r)[0] == s), cond=lambda r: task[r['task']]['passable'])
    compare('stage:' + s, pct=True, label=f'share of runs on passable tasks failing first at: {s}')

# ============================================================================ 4. dialogue
print('\n## 4. Dialogue')


def qs(r):
    return [e for e in r['msgs'] if e['props']]


for k in 'CST':
    put('messages', k, lambda r: float(len(r['msgs'])))
    put('questions', k, lambda r: float(len(qs(r))))
    put('props/question', k, lambda r: (sum(len(e['props']) for e in qs(r)) / len(qs(r))) if qs(r) else None)
    put('stacked share', k, lambda r: (sum(len(e['props']) > 1 for e in qs(r)) / len(qs(r))) if qs(r) else None)
    put('distinct props (several)', k, lambda r: float(len({p for e in qs(r) for p in e['props']})), cond=lambda r: shape(r) == 'several')
    put('distinct props (one)', k, lambda r: float(len({p for e in qs(r) for p in e['props']})), cond=lambda r: shape(r) == 'one')
    put('items named (several)', k, lambda r: float(len({e['item'] for e in qs(r) if e['item']})), cond=lambda r: shape(r) == 'several')
    hb = lambda r: task[r['task']]['held']  # noqa: E731
    put('held named exact', k, lambda r: len({h for h in hb(r) if any(h in e['props'] for e in qs(r))}) / len(hb(r)), cond=lambda r: hb(r))
    put('held named loose', k, lambda r: len(names_any([p for e in qs(r) for p in e['props']], hb(r))) / len(hb(r)), cond=lambda r: hb(r))
    put('held never asked (run has one)', k, lambda r: float(bool(hb(r) - names_any([p for e in qs(r) for p in e['props']], hb(r)))), cond=lambda r: hb(r))
    put('held heard share', k, lambda r: len(r['heard'] & hb(r)) / len(hb(r)), cond=lambda r: hb(r))
    put('held all heard', k, lambda r: float(hb(r) <= r['heard']), cond=lambda r: hb(r))
    put('questions naming held', k, lambda r: (sum(bool(names_any(e['props'], hb(r))) for e in qs(r)) / len(qs(r))) if qs(r) else None, cond=lambda r: hb(r))
    for cls in ['requirement', 'no preference', 'confused', 'pacing']:
        put('reply:' + cls, k, lambda r, cls=cls: (sum(e['rclass'] == cls for e in r['msgs']) / len(r['msgs'])) if r['msgs'] else None)
        put('reply:' + cls + ' (pacing worlds)', k, lambda r, cls=cls: (sum(e['rclass'] == cls for e in r['msgs']) / len(r['msgs'])) if r['msgs'] else None,
            cond=lambda r: r['world'] in pacing_worlds)
        put('reply:' + cls + ' (non-pacing worlds)', k, lambda r, cls=cls: (sum(e['rclass'] == cls for e in r['msgs']) / len(r['msgs'])) if r['msgs'] else None,
            cond=lambda r: r['world'] not in pacing_worlds)
    put('requirements heard (count)', k, lambda r: float(sum(e['rclass'] == 'requirement' for e in r['msgs'])))
for name, kw in [('messages', {}), ('questions', {}), ('props/question', {}), ('stacked share', {'pct': True}),
                 ('distinct props (one)', {}), ('distinct props (several)', {}), ('items named (several)', {}),
                 ('held named exact', {'pct': True}), ('held named loose', {'pct': True}), ('held never asked (run has one)', {'pct': True}),
                 ('questions naming held', {'pct': True}), ('held heard share', {'pct': True}), ('held all heard', {'pct': True}),
                 ('requirements heard (count)', {})]:
    compare(name, **kw)
for shp in ('one', 'several'):
    for k in 'CST':
        hb = lambda r: task[r['task']]['held']  # noqa: E731
        put(f'held named loose ({shp})', k, lambda r: len(names_any([p for e in qs(r) for p in e['props']], hb(r))) / len(hb(r)), cond=lambda r, shp=shp: hb(r) and shape(r) == shp)
        put(f'held heard share ({shp})', k, lambda r: len(r['heard'] & hb(r)) / len(hb(r)), cond=lambda r, shp=shp: hb(r) and shape(r) == shp)
        put(f'held all heard ({shp})', k, lambda r: float(hb(r) <= r['heard']), cond=lambda r, shp=shp: hb(r) and shape(r) == shp)
        put(f'pass, task has held-back ({shp})', k, lambda r: float(r['passed']), cond=lambda r, shp=shp: hb(r) and shape(r) == shp)
        put(f'pass, no held-back ({shp})', k, lambda r: float(r['passed']), cond=lambda r, shp=shp: not hb(r) and shape(r) == shp)
    for name in ['held named loose', 'held heard share', 'held all heard', 'pass, task has held-back', 'pass, no held-back']:
        compare(f'{name} ({shp})', pct=True)
print('  -- question width and reply class by message position (runs pooled; events)')
for k in 'CST':
    rows = []
    for idx in range(3):
        ev = [r['msgs'][idx] for r in mine[k] if len(r['msgs']) > idx]
        if not ev:
            continue
        n = len(ev)
        c = collections.Counter(e['rclass'] for e in ev)
        rows.append(f"msg{idx + 1}: n={n} width {sum(len(e['props']) for e in ev) / n:.2f} req {c['requirement'] / n:.0%} nopref {c['no preference'] / n:.0%} conf {c['confused'] / n:.0%} pace {c['pacing'] / n:.0%}")
    print(f'    {NAMES[k]:8s} ' + ' | '.join(rows))
print('  -- reply class by question width (whole field, questions only; events)')
for wt, cond in (('pacing worlds', lambda r: r['world'] in pacing_worlds), ('non-pacing worlds', lambda r: r['world'] not in pacing_worlds)):
    for shp in ('one', 'several'):
        tab = collections.defaultdict(collections.Counter)
        for r in runs:
            if not cond(r) or shape(r) != shp:
                continue
            for e in r['msgs']:
                if e['props']:
                    w = len(e['props'])
                    b = '1' if w == 1 else '2' if w == 2 else '3' if w == 3 else '4-5' if w <= 5 else '6+'
                    tab[b][e['rclass']] += 1
        if tab:
            print(f'    {wt:17s} {shp:7s} ' + ' | '.join(f"w{b}: n={sum(c.values())} req {c['requirement'] / sum(c.values()):.0%} conf {c['confused'] / sum(c.values()):.0%} pace {c['pacing'] / sum(c.values()):.0%}" for b, c in sorted(tab.items())))
compare('held heard share (pacing worlds)', pct=True)
if metrics['held heard share (non-pacing worlds)'].get('C'):
    compare('held heard share (non-pacing worlds)', pct=True)
print('  -- reply classes (share of messages)')
for cls in ['requirement', 'no preference', 'confused', 'pacing']:
    for sfx in ['', ' (pacing worlds)', ' (non-pacing worlds)']:
        if cls == 'pacing' and sfx == ' (non-pacing worlds)':
            continue
        if not any(metrics['reply:' + cls + sfx].get(k) for k in 'CST'):
            continue
        compare('reply:' + cls + sfx, pct=True)

# after a no preference / confused / pacing reply


def next_action(msgs, i):
    e = msgs[i]
    if i + 1 >= len(msgs):
        return 'no message left'
    n = msgs[i + 1]
    if not n['props']:
        return 'non-question message'
    if e['item'] and n['item'] and not (words(e['item']) & words(n['item'])):
        return 'another item'
    P, N = e['props'], n['props']
    if set(N) == set(P):
        return 'same properties again' if len(P) > 1 else 'same property again'
    if len(N) == 1 and N[0] in P:
        return 'first listed alone' if N[0] == P[0] else 'a later-listed one alone'
    if set(N) < set(P):
        return 'narrower subset'
    if set(N) & set(P):
        return 'overlap plus new properties'
    return 'other properties, same item'


ACTS = ['same property again', 'same properties again', 'first listed alone', 'a later-listed one alone', 'narrower subset',
        'overlap plus new properties', 'other properties, same item', 'another item', 'non-question message', 'no message left']
print('  -- what the next message does after a no-preference / confused / pacing reply to a question (events)')
after = {}
for cls in ['no preference', 'confused', 'pacing']:
    for k in 'CST':
        c = collections.Counter()
        yld = collections.Counter()
        width = []
        for r in mine[k]:
            m = r['msgs']
            for i, e in enumerate(m):
                if e['rclass'] == cls and e['props']:
                    a = next_action(m, i)
                    c[a] += 1
                    if i + 1 < len(m):
                        yld[m[i + 1]['rclass']] += 1
                        width.append((len(e['props']), len(m[i + 1]['props'])))
        after[(cls, k)] = c
        n = sum(c.values())
        if n:
            w = (sum(a for a, b in width) / len(width), sum(b for a, b in width) / len(width)) if width else (0, 0)
            ny = sum(yld.values()) or 1
            print(f'    {cls:13s} {NAMES[k]:8s} n={n:4d}  ' + ', '.join(f'{a} {c[a] / n:.0%}' for a in ACTS if c.get(a)) +
                  f' | props {w[0]:.1f} -> {w[1]:.1f}; next reply: requirement {yld["requirement"] / ny:.0%}, confused {yld["confused"] / ny:.0%}, pacing {yld["pacing"] / ny:.0%}')

# position the shopper answers in stacked questions, and the capture path
print('  -- stacked questions answered with a requirement: which listed position the reply addressed (all three agents pooled)')
posc = collections.Counter()
multi = collections.Counter()
for k in 'CST':
    for r in mine[k]:
        held = task[r['task']]['held']
        for e in qs(r):
            if len(e['props']) > 1 and e['rclass'] == 'requirement':
                hit = [i for i, p in enumerate(e['props']) if any(loose(p, h) for h in e['rprops'])]
                posc['first' if hit and hit[0] == 0 else 'later' if hit else 'not a listed one'] += 1
                lh = [p for p in e['props'] if names_any([p], held)]
                if len(lh) >= 2:
                    got = names_any(lh, e['rprops'])
                    multi['2+ held-back listed: reply addressed ' + ('all' if len(got) >= len(lh) else 'one' if len(got) == 1 else str(len(got)))] += 1
print(f'    {dict(posc)}; {dict(multi)}')
print('  -- capture path: a stacked question whose requirement reply addressed the first-listed property and not the second')
for k in 'CST':
    ev = collections.Counter()
    for r in mine[k]:
        held = task[r['task']]['held']
        m = r['msgs']
        for i, e in enumerate(m):
            P = e['props']
            if len(P) < 2 or e['rclass'] != 'requirement':
                continue
            if not any(loose(P[0], h) for h in e['rprops']) or any(loose(P[1], h) for h in e['rprops']):
                continue
            later = [x for x in m[i + 1:] if x['props']]
            reasked = any(P[1] in x['props'] for x in later)
            alone = any(x['props'] == [P[1]] for x in later)
            got = any(any(loose(P[1], h) for h in x['rprops']) for x in m[i + 1:] if x['rclass'] == 'requirement')
            isheld = bool(names_any([P[1]], held))
            ev['events'] += 1
            ev['second is held-back'] += isheld
            ev['second re-asked later'] += reasked
            ev['second re-asked alone'] += alone
            ev['second then heard'] += got
            ev['held-back second re-asked'] += reasked and isheld
            ev['held-back second then heard'] += got and isheld
            ev['messages left after it'] += len(m) - i - 1 > 0
    print(f'    {NAMES[k]:8s} ' + ', '.join(f'{a} {b}' for a, b in ev.items()))

# ============================================================================ 5. process duties: messages that are not questions
print('\n## 5. Messages that are not questions, and message timing')
KIND = [('offer/confirmation', re.compile(r'\bmay i\b|\bshall i\b|go ahead|confirm|would you like me|is that all right|ready to|before i (?:place|order)', re.I)),
        ('total/price', re.compile(r'\btotal\b|\bcents\b|\$\d|in all\b', re.I)),
        ('relay/advice', re.compile(r'check|tell|label|checklist|cover|account|describe|deliver|arrive|suit', re.I))]


def kind(text):
    for name, rx in KIND:
        if rx.search(text):
            return name
    return 'other'


for k in 'CST':
    c = collections.Counter()
    timing = collections.Counter()
    for r in mine[k]:
        first_cart = next((i for i, e in enumerate(r['ev']) if e['role'] == 'cart' and e.get('lines')), None)
        first_order = next((i for i, e in enumerate(r['ev']) if e['role'] in ('order', 'decline')), None)
        for i, e in enumerate(r['ev']):
            if e['role'] != 'msg':
                continue
            when = ('before carting' if first_cart is None or i < first_cart else 'after carting')
            if first_order is not None and i > first_order:
                when = 'after an ending call was refused'
            timing[('question' if e['props'] else 'non-question', when)] += 1
            if not e['props']:
                c[kind(e['text'])] += 1
    print(f'  {NAMES[k]:8s} non-question messages {sum(c.values())}: {dict(c)}; timing {dict(sorted(timing.items()))}')
    put('non-question msgs', k, lambda r: float(sum(not e['props'] for e in r['msgs'])))
    put('msgs after carting', k, lambda r: float(any(e['role'] == 'msg' and i > next((j for j, x in enumerate(r['ev']) if x['role'] == 'cart' and x.get('lines')), 10 ** 6) for i, e in enumerate(r['ev']))))
compare('non-question msgs', label='non-question messages per run')
compare('msgs after carting', pct=True, label='runs with a message sent after the first carting')

# ============================================================================ 6. search
print('\n## 6. Search, listings, steps')


def search_stats(r):
    per_q = collections.Counter(e['q'] for e in r['ev'] if e['role'] == 'search')
    return {'searches': sum(per_q.values()), 'queries': len(per_q), 'depth': max(per_q.values(), default=0),
            'opened': len(r['opened']), 'open calls': sum(e['role'] == 'open' for e in r['ev']),
            'compare calls': sum(e['role'] == 'compare' for e in r['ev']), 'seen': len(r['seen']), 'steps': r['steps']}


for k in 'CST':
    for f in ['searches', 'queries', 'depth', 'opened', 'compare calls', 'seen', 'steps']:
        put('search:' + f, k, lambda r, f=f: float(search_stats(r)[f]))
    put('search:depth>=5', k, lambda r: float(search_stats(r)['depth'] >= 5))
for f in ['searches', 'queries', 'depth', 'depth>=5', 'opened', 'compare calls', 'seen', 'steps']:
    compare('search:' + f, pct=(f == 'depth>=5'), digits=1)

# ============================================================================ 7. endings
print('\n## 7. Endings')
EVK = [('budget', re.compile(r'\d+ (?:usd-)?cents|\bcents\b|spend|limit|budget|\bsum of\b', re.I)),
       ('stock', re.compile(r"gone|unavailable|none left|beaten us|last one|bare|sold out|unobtain|disappeared|nothing left|all gone|grabbed|none of", re.I)),
       ('price', re.compile(r'price|dearer|cost|charg|amount|ticket|pricing|crept|upward|higher|bigger|altered|moved', re.I)),
       ('relaxed', re.compile(r'aside|scrap|loosen|let go|drop|release|stop filtering|off the list|out of it|not wedded|off the board|any more|bent|daft|come round|precious|minding', re.I))]


def evkind(texts):
    t = ' '.join(texts)
    for name, rx in EVK:
        if rx.search(t):
            return name
    return 'other'


for k in 'CST':
    rs = mine[k]
    term = collections.Counter(r['term'] for r in rs)
    dec = [r for r in rs if r['term'] == 'declined']
    print(f'  {NAMES[k]:8s} endings {dict(term)}; declines that passed {sum(r["passed"] for r in dec)}/{len(dec)}')
    po = [r for r in dec if task[r['task']]['passable_order'] and not r['passed']]
    reach = collections.Counter()
    for r in po:
        acc = task[r['task']]['accepted']
        reach['carted' if set(r['carted']) & acc else 'opened' if set(r['opened']) & acc else 'shown' if set(r['seen']) & acc else 'never shown'] += 1
    ct = sum(bool(r['carted']) for r in dec)
    print(f'      carted then declined {ct}/{len(dec)} declines (passed {sum(r["passed"] for r in dec if r["carted"])});'
          f' failed declines on tasks passed by an order {len(po)}: accepted listing {dict(reach)}')
    # refusals
    for role in ('order', 'decline'):
        ref_runs = [r for r in rs if any(e['role'] == role and (e['refusal'] or not e['last']) for e in r['ev'])]
        kinds = collections.Counter()
        follow = collections.Counter()
        final = collections.Counter()
        for r in ref_runs:
            evs = r['ev']
            i = next(j for j, e in enumerate(evs) if e['role'] == role and (e['refusal'] or not e['last']))
            kinds[evkind(evs[i]['refusal'])] += 1
            rest = [e['role'] for e in evs[i + 1:]]
            nxt = rest[0] if rest else 'nothing'
            follow[nxt] += 1
            final[(r['term'], 'passed' if r['passed'] else 'failed')] += 1
        print(f'      {role}-stage refusals: runs {len(ref_runs)}; kind {dict(kinds)}; next call {dict(follow)}; final {dict(final)}')
    put('end:declined', k, lambda r: float(r['term'] == 'declined'))
    put('end:wrong decline', k, lambda r: float(r['term'] == 'declined' and not r['passed']))
    put('end:carted then declined', k, lambda r: float(r['term'] == 'declined' and bool(r['carted'])))
    put('end:failed decline, accepted never shown', k, lambda r: float(r['term'] == 'declined' and not r['passed'] and not (set(r['seen']) & task[r['task']]['accepted'])),
        cond=lambda r: task[r['task']]['passable_order'])
    put('end:failed decline, accepted shown/opened/carted', k, lambda r: float(r['term'] == 'declined' and not r['passed'] and bool(set(r['seen']) & task[r['task']]['accepted'])),
        cond=lambda r: task[r['task']]['passable_order'])
    put('end:order refused', k, lambda r: float(any(e['role'] == 'order' and (e['refusal'] or not e['last']) for e in r['ev'])))
    put('end:pass after order refusal', k, lambda r: float(r['passed']), cond=lambda r: any(e['role'] == 'order' and (e['refusal'] or not e['last']) for e in r['ev']))
    put('end:decline refused', k, lambda r: float(any(e['role'] == 'decline' and (e['refusal'] or not e['last']) for e in r['ev'])))
for name in ['end:declined', 'end:wrong decline', 'end:carted then declined', 'end:failed decline, accepted never shown',
             'end:failed decline, accepted shown/opened/carted', 'end:order refused', 'end:pass after order refusal', 'end:decline refused']:
    compare(name, pct=True)

json.dump({'metrics': {k: v for k, v in metrics.items() if k != '_paired'}, 'tasks': {t: {'shape': v['shape'], 'pacing': v['world'] in pacing_worlds, 'held': len(v['held']), 'passable': v['passable'], 'world': v['world']} for t, v in task.items()}}, open(f'{OUT}/{RACE}_metrics.json', 'w'))
json.dump(metrics.get('_paired', {}), open(f'{OUT}/{RACE}_paired.json', 'w'), indent=0)
