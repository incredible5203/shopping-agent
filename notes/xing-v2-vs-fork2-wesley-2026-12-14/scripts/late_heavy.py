"""The late calls to the heavy model in XING v2's logged episodes: what each one answered, what the light model had
answered on the same question just before, how the episode ended, and whether a ceiling would have admitted it.

Two kinds are read, by the head of the prompt (taken from the source's constants by syntax tree, as spend_by_kind.py
does): the cart judgment (answer {"ok", "problems", "better"}) and the decline review (answer {"fits", "open",
"reason"}). For a cart judgment by the heavy model the light verdict "on the same cart" is the light model's
answer to the same prompt text earlier in the episode, when there is one.

A call is "admitted" at a level under two estimates: its real cost (no guard has it), and the stage's 90th
percentile for the kind.

usage: python3 -I -B late_heavy.py SOURCE RUN_ROOT [RUN_ROOT ...]
"""
import ast
import collections
import glob
import json
import os
import sys

source, roots = sys.argv[1], sys.argv[2:]
LEVELS = (0.0377, 0.0433, 0.0489)
tree = ast.parse(open(source, encoding='utf-8').read())
consts = {}


def fold(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and isinstance(consts.get(node.id), str):
        return consts[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = fold(node.left), fold(node.right)
        return a + b if a is not None and b is not None else a
    if isinstance(node, ast.IfExp):
        return fold(node.body) or fold(node.orelse)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        return fold(node.func.value)
    return None


for n in tree.body:
    if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
        v = fold(n.value)
        if v is not None:
            consts[n.targets[0].id] = v
HEAVY = consts.get('HEAVY')
HEADS = {' '.join(consts[name].split())[:48]: kind for name, kind in (('CHECK', 'judgment'), ('CHECK_FIT', 'judgment'), ('AUDIT', 'review')) if name in consts}


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return str(c or '')


def answer_of(row):
    resp = row.get('response') if isinstance(row.get('response'), dict) else {}
    msg = ((resp.get('choices') or [{}])[0] or {}).get('message') or {}
    raw = text_of(msg)
    at, end = raw.find('{'), raw.rfind('}')
    try:
        got = json.loads(raw[at:end + 1]) if at >= 0 and end > at else None
    except ValueError:
        got = None
    return got if isinstance(got, dict) else None


def passed(v):
    return bool(isinstance(v, dict) and v.get('correct'))


episodes = []
for root in roots:
    for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        if not os.path.exists(os.path.join(run, 'summary.json')):
            continue
        name = os.path.basename(run.rstrip('/'))
        verdict = {}
        for line in open(os.path.join(run, 'episodes.jsonl')):
            e = json.loads(line)
            verdict[e['episode']] = e
        by = collections.defaultdict(list)
        for line in open(os.path.join(run, 'calls.jsonl')):
            r = json.loads(line)
            by[r['episode']].append(r)
        for ep, rows in by.items():
            spent, calls = 0.0, []
            for r in rows:
                msgs = (r.get('request') or {}).get('messages') or []
                prompt = text_of(msgs[0]) if msgs else ''
                head = ' '.join(prompt[:600].split())
                kind = next((k for h, k in HEADS.items() if head.startswith(h)), None)
                cost = r.get('cost') or 0.0
                if kind:
                    calls.append(dict(kind=kind, heavy=r.get('model') == HEAVY, before=spent, cost=cost, answer=answer_of(r), prompt=prompt))
                spent += cost
            v = (verdict.get(ep) or {}).get('verdict')
            episodes.append(dict(run=name, cell=name.split('-')[0], task=ep.split(':')[-1], calls=calls, spent=spent, passed=passed(v),
                                 category=(v or {}).get('category') if isinstance(v, dict) else None))

q = lambda values, p: sorted(values)[min(len(values) - 1, int(p * len(values)))] if values else 0.0
prior = {kind: q([c['cost'] for e in episodes for c in e['calls'] if c['kind'] == kind and c['heavy']], 0.9) for kind in ('judgment', 'review')}
group = lambda e: 'baskets' if e['cell'].startswith('K') else 'one-item cells'
print(f"episodes {len(episodes)}, passed {sum(e['passed'] for e in episodes)}; heavy model {HEAVY}; "
      f"90th percentile of a heavy cart judgment ${prior['judgment']:.4f}, of a heavy decline review ${prior['review']:.4f}")


def admitted(call, level, by_prior):
    return call['before'] + (prior[call['kind']] if by_prior else call['cost']) <= level + 1e-9


def line(calls_of):
    """calls_of: list of (episode, call). Counts admitted at each level under the two estimates."""
    out = []
    for level in LEVELS:
        real = sum(admitted(c, level, False) for e, c in calls_of)
        est = sum(admitted(c, level, True) for e, c in calls_of)
        out.append(f'${level}: {real} / {est}')
    return 'admitted by real cost / by the 90th percentile at ' + ', '.join(out)


print('\n== 1. the decline review ==')
for name in ('one-item cells', 'baskets'):
    g = [e for e in episodes if group(e) == name]
    with_review = [e for e in g if any(c['kind'] == 'review' for c in e['calls'])]
    heavy = [(e, c) for e in g for c in e['calls'] if c['kind'] == 'review' and c['heavy']]
    print(f"   {name}: episodes {len(g)}; with a decline review {len(with_review)} (passed {sum(e['passed'] for e in with_review)}); "
          f"with one by the heavy model {len({id(e) for e, c in heavy})} (passed {sum(e['passed'] for e in {id(e): e for e, c in heavy}.values())})")
    light_only = [e for e in with_review if not any(c['kind'] == 'review' and c['heavy'] for c in e['calls'])]
    named = lambda c: bool(c['answer']) and any(v for v in (c['answer'].get('fits') or {}).values()) if isinstance((c['answer'] or {}).get('fits'), dict) else bool((c['answer'] or {}).get('fits'))
    print(f"      reviewed by the light model alone: {len(light_only)} episodes, passed {sum(e['passed'] for e in light_only)}; "
          f"its first answer named a listing in {sum(named(next(c for c in e['calls'] if c['kind'] == 'review')) for e in light_only)}")
    if heavy:
        print(f"      heavy reviews {len(heavy)}: named a listing {sum(named(c) for e, c in heavy)}, named rows to open {sum(bool((c['answer'] or {}).get('open')) for e, c in heavy)}; " + line(heavy))
        for e, c in heavy:
            first = next(x for x in e['calls'] if x['kind'] == 'review')
            print(f"         {e['run']:12s} {e['task'][:14]:14s} passed {str(e['passed']):5s} spend before ${c['before']:.4f} cost ${c['cost']:.4f} episode ${e['spent']:.4f}; "
                  f"light before it: named {named(first)}, rows to open {len((first['answer'] or {}).get('open') or [])}; heavy: named {named(c)}, rows to open {len((c['answer'] or {}).get('open') or [])}")

print('\n== 2. the cart judgment by the heavy model ==')
for name in ('one-item cells', 'baskets'):
    g = [e for e in episodes if group(e) == name]
    rows = []
    for e in g:
        for at, c in enumerate(e['calls']):
            if c['kind'] != 'judgment' or not c['heavy']:
                continue
            light = next((x for x in e['calls'][:at][::-1] if x['kind'] == 'judgment' and not x['heavy'] and x['prompt'] == c['prompt']), None)
            rows.append((e, c, light))
    if not rows:
        continue
    ok = lambda c: None if not c or not c['answer'] else c['answer'].get('ok') is not False
    direct = [(e, c) for e, c, light in rows if light is None]
    second = [(e, c, light) for e, c, light in rows if light is not None]
    print(f"   {name}: heavy cart judgments {len(rows)} in {len({id(e) for e, c, l in rows})} episodes")
    print(f"      with no light verdict on the same cart before it: {len(direct)}; verdict right {sum(ok(c) is True for e, c in direct)}, not right {sum(ok(c) is False for e, c in direct)}, unread {sum(ok(c) is None for e, c in direct)}; "
          f"episodes passed where it said right {sum(e['passed'] for e, c in direct if ok(c) is True)}, where it said not right {sum(e['passed'] for e, c in direct if ok(c) is False)}; " + line(direct))
    print(f"      after the light model rejected the same cart: {len(second)}; the heavy model agreed (not right) {sum(ok(c) is False for e, c, l in second)}, overturned it (right) {sum(ok(c) is True for e, c, l in second)}; "
          f"episodes passed where it overturned {sum(e['passed'] for e, c, l in second if ok(c) is True)}, where it agreed {sum(e['passed'] for e, c, l in second if ok(c) is False)}; " + line([(e, c) for e, c, l in second]))
    lights = [(e, c) for e in g for c in e['calls'] if c['kind'] == 'judgment' and not c['heavy']]
    print(f"      light cart judgments {len(lights)}: right {sum(ok(c) is True for e, c in lights)}, not right {sum(ok(c) is False for e, c in lights)}, unread {sum(ok(c) is None for e, c in lights)}")

print('\n== 3. heavy calls whose answer changed the course of an episode, and the levels ==')
print('   a call "changed the course" when it is (a) a decline review that named a listing or rows to open, (b) a cart judgment that said the cart')
print('   is not right, with no light verdict on that cart before it, or (c) a cart judgment that overturned a light rejection')
changed = []
for e in episodes:
    for at, c in enumerate(e['calls']):
        if not c['heavy'] or not c['answer']:
            continue
        if c['kind'] == 'review':
            fits = c['answer'].get('fits')
            if (any(fits.values()) if isinstance(fits, dict) else bool(fits)) or c['answer'].get('open'):
                changed.append((e, c, 'review named something'))
        else:
            light = next((x for x in e['calls'][:at][::-1] if x['kind'] == 'judgment' and not x['heavy'] and x['prompt'] == c['prompt']), None)
            if light is None and c['answer'].get('ok') is False:
                changed.append((e, c, 'judgment rejected the cart'))
            elif light is not None and c['answer'].get('ok') is not False:
                changed.append((e, c, 'judgment overturned a light rejection'))
for why in ('review named something', 'judgment rejected the cart', 'judgment overturned a light rejection'):
    rows = [(e, c) for e, c, w in changed if w == why]
    print(f"   {why}: {len(rows)} calls, episodes passed {sum(e['passed'] for e in {id(e): e for e, c in rows}.values())} of {len({id(e) for e, c in rows})}; " + line(rows))
    for e, c in rows:
        print(f"      {e['run']:12s} {e['task'][:27]:27s} passed {str(e['passed']):5s} {str(e['category'])[:20]:20s} spend before ${c['before']:.4f} cost ${c['cost']:.4f}; "
              + ('; '.join(str(x)[:110] for x in (c['answer'].get('problems') or [])[:1]) if c['kind'] == 'judgment' else f"rows to open {len(c['answer'].get('open') or [])}"))
print('   passed episodes holding such a call that a level would not have admitted (by real cost / by the 90th percentile):')
for level in LEVELS:
    real = {id(e) for e, c, w in changed if e['passed'] and not admitted(c, level, False)}
    est = {id(e) for e, c, w in changed if e['passed'] and not admitted(c, level, True)}
    print(f"      ${level}: {len(real)} / {len(est)}")
