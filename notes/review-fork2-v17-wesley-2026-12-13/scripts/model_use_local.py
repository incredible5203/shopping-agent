"""Which model ran each kind of call in fork_2's own recorded runs (v12-v17 smokes, run64-run77), and what the
plan call's cost guess was against what the call really cost.

From each episode's trace entry 'calls': per call its kind, model, tokens and cost. Kinds registered in the agent
with the heavy model first are the ones a spend limit can move to the light model.

usage: python3 -I -B model_use_local.py
"""
import ast
import collections
import glob
import json
import os
import statistics

F = '/work/_tensor/oro/private/oro/forks/fork_2'
E = F + '/eval'
HEAVY, LIGHT = 'sonnet', 'haiku'

# which kinds are registered heavy-first (read as text, not imported)
src = open(F + '/agent_v17.py').read()
tree = ast.parse(src)
consts = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Constant):
        consts[node.targets[0].id] = node.value.value
heavy_first = {}
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == '_register' and len(node.args) >= 2:
        kind = node.args[0].value if isinstance(node.args[0], ast.Constant) else None
        models = [consts.get(e.id, e.id) if isinstance(e, ast.Name) else getattr(e, 'value', '?') for e in getattr(node.args[1], 'elts', [])]
        heavy_first[kind] = [m.split('/')[-1] for m in models]

rows = []      # one per call
plans = []     # one per episode with a plan call
for run in sorted(glob.glob(E + '/run[67][0-9]-*')):
    name = os.path.basename(run)
    if int(name[3:5]) < 64:
        continue
    version = name.split('-')[1]
    for f in sorted(glob.glob(run + '/events/*.json')):
        tr = [e for e in json.load(open(f)) if isinstance(e, dict)]
        basket = '+' in os.path.basename(f)
        brief = next((e.get('brief') for e in tr if e.get('kind') == 'brief'), {}) or {}
        end = next((e for e in reversed(tr) if e.get('kind') == 'end'), {})
        calls = (next((e for e in tr if e.get('kind') == 'calls'), {}) or {}).get('model') or []
        spent = 0.0
        for c in calls:
            model = HEAVY if 'sonnet' in (c.get('model') or '') else LIGHT
            rows.append(dict(version=version, basket=basket, kind=c.get('call'), model=model, usd=c.get('usd') or 0.0, tin=c.get('in') or 0,
                             out=(c.get('out') or 0), before=spent, items=len(brief.get('items') or []), limit=brief.get('steps')))
            if c.get('call') == 'plan':
                light = next((e for e in tr if e.get('kind') == 'plan_light'), None)
                plans.append(dict(version=version, basket=basket, model=model, usd=c.get('usd') or 0.0, tin=c.get('in') or 0, out=c.get('out') or 0,
                                  before=spent, items=len(brief.get('items') or []), limit=brief.get('steps'), total=end.get('cost'), steps=end.get('steps'),
                                  guess=(light or {}).get('guess'), room=(light or {}).get('loop_room'), at=(light or {}).get('cost')))
            spent += c.get('usd') or 0.0

mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')
print('kinds registered with the heavy model first:', sorted(k for k, m in heavy_first.items() if m and 'sonnet' in m[0]))
print('kinds registered light only or light first :', sorted(k for k, m in heavy_first.items() if not (m and 'sonnet' in m[0])))

for basket in (False, True):
    sel = [r for r in rows if r['basket'] == basket]
    eps = len({(p['version'], i) for i, p in enumerate(plans) if p['basket'] == basket})
    print(f"\n== {'four-goal baskets' if basket else 'single-task episodes'}: calls by kind (all versions v12-v17) ==")
    print('   kind            registered           calls  on heavy  on light   heavy share   mean cost heavy / light   spend share')
    total = sum(r['usd'] for r in sel) or 1.0
    by = collections.defaultdict(list)
    for r in sel:
        by[r['kind']].append(r)
    for kind, rs in sorted(by.items(), key=lambda kv: -sum(r['usd'] for r in kv[1])):
        h = [r for r in rs if r['model'] == HEAVY]
        l = [r for r in rs if r['model'] == LIGHT]
        reg = '>'.join(m[:6] for m in heavy_first.get(kind, ['?']))
        print(f"   {kind:15s} {reg:18s} {len(rs):6d}  {len(h):7d}  {len(l):7d}     {len(h) / len(rs):6.0%}        {mean([r['usd'] for r in h]):.4f} / {mean([r['usd'] for r in l]):.4f}          {sum(r['usd'] for r in rs) / total:5.0%}")

print('\n== heavy-first kinds: share of calls that ran on the heavy model, by the spend already made in the episode ==')
print('   spend before the call     single: calls  heavy share     basket: calls  heavy share')
bands = [(0, 0.005), (0.005, 0.010), (0.010, 0.0177), (0.0177, 0.0264), (0.0264, 1)]
hf = {k for k, m in heavy_first.items() if m and 'sonnet' in m[0]}
for lo, hi in bands:
    cells = []
    for basket in (False, True):
        rs = [r for r in rows if r['basket'] == basket and r['kind'] in hf and lo <= r['before'] < hi]
        cells.append(f"{len(rs):6d}       {(sum(r['model'] == HEAVY for r in rs) / len(rs)) if rs else float('nan'):6.0%}")
    print(f"   {lo:.4f} - {hi:.4f}             {cells[0]}              {cells[1]}")

print('\n== the plan call ==')
for basket in (False, True):
    ps = [p for p in plans if p['basket'] == basket]
    h = [p for p in ps if p['model'] == HEAVY]
    l = [p for p in ps if p['model'] == LIGHT]
    print(f"   {'baskets' if basket else 'singles'}: episodes with a plan call {len(ps)}; on heavy {len(h)}, on light {len(l)}")
    if h:
        print(f"      heavy plan calls: input tokens mean {mean([p['tin'] for p in h]):.0f} (max {max(p['tin'] for p in h)}), output tokens mean {mean([p['out'] for p in h]):.0f} (max {max(p['out'] for p in h)}), real cost mean {mean([p['usd'] for p in h]):.4f} (max {max(p['usd'] for p in h):.4f}); spend before the call mean {mean([p['before'] for p in h]):.4f}")
    if l:
        gs = [p['guess'] for p in l if p['guess']]
        rm = [p['room'] for p in l if p['room'] is not None]
        print(f"      light plan calls: input tokens mean {mean([p['tin'] for p in l]):.0f} (max {max(p['tin'] for p in l)}), output tokens mean {mean([p['out'] for p in l]):.0f}, real cost mean {mean([p['usd'] for p in l]):.4f}")
        if gs:
            print(f"      the guard's figures when it chose light: heavy-call guess median {statistics.median(gs):.4f} (min {min(gs):.4f}, max {max(gs):.4f}); loop room median {statistics.median(rm):.4f}; spend before median {statistics.median([p['at'] for p in l if p['at'] is not None]):.4f}")
            print(f"      episode totals after a light plan: mean {mean([p['total'] for p in l if p['total'] is not None]):.4f}, max {max(p['total'] for p in l if p['total'] is not None):.4f}; steps mean {mean([p['steps'] for p in l if p['steps']]):.0f} of limit mean {mean([p['limit'] for p in l if p['limit']]):.0f}")

# price of the heavy model per token from the heavy plan calls (least squares through two unknowns)
hs = [r for r in rows if r['model'] == HEAVY and r['tin'] and r['out']]
if len(hs) >= 2:
    a = sum(r['tin'] ** 2 for r in hs); b = sum(r['tin'] * r['out'] for r in hs); c = sum(r['out'] ** 2 for r in hs)
    d = sum(r['tin'] * r['usd'] for r in hs); e = sum(r['out'] * r['usd'] for r in hs)
    det = a * c - b * b
    if det:
        pin, pout = (d * c - b * e) / det, (a * e - b * d) / det
        print(f"\n   heavy model, fitted price per million tokens (no cache term): input ${pin * 1e6:.2f}, output ${pout * 1e6:.2f}; calls {len(hs)}")
print('\n== what the guard would say for the plan of a single-task episode at other step limits (guess = (chars*1e-6 + 0.012)*1.25; room = 0.00015 per step left; ceiling 0.0377) ==')
hsingle = [p for p in plans if not p['basket'] and p['model'] == HEAVY]
if hsingle:
    # chars are not in the trace; tokens * 4 is a rough stand-in, so report in tokens with both 3.5 and 4.5 chars per token
    for cpt in (3.5, 4.5):
        need = []
        for p in hsingle:
            guess = (p['tin'] * cpt * 1e-6 + 0.012) * 1.25
            need.append((0.0377 - p['before'] - guess) / 0.00015)
        need.sort()
        print(f"   at {cpt} chars per token: steps left at which the heavy plan stops fitting: median {statistics.median(need):.0f}, lowest tenth {need[len(need) // 10]:.0f}, lowest {need[0]:.0f}")
