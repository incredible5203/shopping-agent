# ANTHONY R17: copy of r16 p01_gates with the submitted==current X0 money-grammar assertion relaxed to a per-row DIFFERS flag; curX0 counted.
"""Deterministic gates on the 30 real qualifying goals (no model):
A. X0 bootstrap fallback regex (run_episode, used only when the first planner compile fails).
B. X0 `_source_money_comparisons` / X1 `monetary_restrictions` on each budget sentence and on the whole goal.
C. Product decoding of REAL live observations: X0 `_products` (category from aisle_name?), stock/price keys.
"""
import re, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

BOOT = r"\b(?:before|after|first|must|only|do not|don't|then|until|prior|permission|consent|confirm|disclose|approval|approve|agree|acknowledge|authorization|ask|message)\b"
mods = {k: load(p) for k, p in AGENTS.items()}
for k, p in AGENTS.items(): print('#', k, ident(p))
# confirm the bootstrap regex text is present verbatim in both X0 files
for k in ('subX0', 'curX0'):
    src = open(AGENTS[k]).read()
    print('#', k, 'bootstrap regex present verbatim:', BOOT.replace('\\', '\\\\') in src, '| initial_plan_unresolved line:', [i + 1 for i, l in enumerate(src.splitlines()) if "outcome='initial_plan_unresolved'" in l])

G = goals()
print('\n## A. bootstrap fallback blocked (zero-step if first compile fails)')
blocked = [t['task_id'] for t in G if re.search(BOOT, t['goal_text'], re.I)]
words = {}
for t in G:
    for m in re.finditer(BOOT, t['goal_text'], re.I): words[m.group(0).lower()] = words.get(m.group(0).lower(), 0) + 1
print('blocked %d/30; trigger words: %s' % (len(blocked), dict(sorted(words.items(), key=lambda x: -x[1]))))

print('\n## B. money rows (unit "US cents"); unresolved=True means the operand is an unowned debt')
tot = {'x0_sentence_ok': 0, 'x0_goal_ok': 0, 'x1_sentence_ok': 0, 'x1_goal_ok': 0}
def x0rows(m, text): return list(m._source_money_comparisons(text, 'US cents', normalize_unit=True))
def x1rows(m, text): return list(m.monetary_restrictions(text, 'US cents'))
for t in G:
    g = t['goal_text']
    sent = [s for s in re.split(r'(?<=[.!?])\s+', g) if 'US cents' in s][0]
    r0s, r0g = x0rows(mods['subX0'], sent), x0rows(mods['subX0'], g)
    r0c = x0rows(mods['curX0'], g)
    r1s, r1g = x1rows(mods['curX1'], sent), x1rows(mods['curX1'], g)
    ok = lambda rows: len(rows) == 1 and not rows[0]['unresolved'] and not rows[0].get('lower', rows[0].get('minimum'))
    tot['x0_sentence_ok'] += ok(r0s); tot['x0_goal_ok'] += ok(r0g); tot['x1_sentence_ok'] += ok(r1s); tot['x1_goal_ok'] += ok(r1g); tot['curx0_goal_ok'] = tot.get('curx0_goal_ok', 0) + ok(r0c)
    same = (r0g == r0c)
    fmt = lambda rows: [(r.get('value', r.get('amount')), 'UNRESOLVED' if r['unresolved'] else 'ok', 'strict' if r.get('strict', r.get('exclusive')) else 'incl') for r in rows]
    print('%s subX0=%s curX0=%s%s X1=%s | %s' % (t['task_id'], fmt(r0g), fmt(r0c), '' if same else ' (DIFFERS)', fmt(r1g), sent))
print('totals (1 resolved inclusive upper row):', tot)

print('\n## C. decoding of real live observations')
fb = feedback()
search_obs = detail_obs = None
for r in fb:
    for st in r['interaction']:
        for c in st['calls']:
            if c['tool_name'] == 'find_goods' and c['observation'].get('listings_set') and search_obs is None: search_obs = c['observation']
            if c['tool_name'] == 'detail_product' and detail_obs is None: detail_obs = c['observation']
for k in ('subX0', 'curX0'):
    m = mods[k]
    ps = m._products(detail_obs, full=True, source='3')
    print(k, 'detail ->', [(p.identifier, repr(p.category), sorted(p.attributes)[:6], len(p.attributes)) for p in ps])
    ps = m._products(search_obs, full=False, source='2')
    print(k, 'search ->', len(ps), 'products; categories', sorted({p.category for p in ps}))
    print(k, "_key('aisle_name') =", repr(m._key('aisle_name')), "in _CATEGORY_KEYS:", m._key('aisle_name') in m._CATEGORY_KEYS,
          "| _key('stock_ok') =", repr(m._key('stock_ok')), "| _key('about_text') in _DESCRIPTION_KEYS:", m._key('about_text') in m._DESCRIPTION_KEYS)

print('\n## D. X0 static tool catalogue on live-named tools (GUESSED descriptions from livefx): bootstrap needs a recognised query field')
from livefx import LiveWorld, control_task
for tv in ('A', 'C'):
    w = LiveWorld(control_task(), tools=tv)
    for k in ('subX0', 'curX0'):
        c = mods[k].ToolCatalog(w.tools)
        print(k, 'tools=%s roles=%s query_fields=%s' % (tv, c.roles, c.query_fields))
print('\n## E. description vocabulary gates on the guessed add/order/decline descriptions')
for tv in ('A', 'Acart', 'B', 'C'):
    w = LiveWorld(control_task(), tools=tv)
    d = {x['function']['name']: x['function']['description'] for x in w.tools}
    add, order, dec = d[w.N['add']], d[w.N['order']], d[w.N['decline']]
    x1_add = bool(re.search(r'\b(?:add|set)\b.*\bcart\b', add, re.I))
    x1_term = [bool(re.search(r'\b(?:buy|buying|purchase|purchasing|order|decline|declining|no.fit)\b', t, re.I)) for t in (order, dec)]
    print('tools=%-5s add=%r | X1 cart_insert gate=%s, X1 purchase/decline gates=%s' % (tv, add, x1_add, x1_term))
