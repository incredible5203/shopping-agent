"""C1: adversarial twins for the proposed normalisations, run against the delivered engines' OWN validators and
comparison code (instances built offline; nothing edited), plus two end-to-end twins in the r16 LiveWorld."""
import copy, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common18 as C

x0 = C.load(C.X0)
x1 = C.load(C.X1)
W = {t: C.r16.LiveWorld(t, search='complete') for t in C.GOALS}

print('## T1 X0 operator acceptance (Constraint.__post_init__ line 1115) vs planner protocol text (line 2751)')
print('   protocol lists contains/not_contains as ops:', 'op is eq/ne/lt/le/gt/ge/one_of/contains/not_contains' in x0._PLANNER if hasattr(x0, '_PLANNER') else 'n/a')
for field, op in (('@title', 'contains'), ('material', 'contains'), ('aisle_name', 'contains'), ('material', 'not_contains'), ('material', 'ne')):
    try:
        x0.Constraint(field, 'cotton', op)
        print(f'   Constraint({field!r}, op={op!r}): accepted')
    except ValueError as e:
        print(f'   Constraint({field!r}, op={op!r}): REJECTED ({e})')

print('\n## T2 X0 StrategyEngine._compare (line 1394): naive contains->eq / contains kept / not_contains->ne on twins')
eng = x0.StrategyEngine('mixed_adaptive')
cases = [('100% cotton', 'cotton'), ('cotton blend', 'cotton'), ('polycotton', 'cotton'), ('no cotton', 'cotton'), ('cotton-free', 'cotton'),
         ('bench seating', 'bench seating'), ('no bench seating', 'bench seating'), ('Routers', 'router'), ('Router Accessories', 'router'),
         ('genuine leather', 'leather'), ('faux leather', 'leather'), ('leather-free', 'leather'), ('5V', '5V'), ('5 V', '5V'), ('12V', '5V')]
print('   %-20s %-14s | %-6s %-8s %-6s' % ('actual', 'expected', 'eq', 'contains', 'ne'))
for actual, expected in cases:
    r = [eng._compare(actual, expected, op) for op in ('eq', 'contains', 'ne')]
    print('   %-20r %-14r | %-6s %-8s %-6s' % (actual, expected, *r))

print('\n## T3 X0 OpenRouter-healed finish=length Sonnet patches: would accepting them (length->stop) install a truncated plan?')
for task in C.GOALS:
    rec = [r for r in C.recorded('X0', task) if r['response']['choices'][0]['finish_reason'] == 'length'][0]
    content = C.content_of(rec['response'])
    patch = C.decode(content)
    for p in patch.get('procedures') or []:
        if not isinstance(p.get('steps'), int) or isinstance(p.get('steps'), bool) or p['steps'] < 1:
            p['steps'] = 1
        if p.get('questions') == []:
            p['questions'] = 0
    for r in patch.get('requirements') or []:
        if r.get('op') == 'contains' and r.get('field') != '@title':
            r['op'] = 'eq'
    w = W[task]
    state = x0.LivePlan(w.query, w.tools, 'mixed_adaptive')
    tail = content[-90:].replace('\n', ' ')
    try:
        state.apply(copy.deepcopy(patch), 0)
        verdict = 'ACCEPTED (installed)'
    except Exception as e:  # noqa: BLE001
        verdict = 'rejected: %s: %s' % (type(e).__name__, str(e)[:150])
    print(f'   {C.GNAME[task]:<8} out_tokens={rec["response"]["usage"]["completion_tokens"]} keys={len(patch)} clauses={len(patch.get("clauses") or [])} tail=...{tail!r}')
    print(f'            -> {verdict}')

print('\n## T4 X1 budget evidence (validate_goals line 905-911): source-id and currency variants seen in real output')
def x1_install(task, goals_patch):
    w = W[task]
    wf = x1.TransactionWorkflow(w.episode()['environment']['policy_view'])
    try:
        wf.validate_goals(goals_patch)
        return 'accepted'
    except Exception as e:  # noqa: BLE001
        return 'rejected: ' + str(e)[:90]
base = {'complete': True, 'items': {'router': {'kind': 'router', 'generic': False, 'quantity': 1, 'quote': "Routers are what I'm after"}},
        'tests': {'v': {'item': 'router', 'field': 'input_voltage', 'op': 'eq', 'value': '5V', 'hard': True, 'quote': 'the input voltage has to read 5V'}},
        'budget': 1500, 'budget_quote': 'I can spend 1500 US cents, and not a cent over that', 'objective': {'kind': 'none'}}
for label, extra in [('source query, currency US cents', dict(budget_source='query', currency='US cents')),
                     ('source shopper (Haiku/Sonnet), currency US cents', dict(budget_source='shopper', currency='US cents')),
                     ('source query, currency USD (Haiku/Sonnet: 100x unit error)', dict(budget_source='query', currency='USD')),
                     ('source query, currency USD_CENTS (Sonnet)', dict(budget_source='query', currency='USD_CENTS')),
                     ('source query, budget 15 currency US dollars, quote 1500 US cents', dict(budget_source='query', currency='US dollars', budget=15))]:
    g = copy.deepcopy(base)
    g.update(extra)
    print(f'   {label:<66} -> {x1_install("t-0040fbe66b", g)}')

print('\n## T5 X1 objective null->absent and synonym mapping twins (validate_goals line 918-923)')
for label, obj in [('absent (null->absent)', None), ('{kind:minimize, field:price} raw', {'kind': 'minimize', 'field': 'price', 'quote': 'the cheapest one gets the lead role'}),
                   ('payable_total (mapped)', {'kind': 'payable_total', 'quote': 'the cheapest one gets the lead role'}),
                   ('{kind:minimize, field:price_per_100g} raw', {'kind': 'minimize', 'field': 'price_per_100g', 'quote': 'the cheapest one gets the lead role'})]:
    g = copy.deepcopy(base)
    g.update(budget_source='query', currency='US cents')
    if obj is None:
        g.pop('objective')
    else:
        g['objective'] = obj
    print(f'   {label:<44} -> {x1_install("t-0040fbe66b", g)}')

print('\n## T6 X1 shape twins through install(): wrapper/echo variants before goals exist')
def x1_proposal(task, proposal):
    w = W[task]
    wf = x1.TransactionWorkflow(w.episode()['environment']['policy_view'])
    try:
        wf.install(proposal)
        return 'installed goals=%s' % (wf.goals is not None)
    except Exception as e:  # noqa: BLE001
        return 'rejected: ' + str(e)[:80]
echo = json.loads(C.content_of(C.recorded('X1', 't-0040fbe66b')[3]['response']))
bare = json.loads(C.content_of(C.recorded('X1', 't-fc0b16b797')[3]['response']))
for label, prop in [('recorded snapshot echo (profile {})', echo), ('echo with profile {}->[] (naive)', {**echo, 'profile': []}),
                    ('recorded bare next', bare), ('bare next wrapped {next:...} (naive)', {'next': bare})]:
    print(f'   {label:<40} -> {x1_proposal("t-fc0b16b797" if "bare" in label else "t-0040fbe66b", copy.deepcopy(prop))}')

print('\n## T7 Luna "Extra data" responses (finish=stop and length): what raw_decode of the first object would keep')
for row in C.all_rows():
    if not row['episode'].startswith('X1') or row['model'] != 'openai/gpt-6-luna' or 'choices' not in (row['response'] or {}):
        continue
    c = C.content_of(row['response']).strip()
    try:
        json.loads(c)
        continue
    except ValueError:
        pass
    obj, end = json.JSONDecoder().raw_decode(c)
    rest = c[end:]
    later = sorted(set(re.findall(r'"(goals|tests|duties|interfaces|next|objective|updates)"\s*:', rest)))
    print(f"   {row['episode']} call {row['call']} finish={row['response']['choices'][0]['finish_reason']} out={row['response']['usage']['completion_tokens']} "
          f"first object {end}/{len(c)} chars keys={list(obj)[:6]} | trailing re-declares {later} | trailing head={rest[:40]!r}")

print('\n## T8 all finish=length rows in run3: does the (healed) content parse?')
for row in C.all_rows():
    b = row.get('response') or {}
    if b.get('choices') and b['choices'][0].get('finish_reason') == 'length':
        c = C.content_of(b)
        try:
            C.decode(c)
            ok = 'parses (healed/truncated)'
        except ValueError as e:
            ok = 'does not parse: ' + str(e)[:40]
        print(f"   {row['episode']:<18} call {row['call']} {row['model']:<28} out={b['usage']['completion_tokens']} {ok} tail={c[-48:]!r}")
