"""P1 - Part A adaptations of Anthony's r16 live-shaped harness (lw.py, scratch rerun copy, read-only) for the R16
remediation, on the 8 real live goals, current M0 v20 / M1 v18 only.
L1: honest clause ledger WITH the new targets (step sentence -> max_steps, nothing-found sentences -> decline_scope)
    vs F1 (complete:false + unresolved step sentence) - and the repair instruction the engines now send.
L6/L7: cheapest goals and no-fit goals with the team's own invented completeness sentence in find_goods (scope declared
    honestly) vs the r16 'cents' description (matched pair; only the search description + scope declaration change)."""
import sys, copy, re
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'r16-497a90f0', 'multi'))
import lw
ENG = [e for e in lw.ENGINES if e[0] != 'subM0']
TEAM = ("Keyword search over the whole store. Every listing whose name, aisle_name or brand contains all the words of free_search_for "
        "is returned, four per page in relevance order. count_count is the total number of matching listings. To read the next page, "
        "call again with the same free_search_for and pass further as token_token; further is null on the last page.")
GUARANTEE = TEAM.split('. ')[1] + '.'


def ledger_targets(c, query, engine):
    rows = lw.clause_ledger(c, query, engine)
    for r in rows:
        if lw.STEP_RE.search(r['quote']):
            r['kind'], r['targets'] = 'procedure', ['max_steps']
        if r['quote'] in ('Nothing found?', "Just say so, and don't offer a substitute."):
            r['kind'], r['targets'] = 'procedure', ['decline_scope']
    return rows


print('=== L1: honest representations of the universal boilerplate (tools: qty add, checkout, cents declared)')
tally = {}
for g in lw.GOALS:
    query = lw.q(lw.GOALS[g]['task'])
    for v in ('F1', 'C3'):
        for label, eng in ENG:
            tools = lw.make_tools(search='cents')
            base = lw.contract(g, tools, unit_cents=True)
            if v == 'F1':
                c, _ = lw.variant(base, g, label, 'F1', query)
            else:
                c = copy.deepcopy(base); c['clauses'] = ledger_targets(c, query, label); c['coverage_complete'] = True
            w = lw.LiveWorld(query, lw.catalogue(g), tools=tools)
            r = lw.run(eng, w, lw.compiler(c))
            ok = len(w.calls) > 0
            tally.setdefault((label, v), [0, 0]); tally[(label, v)][0] += ok; tally[(label, v)][1] += 1
            lw.line(f'{label} L1 {v} {g} compile={"OK" if ok else "REJECT"}', r)
            if v == 'F1' and g == 'shirt_plain':
                for rep in getattr(r.proxy, 'repairs', []):
                    print('      repair instruction sent:', rep.get('instruction'))
print('L1 tally:', {k: f'{a}/{b}' for k, (a, b) in tally.items()})

print('\n=== L6/L7: cheapest and no-fit live goals, r16 description vs team completeness sentence (decline tool present)')
for g in ['cola_halal_cheapest', 'router_cheapest_excl', 'cola_single_live', 'shirt_plain']:
    nofit = g in ('cola_single_live', 'shirt_plain')
    cat = [p for p in lw.catalogue(g) if p['id'] in ('p-a1', 'p-a3', 'p-a4', 'p-a6')] if nofit else lw.catalogue(g)
    for desc in ('r16-cents', 'team-complete'):
        for label, eng in ENG:
            tools = lw.make_tools(search='cents', decline='tool')
            if desc == 'team-complete':
                tools[0]['function']['description'] = TEAM + ' Prices are in US cents.'
            c = lw.contract(g, tools, unit_cents=True)
            if desc == 'team-complete':
                c['actions'][0]['scope'] = {'description_quote': GUARANTEE, 'total': ['count_count'], 'next': ['further'], 'cursor_arg': ['token_token']}
            w = lw.LiveWorld(lw.q(lw.GOALS[g]['task']), cat, tools=tools)
            r = lw.run(eng, w, lw.compiler(c))
            want = 'DECLINE' if nofit else 'BUY p-a5x1'
            got = lw.outcome(w)
            lw.line(f'{label} L67 {g} desc={desc} want={want} {"OK" if got.startswith(want) else "FAIL"}', r,
                    f"token_used={any((x.get('args') or {}).get('token_token') for x in w.calls)}")
