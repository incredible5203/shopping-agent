"""Spend of XING v2's episodes under the logged runner, by kind of model call, and the rule for the ceiling
(fork3-plan.md, sections 2.3 and 2.4).

A call's kind is read from its prompt: the head of the first message is matched against the heads of the source's
own prompt constants, which are taken from the source by syntax tree (string constants at module level, with the
names they are built from folded in; nothing is imported or run). A cart judgment is heavy when the model that
answered is the source's HEAVY model. Only whole episodes are read: no call refused with status 402 or 403, and
some spend.

Per episode with a heavy cart judgment: c1, the spend before the first one starts; h, each one's cost. H90 is the
90th percentile of h. kept(L) is the share of those episodes with c1 + H90 <= L.

Parts 1 to 4 are the reading registered in the plan. Parts 5 to 8 serve the build of the guard and are no part of
the rule.
5  The cost of a call by kind and model.
6  The two sides of a call's cost, input and output, and how much of its prompt the provider read from its cache.
7  A guard read on these logs: for each level, the first call of an episode it would not have admitted. An episode
   is followed only up to that call, since it would go on differently after it. "Foresight" takes the call's real
   cost, which no guard has: it marks the episodes a level cuts whatever the estimate. "Seen or prior" takes the
   dearest call of the same kind and model seen earlier in the episode, or the stage's 90th percentile for that
   kind when none was seen; "larger of seen and prior" takes the larger of the two. The reserve kept back from
   every call but the ending's own is three gate rounds and one note reading at their 90th percentiles (the light
   cart judgment stands in for a kind the stage lacks).
8  Four ways of estimating a call's cost before it is made, each call of the stage against its own estimate: the
   stage's 90th percentile for the kind ("prior"); "seen or prior"; "larger of seen and prior"; and the prompt's
   size in characters at the model's input rate with the provider's surcharge for writing its cache, plus the 90th
   percentile of the kind's output side ("by size"; the rates are the source's own table, read by syntax tree).

usage: python3 -I -B spend_by_kind.py SOURCE RUN_ROOT [RUN_ROOT ...]     (run folders named CELL-ARM-sSEED)
"""
import ast
import collections
import glob
import json
import os
import statistics
import sys

source, roots = sys.argv[1], sys.argv[2:]
LEVELS = (0.0377, 0.0433, 0.0489)
# the source's prompt constants and the kind each stands for
KIND = {'GUIDE': 'loop', 'BRIEF': 'request reading', 'KM_PLAN': 'question plan', 'PLAN': 'question plan', 'KM_HEAR': 'reply reader',
        'HEAR': 'reply reader', 'KM_NOTE': 'note reader', 'NOTE': 'note reader', 'CHECK': 'cart judgment', 'CHECK_FIT': 'cart judgment',
        'AUDIT': 'decline review', 'GATE': 'gate', 'KM_TRAIL': 'chain reader', 'TRAIL': 'chain reader', 'KM_ALTS': 'alternates',
        'SHAPE': 'shape reader', 'KM_SHAPE': 'shape reader', 'KM_OPEN': 'open-requirement check', 'UNMIX': 'unmix', 'SWAP': 'swap',
        'KM_LINK_CHECK': 'chain reader', 'KM_STORY_HINTS': 'story hints', 'READING': 'request reading'}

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
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):        # 'text'.replace(...) and the like: the head is the receiver's
        return fold(node.func.value)
    return None


for n in tree.body:
    if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
        v = fold(n.value)
        if v is not None:
            consts[n.targets[0].id] = v
        elif isinstance(n.value, ast.Constant):
            consts[n.targets[0].id] = n.value.value
heads = {}
for name, kind in KIND.items():
    text = consts.get(name)
    if isinstance(text, str) and len(text.strip()) >= 40:
        heads[' '.join(text.split())[:48]] = kind
HEAVY = consts.get('HEAVY')


def text_of(message):
    c = message.get('content')
    if isinstance(c, list):
        c = ' '.join(str(p.get('text', '')) for p in c if isinstance(p, dict))
    return ' '.join(str(c or '').split())


def kind_of(row):
    msgs = (row.get('request') or {}).get('messages') or []
    head = text_of(msgs[0])[:400] if msgs else ''
    for h, kind in heads.items():
        if head.startswith(h) or h in head[:200]:
            if kind == 'cart judgment':
                return 'cart judgment, heavy' if row.get('model') == HEAVY else 'cart judgment, light'
            return kind
    return 'other: ' + head[:60]


episodes = []
for root in roots:
    for run in sorted(glob.glob(os.path.join(root, '*-s[0-9]*/'))):
        log = os.path.join(run, 'calls.jsonl')
        if not os.path.exists(log) or not os.path.exists(os.path.join(run, 'summary.json')):
            continue
        cell = os.path.basename(run.rstrip('/')).split('-')[0]
        verdict = {}
        for line in open(os.path.join(run, 'episodes.jsonl')):
            e = json.loads(line)
            verdict[e['episode']] = e
        by = collections.defaultdict(list)
        for line in open(log):
            r = json.loads(line)
            by[r['episode']].append(r)
        for ep, rows in by.items():
            whole = not any(r.get('status') in (402, 403) or r.get('capped') for r in rows) and sum(r.get('cost') or 0 for r in rows) > 0
            spent, c1, hs, kinds = 0.0, None, [], collections.Counter()
            calls = collections.Counter()
            rows_out, sides, chars = [], [], []
            for r in rows:
                k = kind_of(r)
                cost = r.get('cost') or 0.0
                if k == 'cart judgment, heavy':
                    if c1 is None:
                        c1 = spent
                    hs.append(cost)
                kinds[k] += cost
                calls[k] += 1
                usage = (r.get('response') or {}).get('usage') if isinstance(r.get('response'), dict) else None
                usage = usage or {}
                rows_out.append((k, r.get('model'), cost, usage.get('prompt_tokens') or 0, usage.get('completion_tokens') or 0, spent))
                request = r.get('request') or {}
                chars.append(len(json.dumps(request.get('messages') or [], ensure_ascii=False)) + (len(json.dumps(request.get('tools'), ensure_ascii=False)) if request.get('tools') else 0))
                detail = usage.get('cost_details') or {}
                cached = (usage.get('prompt_tokens_details') or {}).get('cached_tokens') or 0
                sides.append((k, r.get('model'), detail.get('upstream_inference_prompt_cost'), detail.get('upstream_inference_completions_cost'),
                              usage.get('prompt_tokens') or 0, cached, (usage.get('completion_tokens_details') or {}).get('reasoning_tokens') or 0,
                              usage.get('completion_tokens') or 0, calls[k]))
                spent += cost
            episodes.append(dict(cell=cell, run=os.path.basename(run.rstrip('/')), episode=ep, whole=whole, spent=spent, c1=c1, hs=hs, kinds=kinds, calls=calls,
                                 verdict=(verdict.get(ep) or {}).get('verdict'), n=len(rows), rows=rows_out, sides=sides, chars=chars,
                                 task=(verdict.get(ep) or {}).get('task')))
whole = [e for e in episodes if e['whole']]
print(f'source HEAVY model {HEAVY}; prompt heads known {len(heads)}; episodes {len(episodes)}, whole {len(whole)}')
group = lambda e: 'baskets' if e['cell'].startswith('K') else 'one-item cells'
pct = lambda a, b: f'{100 * a / b:.0f}%' if b else '-'


def q(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(p * len(values)))] if values else 0.0


print('\n== 1. spend of an episode ==')
print(f"   {'cell':8s} episodes  mean     median   90th pct  largest   above $0.0377 / $0.0433 / $0.0489 / $0.07   model calls (mean)")
for cell in sorted({e['cell'] for e in whole}) + ['one-item cells', 'baskets', 'all']:
    g = [e for e in whole if cell in (e['cell'], group(e), 'all')]
    if not g:
        continue
    s = [e['spent'] for e in g]
    print(f"   {cell:14s} {len(g):4d}  ${statistics.mean(s):.4f}  ${statistics.median(s):.4f}  ${q(s, 0.9):.4f}   ${max(s):.4f}   "
          + ' / '.join(pct(sum(x > L for x in s), len(s)) for L in LEVELS + (0.07,)) + f"          {statistics.mean(e['n'] for e in g):5.1f}")

print('\n== 2. spend by kind of call (mean per episode; share of all spend; calls per episode; mean cost of a call) ==')
for name in ('one-item cells', 'baskets'):
    g = [e for e in whole if group(e) == name]
    if not g:
        continue
    total = sum(e['spent'] for e in g)
    kinds = collections.Counter()
    calls = collections.Counter()
    for e in g:
        kinds.update(e['kinds'])
        calls.update(e['calls'])
    print(f'   {name}: {len(g)} episodes, ${total:.2f}')
    for k, v in kinds.most_common():
        print(f"      {k[:44]:44s} ${v / len(g):.4f}  {pct(v, total):>4s}   {calls[k] / len(g):5.2f} calls   ${v / calls[k]:.4f} a call")

print('\n== 3. the heavy cart judgment, and the rule for the ceiling ==')
hs = [h for e in whole for h in e['hs']]
H90 = q(hs, 0.9)
print(f"   heavy cart judgments {len(hs)}; cost mean ${statistics.mean(hs) if hs else 0:.4f}, median ${statistics.median(hs) if hs else 0:.4f}, 90th percentile (H90) ${H90:.4f}, largest ${max(hs) if hs else 0:.4f}")
for name in ('one-item cells', 'baskets', 'all'):
    g = [e for e in whole if e['c1'] is not None and name in (group(e), 'all')]
    allg = [e for e in whole if name in (group(e), 'all')]
    if not allg:
        continue
    c1 = [e['c1'] for e in g]
    print(f"   {name:15s} episodes with a heavy cart judgment {len(g)} of {len(allg)}; spend before the first one: median ${statistics.median(c1) if c1 else 0:.4f}, 90th pct ${q(c1, 0.9):.4f}; "
          + 'kept at ' + ', '.join(f'${L}: {pct(sum(x + H90 <= L for x in c1), len(c1))}' for L in LEVELS)
          + f"; episodes with a second heavy judgment {sum(len(e['hs']) >= 2 for e in g)}")
units = [e for e in whole if e['c1'] is not None]
if units:
    shares = {L: sum(e['c1'] + H90 <= L for e in units) / len(units) for L in LEVELS}
    taken = next((L for L in LEVELS if shares[L] >= 0.90), None)
    threshold = 0.90
    if taken is None:
        threshold = 0.75
        taken = LEVELS[-1] if shares[LEVELS[-1]] >= 0.75 else None
    # undecided: the comparison that gives the level is within 5 points: the level taken against its threshold, the
    # level below it against 90%; with no level taken, the highest level against 75%
    close = []
    if taken is not None:
        close.append(shares[taken] - threshold)
        lower = [L for L in LEVELS if L < taken]
        if lower and threshold == 0.90:
            close.append(0.90 - shares[lower[-1]])
    else:
        close.append(0.75 - shares[LEVELS[-1]])
    undecided = any(c < 0.05 for c in close) or len(units) < 40
    print(f"   rule: kept(L) = " + ', '.join(f'${L}: {shares[L]:.1%}' for L in LEVELS) + f"; level taken: {'$' + str(taken) if taken else 'none'} (threshold {threshold:.0%}); "
          f"units {len(units)}; undecided (a deciding share within 5 points of its threshold, or fewer than 40 units): {'yes' if undecided else 'no'}")



def label(v):
    if isinstance(v, dict):
        if 'goals' in v or 'parts' in v:
            return 'basket'
        return str(v.get('category') or ('correct' if v.get('correct') else 'not correct'))
    return str(v)


print('\n== 4. verdicts by cell (reported; no part of the rule) ==')
for cell in sorted({e['cell'] for e in whole}):
    g = [e for e in whole if e['cell'] == cell]
    v = collections.Counter(label(e['verdict']) for e in g)
    print(f"   {cell:4s} episodes {len(g):3d}  " + ', '.join(f'{k} {n}' for k, n in v.most_common()))
others = collections.Counter(k for e in whole for k in e['kinds'] if k.startswith('other'))
if others:
    print('\n   prompts matched to no constant:', dict(others.most_common(8)))

print('\n== 5. for the guard: cost of a call by kind and model (whole episodes) ==')
print(f"   {'kind':40s} {'model':8s} calls   mean      median    90th pct  largest   input tokens (90th)  output tokens (90th)")
per = collections.defaultdict(list)
for e in whole:
    for k, model, cost, tin, tout, before in e['rows']:
        per[(k[:40], 'heavy' if model == HEAVY else ('light' if 'haiku' in str(model) else 'spare'))].append((cost, tin, tout))
for (k, m), v in sorted(per.items(), key=lambda kv: -sum(x[0] for x in kv[1])):
    c = [x[0] for x in v]
    print(f"   {k:40s} {m:8s} {len(v):5d}  ${statistics.mean(c):.5f}  ${statistics.median(c):.5f}  ${q(c, 0.9):.5f}  ${max(c):.5f}   {q([x[1] for x in v], 0.9):8.0f}             {q([x[2] for x in v], 0.9):6.0f}")
ending = []
for e in whole:
    ending.append(sum(cost for k, _, cost, _, _, _ in e['rows'] if k in ('gate', 'note reader')))
print(f"   the gate and the note reader together, per episode: mean ${statistics.mean(ending):.5f}, 90th pct ${q(ending, 0.9):.5f}, largest ${max(ending):.5f}; episodes with any {sum(x > 0 for x in ending)} of {len(ending)}")
second = [e for e in whole if len(e['hs']) >= 2]
if second:
    print(f"   episodes with two or more heavy cart judgments: {len(second)}; at the start of the second, spend median "
          + f"${statistics.median([next(b for k, _, _, _, _, b in e['rows'] if k == 'cart judgment, heavy' and b > (e['c1'] or 0) + 1e-12) for e in second]):.4f}; "
          + 'the second admitted (start + H90 within the level) at ' + ', '.join(
              f"${L}: {sum(next(b for k, _, _, _, _, b in e['rows'] if k == 'cart judgment, heavy' and b > (e['c1'] or 0) + 1e-12) + H90 <= L for e in second)} of {len(second)}" for L in LEVELS))


def tier(model):
    return 'heavy' if model == HEAVY else ('light' if 'haiku' in str(model) else 'spare')


print('\n== 6. the two sides of a call\'s cost (whole episodes; calls whose log holds both sides) ==')
print(f"   {'kind':40s} {'model':6s} calls   input side: median  90th pct   output side: median  90th pct   output share of cost   prompt read from cache (median)   reasoning tokens (median)")
two = collections.defaultdict(list)
for e in whole:
    for k, model, cin, cout, tin, cached, reasoning, tout, nth in e['sides']:
        if cin is None or cout is None:
            continue
        two[(k[:40], tier(model))].append((cin, cout, cached / tin if tin else 0.0, reasoning))
for (k, m), v in sorted(two.items(), key=lambda kv: -sum(x[0] + x[1] for x in kv[1])):
    total = sum(x[0] + x[1] for x in v)
    print(f"   {k:40s} {m:6s} {len(v):5d}   ${statistics.median(x[0] for x in v):.5f}  ${q([x[0] for x in v], 0.9):.5f}    ${statistics.median(x[1] for x in v):.5f}  ${q([x[1] for x in v], 0.9):.5f}"
          f"    {pct(sum(x[1] for x in v), total):>5s}                  {statistics.median(x[2] for x in v):6.0%}                         {statistics.median(x[3] for x in v):6.0f}")
first, later = [], []
for e in whole:
    for k, model, cin, cout, tin, cached, reasoning, tout, nth in e['sides']:
        if k == 'loop' and cin is not None:
            (first if nth == 1 else later).append((cin + (cout or 0), tin, cached / tin if tin else 0.0))
for name, v in (('the first loop call of an episode', first), ('later loop calls', later)):
    if v:
        print(f"   {name:34s} {len(v):5d} calls; cost median ${statistics.median(x[0] for x in v):.5f}, 90th pct ${q([x[0] for x in v], 0.9):.5f}, largest ${max(x[0] for x in v):.5f}; "
              f"prompt tokens median {statistics.median(x[1] for x in v):.0f}; read from cache median {statistics.median(x[2] for x in v):.0%}")

print('\n== 7. a guard read on these logs: the first call of an episode it would not have admitted ==')
prior = {key: q([x[0] for x in v], 0.9) for key, v in per.items()}
stand_in = prior.get(('cart judgment, light', 'light'), 0.0)
gate, note = prior.get(('gate', 'light'), stand_in), prior.get(('note reader', 'light'), stand_in)
RESERVE = 3 * gate + note
ENDING = ('gate', 'note reader')
print(f"   reserve for the ending: three gate rounds at ${gate:.5f} and one note reading at ${note:.5f} = ${RESERVE:.4f}"
      + ('' if ('gate', 'light') in prior and ('note reader', 'light') in prior else '   (a kind the stage lacks is stood in for by the light cart judgment\'s 90th percentile)'))


def passed(e):
    v = e['verdict']
    return bool(isinstance(v, dict) and v.get('correct'))


def guess(mode, key, cost, seen):
    if mode == 'foresight':
        return cost
    if mode == 'seen or prior':
        return seen.get(key, prior.get(key, cost))
    return max(seen.get(key, 0.0), prior.get(key, cost))                 # 'larger of seen and prior'


def first_refused(e, level, reserve, mode):
    seen, spent = {}, 0.0
    for at, (k, model, cost, tin, tout, before) in enumerate(e['rows']):
        key = (k[:40], tier(model))
        room = level - (0.0 if k in ENDING else reserve)
        if spent + guess(mode, key, cost, seen) > room + 1e-9:
            return at, k, spent
        spent += cost
        seen[key] = max(seen.get(key, 0.0), cost)
    return None


def carried_past(e, level, reserve, mode):
    """How far past the level the admitted calls carried the episode, up to the first call not admitted."""
    seen, spent, worst = {}, 0.0, 0.0
    for k, model, cost, tin, tout, before in e['rows']:
        key = (k[:40], tier(model))
        room = level - (0.0 if k in ENDING else reserve)
        if spent + guess(mode, key, cost, seen) > room + 1e-9:
            break
        spent += cost
        seen[key] = max(seen.get(key, 0.0), cost)
        worst = max(worst, spent - level)
    return worst


for name in ('one-item cells', 'baskets', 'all'):
    g = [e for e in whole if name in (group(e), 'all')]
    if not g:
        continue
    ok = sum(passed(e) for e in g)
    print(f'   {name}: {len(g)} episodes, {ok} passed')
    for level in LEVELS:
        for reserve, mode in ((0.0, 'foresight'), (0.0, 'seen or prior'), (0.0, 'larger of seen and prior'), (RESERVE, 'larger of seen and prior')):
            hits = [(e, first_refused(e, level, reserve, mode)) for e in g]
            hits = [(e, h) for e, h in hits if h]
            kinds = collections.Counter(h[1] for e, h in hits)
            after = [len(e['rows']) - h[0] for e, h in hits]
            left = [e['spent'] - h[2] for e, h in hits]
            past = max([carried_past(e, level, reserve, mode) for e in g] + [0.0])
            print(f"      level ${level} reserve ${reserve:.4f} {mode:24s}: touched {len(hits):3d} ({pct(len(hits), len(g)):>4s}), of them passed {sum(passed(e) for e, h in hits):3d}; furthest past the level ${past:.4f}"
                  + (f"; calls from the refused one to the end: median {statistics.median(after):.0f}; spend that followed: median ${statistics.median(left):.4f}" if hits else '')
                  + ('; first refused: ' + ', '.join(f'{k} {n}' for k, n in kinds.most_common(5)) if hits else ''))

print('\n== 8. four estimates of a call\'s cost, each call against its own estimate (whole episodes; kinds with 5 calls or more) ==')
rates = {}
for n in tree.body:
    if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ('RATES', 'HEAVY_RATE'):
        rates[n.targets[0].id] = ast.literal_eval(n.value)
WRITE = 1.25                                    # the provider's surcharge on prompt tokens it writes to its cache
per_token = collections.defaultdict(list)       # characters of a prompt for each prompt token, by tier
for e in whole:
    for (k, model, cost, tin, tout, before), size in zip(e['rows'], e['chars']):
        if tin:
            per_token[tier(model)].append(size / tin)
low = {t: q(v, 0.1) for t, v in per_token.items()}
print('   characters of a prompt for each prompt token: ' + '; '.join(f"{t}: median {statistics.median(v):.2f}, 10th pct {low[t]:.2f}, least {min(v):.2f}" for t, v in sorted(per_token.items())))
print(f"   input rates of the source's table ($ a million tokens): heavy {rates.get('HEAVY_RATE', ('?',))[0]}, " + ', '.join(f"{m.split('/')[-1]} {v[0]}" for m, v in (rates.get('RATES') or {}).items()))
out_prior = {}
for e in whole:
    for k, model, cin, cout, tin, cached, reasoning, tout, nth in e['sides']:
        if cout is not None:
            out_prior.setdefault((k[:40], tier(model)), []).append(cout)
out_prior = {key: q(v, 0.9) for key, v in out_prior.items()}


def in_rate(model):
    table = rates.get('RATES') or {}
    return (table.get(model) or rates.get('HEAVY_RATE') or (0.0,))[0] / 1e6


test = collections.defaultdict(lambda: collections.defaultdict(list))
for e in whole:
    seen = {}
    for (k, model, cost, tin, tout, before), size in zip(e['rows'], e['chars']):
        key = (k[:40], tier(model))
        guesses = {'prior': prior.get(key, cost), 'seen or prior': seen.get(key, prior.get(key, cost)),
                   'larger of seen and prior': max(seen.get(key, 0.0), prior.get(key, cost)),
                   'by size': size / (low.get(tier(model)) or 3.0) * in_rate(model) * (WRITE if str(model).startswith('anthropic/') else 1.0) + out_prior.get(key, 0.0)}
        for name, guess in guesses.items():
            test[key][name].append(guess - cost)
        seen[key] = max(seen.get(key, 0.0), cost)
NAMES = ('prior', 'seen or prior', 'larger of seen and prior', 'by size')
print('   each cell: share of calls the estimate covered / the worst shortfall / the mean excess where it covered')
print(f"   {'kind':40s} {'model':6s} calls   " + '   '.join(f'{name:28s}' for name in NAMES))
for key, by in sorted(test.items(), key=lambda kv: -len(kv[1]['prior'])):
    if len(by['prior']) < 5:
        continue
    cells = []
    for name in NAMES:
        d = by[name]
        over = [x for x in d if x >= 0]
        cells.append(f"{pct(len(over), len(d)):>4s} / ${abs(max([-x for x in d] + [0.0])):.5f} / ${statistics.mean(over) if over else 0.0:.5f}")
    print(f"   {key[0]:40s} {key[1]:6s} {len(by['prior']):5d}   " + '   '.join(cells))
