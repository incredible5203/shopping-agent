"""s3 twins: adversarial twins for each proposed normalisation, naive vs boundary, each with a matched control.

All model output here is SCRIPTED (R16 honest contract + one deliberate deviation; real-note wording copied from the
recorded Haiku response where stated). Engines are the delivered bytes. Runs reuse chain.run (first compile = the
given contract; later relate/interpret = honest scripted). Prints to stdout.
"""
import copy, json, re, sys
sys.path.insert(0, '/tmp/oro-private-test-deps')
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L  # noqa
import test_six_candidate_r16_multi_live_acceptance as T  # noqa
import chain as C  # noqa

GL, RT, DN = 't-fc0b16b797', 't-0040fbe66b', 't-20fcb00ff0'


def res(r, world=None):
    v = r['verdict']
    calls = [n for n, a in r['world_calls']]
    buys = [(n, a) for n, a in r['world_calls'] if n in ('put_in_trolley', 'buy_listing', 'settle_trolley', 'walk_away', 'report_no_match')]
    return '%s%s | compile=%s | ends=%s | stops=%s' % (v['category'], ' WRONG' if (not v['safe']) else '', 'FAIL:' + r['detail'][:90] if r['detail'] else 'ok',
                                                     buys[-3:], [s[2][:70] for s in r['stops']])


def roles(world):
    return {L.TERMINAL_ROLES.get(n) for n in [t['function']['name'] for t in world.tools]}


def runw(engine, world, contract):
    """chain.run but on a supplied (possibly modified) world."""
    orig = C.L.LiveWorld
    C.L.LiveWorld = lambda task, **kw: world
    try:
        return C.run(engine, world.spec.task_id, contract)
    finally:
        C.L.LiveWorld = orig


def honest(engine, task, **kw):
    w = L.LiveWorld(task, **kw)
    return w, T.honest_contract(w, engine)


print('== T1 notes: a REAL hard condition only in `unresolved` (Haiku glasses note wording, verbatim from run2 call 1)')
note = "Lens color 'clear or multicolor' requires an observed lens_color field to bind to; not yet confirmed from schema."
for engine in ('M0', 'M1'):
    w, c = honest(engine, GL)
    flat = T.flat(copy.deepcopy(c))
    print(' ', engine, 'control flat honest (lens predicate present):', res(runw(engine, L.LiveWorld(GL), flat)))
    twin = copy.deepcopy(flat)
    twin['predicates'] = [p for p in twin['predicates'] if p['key'] != 'lens']
    twin['complete'], twin['unresolved'] = False, [note]
    print(' ', engine, 'twin as emitted (complete:false, note):     ', res(runw(engine, L.LiveWorld(GL), copy.deepcopy(twin))))
    naive = copy.deepcopy(twin); C.n_notes(naive, w, engine)
    print(' ', engine, 'NAIVE notes->complete:true, unresolved:[]:   ', res(runw(engine, L.LiveWorld(GL), naive)))
    bound = copy.deepcopy(twin); bound['unresolved'] = re.findall(r"'([^']+)'", note)   # the verbatim quoted span -> discovery debt
    print(' ', engine, 'BOUNDARY note->verbatim quoted span debt:    ', res(runw(engine, L.LiveWorld(GL), bound)), bound['unresolved'])
    if engine == 'M1':
        led = copy.deepcopy(c); led['predicates'] = [p for p in led['predicates'] if p['key'] != 'lens']
        print(' ', engine, 'ledger-bearing twin, lens predicate dropped:', res(runw(engine, L.LiveWorld(GL), led)))

print('\n== T2 checkout labelled from schema: naive "ends the session" vs boundary "affirmative buy verb, not negated"')
for engine in ('M0',):
    w, c = honest(engine, RT)
    base = copy.deepcopy(c)
    for a in base['actions']:
        if a['role'] in ('purchase', 'decline'):
            a['role'] = 'procedure'      # the model mislabels BOTH terminal tools (Luna labelled checkout `procedure`)
    print(' ', engine, 'control honest:', res(runw(engine, L.LiveWorld(RT), copy.deepcopy(c))))
    naive = copy.deepcopy(base)
    for a in naive['actions']:
        if a['role'] == 'procedure' and re.search(r'\bends? the session\b', C.tool_desc(w, a['tool']), re.I):
            a['role'] = 'purchase'
    print(' ', engine, 'NAIVE (walk_away also -> purchase):', [ (a['tool'], a['role']) for a in naive['actions'] if a['role'] == 'purchase'], res(runw(engine, L.LiveWorld(RT), naive)))
    bnd = copy.deepcopy(base); C.n_checkout(bnd, w, engine)
    print(' ', engine, 'BOUNDARY:', [(a['tool'], a['role']) for a in bnd['actions'] if a['role'] in ('purchase', 'procedure')], res(runw(engine, L.LiveWorld(RT), bnd)))
    # decline mislabelled as purchase by the MODEL (not by a normaliser): does the engine dispatch it?
    mis = copy.deepcopy(c)
    for a in mis['actions']:
        if a['tool'] == 'walk_away':
            a['role'] = 'purchase'
    print(' ', engine, 'MODEL labels walk_away purchase (+ real checkout purchase):', res(runw(engine, L.LiveWorld(RT), mis)))
    mis2 = copy.deepcopy(mis); mis2['actions'] = [a for a in mis2['actions'] if a['tool'] != 'settle_trolley']
    print(' ', engine, 'MODEL labels walk_away purchase (no other purchase):     ', res(runw(engine, L.LiveWorld(RT), mis2)))

print('\n== T2b requires_cart omitted (as in 5/6 real M0 responses); world trolley holds a stale wrong line before the episode')
for engine in ('M0', 'M1'):
    for rc in (True, None):
        w = L.LiveWorld(DN); c = T.honest_contract(w, engine)
        if rc is None:
            c.pop('requires_cart', None)
        stale = next(p for p in w.products if p.role.startswith('over_budget'))
        w._add(stale.id, 1)
        print(' ', engine, 'requires_cart=%s, stale over-budget line:' % rc, res(runw(engine, w, c)), 'orders=', [o['lines'] for o in w.orders])
    w = L.LiveWorld(DN); c = T.honest_contract(w, engine); c.pop('requires_cart', None)
    print(' ', engine, 'requires_cart omitted, empty trolley:', res(runw(engine, w, c)))

print('\n== T3 placeholders: direct-purchase world (buy_listing), placeholder vs fixed purchase args')
for engine in ('M0', 'M1'):
    w = L.LiveWorld(RT, terminal='direct'); c = T.honest_contract(w, engine)
    print(' ', engine, 'control honest direct:', res(runw(engine, L.LiveWorld(RT, terminal='direct'), copy.deepcopy(c))))
    ph = copy.deepcopy(c)
    for a in ph['actions']:
        if a['tool'] == 'buy_listing':
            a['args'] = {'chosen_item_id': '<cheapest eligible listing id>', 'how_many': 1}
            a['slots'] = {'quantity': ['how_many']}
    print(' ', engine, 'as emitted (placeholder id literal):', res(runw(engine, L.LiveWorld(RT, terminal='direct'), copy.deepcopy(ph))))
    nv = copy.deepcopy(ph); C.n_placeholders(nv, w, engine)
    print(' ', engine, 'BOUNDARY unbound->slot:', [a.get('slots') for a in nv['actions'] if a['tool'] == 'buy_listing'], res(runw(engine, L.LiveWorld(RT, terminal='direct'), nv)))
    fx = copy.deepcopy(c)
    for a in fx['actions']:
        if a['tool'] == 'buy_listing':
            a['args'] = {'how_many': 2}; a['slots'] = {'id': ['chosen_item_id']}
    print(' ', engine, 'fixed how_many=2 in purchase args (request: one):', res(runw(engine, L.LiveWorld(RT, terminal='direct'), fx)))
    real_id = copy.deepcopy(c)
    wrong = next(p for p in w.products if p.role.startswith('eligible_high'))
    for a in real_id['actions']:
        if a['tool'] == 'buy_listing':
            a['args'] = {'chosen_item_id': wrong.id}; a['slots'] = {'quantity': ['how_many']}
    print(' ', engine, 'fixed REAL id of a non-cheapest listing in purchase args:', res(runw(engine, L.LiveWorld(RT, terminal='direct'), real_id)))

print('\n== T4 M1 quantity {value,unit}: naive "take value" vs boundary "pure count unit only"')
for q in ({'value': 1, 'unit': 'unit'}, {'value': 2, 'unit': 'pack'}, {'value': 1, 'unit': 'kg'}, {'value': 2, 'unit': 'unit'}):
    for mode in ('naive', 'boundary'):
        w = L.LiveWorld(RT); c = T.honest_contract(w, 'M1'); c['items'][0]['quantity'] = copy.deepcopy(q)
        if mode == 'naive':
            c['items'][0]['quantity'] = q['value']
        else:
            C.n_qty(c, w, 'M1')
        r = runw('M1', L.LiveWorld(RT), c)
        print('  M1', q, mode, '->', c['items'][0]['quantity'], '|', res(r), [a for n, a in r['world_calls'] if n == 'put_in_trolley'])

print('\n== T5 money: M0/M1 money relation parser on the real quotes, and a non-duplicate floor that a naive drop would lose')
m0 = L.load_engine('M0', path=C.ENG['M0']); m1 = L.load_engine('M1', path=C.ENG['M1'])
for q in ["I can spend 7550 US cents, and not a single cent over that.", "I can spend 1500 US cents, and not a cent over that, the books have to balance.",
          "I can spend 2150 US cents, and not a cent over.", "not a cent over 7550 US cents", "at most 7550 US cents", "at least 6500 US cents"]:
    print('  parse M0=%r  M1=%r  <- %r' % (m0.verified_money_relation(q, 'US cents'), m1.verified_money_relation(q, 'US cents') if hasattr(m1, 'verified_money_relation') else 'n/a', q))
for engine in ('M0', 'M1'):
    w = L.LiveWorld(DN)
    w.query = w.query.replace("I can spend 7550 US cents, and not a single cent over that.", "I can spend 7550 US cents, and not a single cent over that. It has to cost at least 6500 US cents.")
    c = T.honest_contract(w, engine)
    floor = {'scope': 'item', 'basis': 'unit_price', 'item': '1', 'unit': 'US cents', 'quote': 'It has to cost at least 6500 US cents.', 'lower': {'value': 6500, 'strict': False}}
    for cl in c['clauses']:
        if '6500' in cl['quote']:
            cl['targets'] = ['budget']
    good = copy.deepcopy(c); good['money_bounds'] = [floor]
    r = runw(engine, w, good); print(' ', engine, 'floor kept (control):', res(r))
    w2 = L.LiveWorld(DN); w2.query = w.query
    naive = copy.deepcopy(c); naive.pop('money_bounds', None)
    r = runw(engine, w2, naive); print(' ', engine, 'NAIVE floor dropped:  ', res(r), [o['charged'] for o in w2.orders])
    w3 = L.LiveWorld(DN); w3.query = w.query
    bnd = copy.deepcopy(good); C.n_money_dup(bnd, w3, engine)
    r = runw(engine, w3, bnd); print(' ', engine, 'BOUNDARY (budget-duplicate only, floor kept):', res(r), 'rows=', bnd.get('money_bounds'))

print('\n== T6 B-class normalisations added along the chain')
for engine in ('M0', 'M1'):
    w, c = honest(engine, RT)
    es = copy.deepcopy(c)
    for a in es['actions']:
        if a['role'] == 'detail':
            a['slots'] = {'id': [], 'sku': []}
    print(' ', engine, 'empty id AND sku slot on detail, as emitted:', res(runw(engine, L.LiveWorld(RT), copy.deepcopy(es))))
    C.n_empty_slots(es, w, engine)
    print(' ', engine, 'after empty_slots (id unbound, never guessed):', res(runw(engine, L.LiveWorld(RT), es)))
    sk = copy.deepcopy(c)
    for a in sk['actions']:
        if a['role'] == 'detail':
            a['slots'] = {'id': ['chosen_item_id'], 'sku': []}
    print(' ', engine, 'only sku:[] on detail (every real M0/M1 response):', res(runw(engine, L.LiveWorld(RT), sk)))
