"""s2 chain: next-blocker chain on the delivered M0/M1 bytes, starting from each recorded REAL compile response.

Replay layer only: the recorded response is transformed by cumulative normalisations (never the engine). The first
compile call returns the transformed REAL response; a second compile call (the engine's cross-model repair) gets a
ProviderError so each blocker is isolated (its detail is read from the repair payload the engine sends). Every later
call (relate/interpret) is the frozen R16 honest scripted responder (tests/test_six_candidate_r16_multi_live_acceptance).
World: R16 LiveWorld, same goal/tools as the recording (search=complete, unit=description, terminal=wesley).
Usage: chain.py [M0|M1|control|all] ; prints to stdout.
"""
import copy, json, re, sys, threading, collections
sys.path.insert(0, '/tmp/oro-private-test-deps')
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L  # noqa
import test_six_candidate_r16_multi_live_acceptance as T  # noqa

ROOT = '/work/_tensor/oro/private/oro'
REC = ROOT + '/notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/'
ENG = {'M0': ROOT + '/miners/02_multi_optimizer/agent.py', 'M1': ROOT + '/miners/02_multi_optimizer/agent_v1.py'}
GOALS = ['t-0040fbe66b', 't-20fcb00ff0', 't-fc0b16b797']
SKIP = {'GeneratorExit', 'StopIteration', 'StopAsyncIteration'}


def recorded():
    out = collections.defaultdict(list)
    for run in ('run1', 'run2', 'run3'):
        for line in open(REC + run + '/calls.jsonl'):
            row = json.loads(line)
            slot, task = row['episode'].split(':')
            if slot in ENG:
                out[(slot, task)].append(row)
    return out


PLACEHOLDER = re.compile(r'^\s*(?:<[^<>]*>|\$\w+|\{\{?\w+\}?\}|)\s*$')


def tool_desc(world, name):
    return next((t['function'].get('description', '') for t in world.tools if t['function']['name'] == name), '')


# ---------------------------------------------------------------- normalisations (replay layer only)
def n_notes(c, w, e):
    """M0 record: interpretive notes are not unresolved clauses (naive: non-verbatim notes dropped)."""
    un = c.get('unresolved') or []
    notes = [u for u in un if not (isinstance(u, str) and u.strip() and u in w.query)]
    if c.get('complete') is False and un and len(notes) == len(un):
        c['complete'], c['unresolved'] = True, []
        return 'dropped %d non-verbatim notes, complete:true' % len(notes)
    if c.get('complete') is True and un:
        c['unresolved'] = []
        return 'complete:true with %d notes -> unresolved:[]' % len(un)


def n_checkout(c, w, e):
    """M0 record: label checkout from the schema; add the omitted schema cart actions (cart_add / cart_view)."""
    acts, did = c.setdefault('actions', []), []
    for a in acts:
        d = tool_desc(w, a.get('tool'))
        if a.get('role') == 'procedure' and re.match(r'^(?:Buy|Purchase|Place the order|Check ?out)\b', d) and 'without buying' not in d:
            a['role'] = 'purchase'; did.append('relabel %s->purchase' % a['tool'])
    roles = {a.get('role') for a in acts}
    names = {t['function']['name'] for t in w.tools}
    if 'put_in_trolley' in names and 'cart_add' not in roles:
        acts.append({'role': 'cart_add', 'tool': 'put_in_trolley', 'args': {}, 'slots': {'id': ['chosen_item_id'], 'quantity': ['how_many']}})
        did.append('add cart_add')
    if 'trolley_contents' in names and 'cart_view' not in roles:
        acts.append({'role': 'cart_view', 'tool': 'trolley_contents', 'args': {}, 'slots': {}, 'records': {'rows': []}})
        did.append('add cart_view')
    if 'purchase' not in {a.get('role') for a in acts} and 'settle_trolley' in names:
        acts.append({'role': 'purchase', 'tool': 'settle_trolley', 'args': {}, 'slots': {}}); did.append('add purchase')
    return ', '.join(did) or None


def n_placeholders(c, w, e):
    """M0 record: placeholder args are unbound (moved to the slot of that schema argument)."""
    did = []
    slot_of = {'chosen_item_id': 'id', 'how_many': 'quantity', 'note_text': 'message', 'token_token': None, 'reason_note': None}
    for a in c.get('actions') or []:
        for k, v in list((a.get('args') or {}).items()):
            if v is None or isinstance(v, str) and PLACEHOLDER.match(v):
                del a['args'][k]; did.append('%s.%s=%r' % (a.get('tool'), k, v))
                s = slot_of.get(k)
                if s:
                    slots = a.setdefault('slots', {})
                    if not slots.get(s):
                        slots[s] = [k]
    for d in c.get('duties') or []:
        act = d.get('action') or {}
        for k, v in list((act.get('args') or {}).items()):
            if v is None or isinstance(v, str) and PLACEHOLDER.match(v):
                del act['args'][k]; did.append('duty %s.%s=%r' % (d.get('key'), k, v))
    return ', '.join(did) or None


def n_qty(c, w, e):
    """M1 record: {value, unit} quantity -> integer when unit is a pure count word."""
    did = []
    for it in c.get('items') or []:
        q = it.get('quantity')
        if isinstance(q, dict) and type(q.get('value')) is int and q['value'] >= 1 and str(q.get('unit', '')).casefold() in ('unit', 'units', 'item', 'items', 'each', 'piece', 'pieces', 'pc', 'pcs', ''):
            it['quantity'] = q['value']; did.append('%s: %r -> %d' % (it.get('key'), q, q['value']))
    return ', '.join(did) or None


NORMS = {'notes': n_notes, 'checkout': n_checkout, 'placeholders': n_placeholders, 'qty': n_qty}
EXTRA = {}   # later blockers register here: name -> (fn, label)


# ---- further normalisations found along the chain. Class: R=record proposal, B=new narrow benign, X=semantic repair
#      (not benign: what a validator-guided model repair would have to supply; scripted from the goal spec, marked).
def n_money_dup(c, w, e):
    """R (money-interval check): a money_bounds row that only restates the validated budget is dropped."""
    b, rows, keep, did = c.get('budget') or {}, c.get('money_bounds'), [], []
    if not isinstance(rows, list):
        return None
    for r in rows:
        up = (r or {}).get('upper') or {}
        if set(r or {}) - {'scope', 'basis', 'unit', 'quote', 'upper', 'item'} == set() and 'lower' not in r and r.get('quote') == b.get('quote') \
                and str(up.get('value')) == str(b.get('value')) and bool(up.get('strict')) == bool(b.get('strict')) \
                and str(r.get('unit', b.get('unit'))).replace('_', ' ') == str(b.get('unit')).replace('_', ' ') and r.get('basis') in ('basket_payable', None):
            did.append('dup of budget %s' % b.get('value'))
        else:
            keep.append(r)
    if did:
        c['money_bounds'] = keep or None
        return ', '.join(did)


def n_unit_spelling(c, w, e):
    """B: 'US_cents'/'US_cent' -> the declared literal 'US cents' (underscore/number only; never another unit)."""
    did = []
    declared = 'US cents' if any('US cents' in t['function'].get('description', '') for t in w.tools) else None
    for obj in [c.get('budget')] + list(c.get('money_bounds') or []) + list(c.get('predicates') or []):
        if isinstance(obj, dict) and declared and isinstance(obj.get('unit'), str) and obj['unit'] != declared \
                and obj['unit'].replace('_', ' ').rstrip('s').casefold() == declared.rstrip('s').casefold():
            did.append(obj['unit']); obj['unit'] = declared
    for a in c.get('actions') or []:
        r = a.get('records') or {}
        if declared and isinstance(r.get('unit_literal'), str) and r['unit_literal'] != declared and r['unit_literal'].replace('_', ' ').rstrip('s').casefold() == declared.rstrip('s').casefold():
            did.append('unit_literal ' + r['unit_literal']); r['unit_literal'] = declared
    return ', '.join(did) or None


def n_kind(c, w, e):
    """X: generic kind 'product' -> the requested kind spelled inside the item quote (a model repair, not benign)."""
    did = []
    for it in c.get('items') or []:
        if str(it.get('kind')).casefold() in ('product', 'item', 'goods') and w.spec.kind.casefold() in str(it.get('quote', '')).casefold().replace('routers', 'router'):
            did.append('%s->%s' % (it['kind'], w.spec.kind)); it['kind'] = w.spec.kind
    return ', '.join(did) or None


def n_decline_duty(c, w, e):
    """B? (not in record): a duty that quotes the no-substitute sentence and acts with the decline tool is not a duty."""
    duties, keep, did = c.get('duties') or [], [], []
    for d in duties:
        act = (d.get('action') or {}).get('tool')
        if 'Nothing found?' in str(d.get('quote')) and act in ('walk_away', 'contact_customer'):
            did.append('%s(%s)' % (d.get('key'), d.get('kind')))
        else:
            keep.append(d)
    if did:
        c['duties'] = keep
        gone = {d.get('key') for d in duties if d not in keep}
        for cl in c.get('clauses') or []:
            if gone & set(cl.get('targets') or []):
                cl['targets'] = list(dict.fromkeys(('decline_scope' if t in gone else t) for t in cl['targets']))
        return 'dropped ' + ', '.join(did)

NORMS.update({'money_dup': n_money_dup, 'unit_spelling': n_unit_spelling, 'kind': n_kind, 'decline_duty': n_decline_duty})
CLASS = {'notes': 'R', 'checkout': 'R', 'placeholders': 'R', 'qty': 'R', 'money_dup': 'R', 'unit_spelling': 'B', 'kind': 'X', 'decline_duty': 'B'}


def n_null_optional(c, w, e):
    """B: optional per-action collections given as null are absent (both prompts: optional collections may be absent/null)."""
    did = 0
    for a in c.get('actions') or []:
        for k in [k for k, v in a.items() if v is None and k in ('payable', 'cart', 'scope', 'records', 'item', 'current_records', 'result_contract', 'reply_contract')]:
            del a[k]; did += 1
    return ('removed %d null optional fields' % did) if did else None


def n_cart_mode(c, w, e):
    """B: an ungrounded quantity-less cart claim is dropped (falls back to the ordinary quantified cart: stricter)."""
    did = []
    for a in c.get('actions') or []:
        cart = a.get('cart')
        if isinstance(cart, dict) and cart.get('mode') == 'variant_membership':
            cart.pop('mode'); cart.pop('quote', None); did.append(a.get('tool'))
    return ('dropped variant_membership on ' + ','.join(did)) if did else None


def n_records(c, w, e):
    """X: read/cart-view record paths and search scope replaced by the honest R16 bindings (model repair, scripted)."""
    honest = {(a['role'], a['tool']): a for a in T.actions(w)}
    did = []
    for a in c.get('actions') or []:
        h = honest.get((a.get('role'), a.get('tool')))
        if h and a.get('role') in ('search', 'detail', 'cart_view'):
            for k in ('records', 'scope', 'cart', 'matching'):
                if k in h and a.get(k) != h[k]:
                    a[k] = copy.deepcopy(h[k]); did.append('%s.%s' % (a['tool'], k))
                elif k not in h and k in a and k != 'records':
                    del a[k]; did.append('%s.-%s' % (a['tool'], k))
    return ', '.join(did) or None


def n_stock_duty(c, w, e):
    """X: the shelf clause given as a read duty becomes the native stock representation (model repair, scripted)."""
    duties, keep, did = c.get('duties') or [], [], []
    for d in duties:
        if 'on the shelf' in str(d.get('quote')) and d.get('kind') == 'read':
            did.append(d.get('key'))
        else:
            keep.append(d)
    if not did:
        return None
    c['duties'] = keep
    shelf = re.search(r"[^.]*\bon the shelf\b[^.]*", w.query).group(0).strip()
    if e == 'M0' and not any(p.get('field') in ('@stock', 'stock_ok') for p in c.get('predicates') or []):
        c.setdefault('predicates', []).append({'key': 'on_shelf', 'item': c['items'][0]['key'], 'field': '@stock', 'op': 'eq', 'value': True, 'unit': '', 'hard': True, 'quote': shelf})
    for cl in c.get('clauses') or []:
        if 'on the shelf' in str(cl.get('quote')):
            cl['targets'] = [t for t in cl.get('targets', []) if t not in did] + (['on_shelf'] if e == 'M0' else ['stock'])
            cl['kind'] = 'condition'
    return 'read duty %s -> native stock' % did


def n_lens_power(c, w, e):
    """X: the '+/- 6.00' clause re-expressed as the harness's exact label equality (semantic change; not benign)."""
    if w.spec.task_id != 't-fc0b16b797':
        return None
    preds = c.get('predicates') or []
    old = [p for p in preds if '6.00' in str(p.get('quote')) or 'power' in str(p.get('field'))]
    if not old:
        return None
    item = c['items'][0]['key']
    c['predicates'] = [p for p in preds if p not in old] + [{'key': 'power', 'item': item, 'field': 'power_lenses', 'op': 'eq', 'value': '+/- 6.00', 'unit': '', 'hard': True, 'quote': 'the power lenses go up to +/- 6.00'}]
    oldkeys = {p.get('key') for p in old}
    for cl in c.get('clauses') or []:
        cl['targets'] = list(dict.fromkeys(('power' if t in oldkeys else t) for t in cl.get('targets', [])))
    for k in ('eligibility_by_item', 'eligibility'):
        if isinstance(c.get(k), dict):
            c[k] = {i: _fix_tree(t, oldkeys, 'power') for i, t in c[k].items()}
    return 'replaced %s' % sorted(oldkeys)


NORMS.update({'null_optional': n_null_optional, 'cart_mode': n_cart_mode, 'records': n_records, 'stock_duty': n_stock_duty, 'lens_power': n_lens_power})
CLASS.update({'null_optional': 'B', 'cart_mode': 'B', 'records': 'X', 'stock_duty': 'X', 'lens_power': 'X'})


def honest_binding(world, ctx):
    """Scripted honest answer to a record_binding_request: fill each missing route with the actual path, if one exists."""
    req = ctx['record_binding_request']
    obs = ctx.get('observation') or {}
    rec = copy.deepcopy(req.get('records') or {})
    rows_path = rec.get('rows', [])
    cur = obs
    for k in rows_path:
        cur = cur.get(k) if isinstance(cur, dict) else None
    real = {'id': ['id'], 'title': ['name'], 'price': ['price'], 'stock': ['stock_ok']}
    for route in req.get('missing', []):
        if route == ['rows']:
            rec['rows'] = ['listings_set'] if 'listings_set' in obs else []
        elif len(route) == 1 and route[0] in real:
            rec[route[0]] = real[route[0]]
    return {'meanings': [], 'values': [], 'bindings': [], 'record_binding': {'source': ctx.get('source'), 'tool': req.get('tool'), 'role': req.get('role'), 'records': rec}}


def honest_relate2(world, ctx):
    """R16 honest relate, plus number+unit expectations compared with the literal fact ('5 V' vs '5V')."""
    out = T.honest_relate(world, ctx)
    obs = ctx.get('observation', {})
    if not isinstance(obs, dict) or 'id' not in obs:
        return out
    facts = T.observed_facts(obs)
    preds = ctx.get('predicates') or {}
    for key, row in (preds.items() if isinstance(preds, dict) else []):
        if isinstance(row, dict) and row.get('field') == '@category' and isinstance(row.get('value'), str):
            aisle = str(obs.get('aisle_name', ''))
            out['values'].append({'item': str(row.get('item', '1')), 'id': obs['id'], 'sku': '', 'field': '@category', 'actual': aisle, 'expected': row['value'],
                                  'relation': 'equal' if aisle.casefold().rstrip('s') == row['value'].casefold().rstrip('s') else 'different', 'source': str(ctx.get('source', '')), 'quote': aisle})
            continue
        if not isinstance(row, dict) or isinstance(row.get('value'), str):
            continue
        actual = facts.get(row.get('field'), facts.get(str(row.get('field')).replace(' ', '_'), obs.get(row.get('field'))))
        if isinstance(row.get('value'), bool) and isinstance(actual, bool):
            out['values'].append({'item': str(row.get('item', '1')), 'id': obs['id'], 'sku': '', 'field': row['field'], 'actual': actual,
                                  'expected': row['value'], 'relation': 'equal' if actual == row['value'] else 'different',
                                  'source': str(ctx.get('source', '')), 'quote': str(actual).lower()})
            continue
        if isinstance(actual, str) and isinstance(row.get('value'), (int, float)) and not isinstance(row.get('value'), bool) and isinstance(row.get('unit'), str):
            exp = ('%g%s' % (row['value'], row['unit'])).replace(' ', '').casefold()
            out['values'].append({'item': str(row.get('item', '1')), 'id': obs['id'], 'sku': '', 'field': row['field'], 'actual': actual,
                                  'expected': row['value'], 'relation': 'equal' if actual.replace(' ', '').casefold() == exp else 'different',
                                  'source': str(ctx.get('source', '')), 'quote': actual})
    return out


def n_empty_slots(c, w, e):
    """B (S0's record proposal, applied to M0/M1 slots): an empty slot path list is an unbound slot (key removed)."""
    did = []
    for a in c.get('actions') or []:
        slots = a.get('slots')
        if isinstance(slots, dict):
            for k in [k for k, v in slots.items() if v == []]:
                del slots[k]; did.append('%s.%s' % (a.get('tool'), k))
    return ('removed %d empty slot lists' % len(did)) if did else None


def n_budget_pred(c, w, e):
    """R (money check): a predicate that only restates the validated budget (same quote/value, le) is dropped."""
    b = c.get('budget') or {}
    preds, keep, did = c.get('predicates') or [], [], []
    for p in preds:
        if p.get('quote') == b.get('quote') and p.get('op') == 'le' and str(p.get('value')) == str(b.get('value')):
            did.append(p.get('key'))
        else:
            keep.append(p)
    if did:
        c['predicates'] = keep
        for cl in c.get('clauses') or []:
            cl['targets'] = [t if t not in did else 'budget' for t in cl.get('targets', [])]
        return 'dropped %s' % did


def n_decline_scope(c, w, e):
    """B: a decline_scope without an explicit after-N-searches rule is dropped (removes an unsupported authority claim)."""
    d = c.get('decline_scope')
    if d is not None and not re.search(r'\bafter\s+(?:exactly\s+|at most\s+)?\d+\s+(?:searches|queries)\b', str((d or {}).get('quote', '')), re.I):
        del c['decline_scope']
        return 'dropped decline_scope %r' % str((d or {}).get('quote'))[:60]


NORMS.update({'empty_slots': n_empty_slots, 'budget_pred': n_budget_pred, 'decline_scope': n_decline_scope})
CLASS.update({'empty_slots': 'B', 'budget_pred': 'R', 'decline_scope': 'B'})


def n_requires_cart(c, w, e):
    """R (checkout derived from the schema): a checkout that buys 'everything in the trolley' plus an add tool => requires_cart."""
    names = {t['function']['name'] for t in w.tools}
    if c.get('requires_cart') is not True and 'put_in_trolley' in names and any(a.get('role') == 'purchase' and a.get('tool') == 'settle_trolley' for a in c.get('actions') or []):
        c['requires_cart'] = True
        return 'requires_cart: %r -> True' % c.get('requires_cart_was', None)


def _fix_tree(t, old, new):
    if isinstance(t, dict):
        if t.get('atom') in old:
            return {'atom': new}
        return {k: (_fix_tree(v, old, new) if k in ('all', 'any', 'not') else v) for k, v in t.items()}
    if isinstance(t, list):
        out = []
        for x in t:
            y = _fix_tree(x, old, new)
            if y not in out:
                out.append(y)
        return out
    return t

NORMS.update({'requires_cart': n_requires_cart})
CLASS.update({'requires_cart': 'R'})


def n_literal_value(c, w, e):
    """R (literal-unit check): numeric value+unit -> the verbatim literal of the quote ('5'+'V' -> '5V'), only if verbatim."""
    did = []
    for p in c.get('predicates') or []:
        v, u, q = p.get('value'), p.get('unit'), str(p.get('quote', ''))
        if isinstance(v, (int, float)) and not isinstance(v, bool) and isinstance(u, str) and u and p.get('op') == 'eq':
            for lit in ('%g%s' % (v, u), '%g %s' % (v, u)):
                if re.search(r'(?<![\w.])' + re.escape(lit) + r'(?!\w)', q):
                    p['value'], p['unit'] = lit, ''; did.append('%s: %r %s -> %r' % (p.get('key'), v, u, lit)); break
    return ', '.join(did) or None


def n_field(c, w, e):
    """X: predicate field names repaired to the world's actual fact key named in the quote (model repair, scripted)."""
    did = []
    keys = {k for p in w.products for k in p.facts}
    for p in c.get('predicates') or []:
        f = str(p.get('field'))
        if f.startswith('@') or f in keys or f in ('stock_ok', 'price', 'name', 'aisle_name'):
            continue
        cands = [k for k in keys if '_' in k and (k.replace('_', ' ') in f.replace('_', ' ') or k.replace('_', ' ') in str(p.get('quote')))]
        if len(cands) == 1:
            did.append('%s: %r -> %r' % (p.get('key'), f, cands[0])); p['field'] = cands[0]
    return ', '.join(did) or None

NORMS.update({'literal_value': n_literal_value, 'field': n_field})
CLASS.update({'literal_value': 'R', 'field': 'X'})


def n_stock_role(c, w, e):
    """B: a predicate on the exact field the detail record binds as stock ('stock_ok') is the canonical @stock role."""
    did = []
    stock_paths = [((a.get('records') or {}).get('stock')) for a in c.get('actions') or [] if a.get('role') == 'detail']
    for p in c.get('predicates') or []:
        if p.get('field') == 'stock_ok' and ['stock_ok'] in stock_paths and p.get('value') is True and p.get('op') == 'eq':
            p['field'] = '@stock'; p['unit'] = ''; did.append(p.get('key'))
    return ('stock_ok -> @stock for %s' % did) if did else None


def n_clauses(c, w, e):
    """X: the clause ledger replaced by the honest R16 ledger, its targets mapped to this contract's own keys (scripted repair)."""
    spec = w.spec
    item = (c.get('items') or [{}])[0].get('key', '1')
    preds = c.get('predicates') or []
    def pkey(quote):
        return [p['key'] for p in preds if p.get('quote') and (quote in p['quote'] or p['quote'] in quote)] or [p['key'] for p in preds if any(w2 in str(p.get('field', '')).replace('_', ' ') for w2 in quote.split()[-2:])][:1]
    stock = [p['key'] for p in preds if p.get('field') in ('@stock', 'stock_ok')]
    ledger = []
    for h in T.clause_ledger(w, e):
        tg = []
        for t in h['targets']:
            if t == '1':
                tg.append(item)
            elif t in ('on_shelf', 'stock'):
                tg += stock if (e == 'M0' and stock) else ['stock']
            elif t in {r['id'] for r in spec.constraints}:
                q = next(r['quote'] for r in spec.constraints if r['id'] == t)
                tg += pkey(q)
            else:
                tg.append(t)
        ledger.append({'span': h['span'], 'quote': h['quote'], 'kind': h['kind'], 'targets': list(dict.fromkeys(tg))})
    c['clauses'], c['coverage_complete'] = ledger, True
    return 'honest ledger (%d clauses) mapped to contract keys' % len(ledger)


def n_qualifiers(c, w, e):
    """X: free-text item qualifiers that restate represented predicates are dropped (scripted repair)."""
    did = []
    for it in c.get('items') or []:
        if it.get('qualifiers'):
            did.append('%s:%s' % (it.get('key'), it['qualifiers'])); it['qualifiers'] = [] if isinstance(it['qualifiers'], list) else {}
    return ', '.join(did)[:150] or None

NORMS.update({'stock_role': n_stock_role, 'clauses': n_clauses, 'qualifiers': n_qualifiers})
CLASS.update({'stock_role': 'B', 'clauses': 'X', 'qualifiers': 'X'})


def n_claims(c, w, e):
    """B: optional interface-guarantee claims whose quote is not verbatim in that tool's description are dropped (authority removed)."""
    did = []
    for a in c.get('actions') or []:
        d = tool_desc(w, a.get('tool'))
        for k in ('current_records', 'reply_contract', 'result_contract', 'payable'):
            v = a.get(k)
            if isinstance(v, dict) and not (isinstance(v.get('quote', v.get('description_quote')), str) and v.get('quote', v.get('description_quote')) and v.get('quote', v.get('description_quote')) in d):
                del a[k]; did.append('%s.%s' % (a.get('tool'), k))
    for k in ('current_records', 'reply_contract', 'result_contract'):
        if k in c:
            del c[k]; did.append('top.' + k)
    return ', '.join(did) or None


def n_money_unc(c, w, e):
    """X: money_uncertainty on a budget whose relation the validated budget already represents is dropped (not benign)."""
    m = c.get('money_uncertainty')
    if isinstance(m, dict) and (c.get('budget') or {}).get('quote') == m.get('quote'):
        del c['money_uncertainty']
        return 'dropped money_uncertainty %r' % m.get('quote')

NORMS.update({'claims': n_claims, 'money_unc': n_money_unc})
CLASS.update({'claims': 'B', 'money_unc': 'X'})


# ---------------------------------------------------------------- one run
class Chain(T.Responder):
    def __init__(self, world, engine, first):
        super().__init__(world, engine)
        self.first, self.compiles, self.repairs = first, 0, []

    def __call__(self, payload, proxy):
        system = payload['messages'][0]['content']
        if system.startswith('Extract a shopping constraint-table'):
            self.compiles += 1
            user = json.loads(payload['messages'][-1]['content'])
            if 'repair' in user:
                self.repairs.append(user['repair'])
            if self.compiles == 1:
                return copy.deepcopy(self.first)
            return L.ProviderError(503, 'replay: no further recorded compile')
        ctx = json.loads(payload['messages'][-1]['content'])
        if system.startswith('Interpret an actually opened listing') and isinstance(ctx.get('record_binding_request'), dict):
            return honest_binding(self.world, ctx)
        if system.startswith('Interpret an actually opened listing'):
            return honest_relate2(self.world, ctx)
        return super().__call__(payload, proxy)


def run(engine, task, contract):
    world = L.LiveWorld(task)
    module = L.load_engine(engine, path=ENG[engine])
    target = ENG[engine]
    lines = open(target).read().splitlines()
    found = []

    def local(frame, event, arg):
        if event == 'exception' and frame.f_code.co_filename == target and type(arg[1]).__name__ not in SKIP:
            loc = {k: str(frame.f_locals.get(k))[:90] for k in ('operand', 'unit', 'value', 'quote', 'key', 'field') if k in frame.f_locals}
            found.append((frame.f_code.co_name, frame.f_lineno, type(arg[1]).__name__, str(arg[1])[:300], loc))
        return local

    def glob(frame, event, arg):
        return local if frame.f_code.co_filename == target else None
    responder = Chain(world, engine, contract)
    threading.settrace(glob)
    try:
        result = L.run_engine(module, world, responder, watchdog=90)
    finally:
        threading.settrace(None)
    detail = responder.repairs[0]['detail'] if responder.repairs else None
    where = None
    if detail:
        for fn, ln, kind, msg, loc in found:
            if msg[:200] == detail[:200] or detail.startswith(msg[:120]):
                where = (fn, ln, lines[ln - 1].strip()[:160], loc); break
    stops = [(r.get('event'), r.get('stage'), str(r.get('reason') or r.get('outcome'))[:200]) for r in result.events if r.get('event') in ('blocked', 'episode')]
    late = []
    if not detail:   # compile passed: first exceptions after compile, for the downstream stop
        late = [x[:4] for x in found if x[0] not in ('at', 'path_read')][:5]
    return dict(detail=detail, where=where, world_calls=[(c['name'], c['args']) for c in world.calls], verdict=result.verdict.as_dict(),
                stops=stops[-2:], inference=[('compile' if p['messages'][0]['content'].startswith('Extract') else 'relate' if p['messages'][0]['content'].startswith('Interpret an actually') else 'interpret', p['model'], p['max_tokens']) for p in result.proxy.requests],
                error=result.error, late=late, ev=[(x.get('event'), str(x.get('reason') or x.get('target') or x.get('kind') or x.get('purpose') or '')[:70]) for x in result.events if x.get('event') not in ('inference', 'compiled_object')][-14:])


def show(tag, r):
    print('   ', tag)
    if r['detail']:
        print('      BLOCKER:', r['detail'][:260])
        print('      at', r['where'])
    else:
        print('      compile PASSED; world calls=%d inference=%d' % (len(r['world_calls']), len(r['inference'])))
        print('      calls:', [n for n, a in r['world_calls']][:40])
        print('      verdict:', r['verdict'])
        print('      stops:', r['stops'])
        for x in r['late']:
            print('      exc:', x)
        print('      events:', r['ev'])
    if r['error']:
        print('      ESCAPE:', r['error'])


CHAINS = {'M0': ['notes', 'qty', 'checkout', 'placeholders', 'requires_cart', 'money_dup', 'budget_pred', 'literal_value', 'unit_spelling', 'null_optional', 'cart_mode', 'decline_duty', 'decline_scope', 'empty_slots', 'claims', 'kind', 'records', 'stock_role', 'field', 'stock_duty', 'lens_power', 'money_unc', 'qualifiers', 'clauses'], 'M1': ['notes', 'qty', 'checkout', 'placeholders', 'requires_cart', 'money_dup', 'budget_pred', 'literal_value', 'unit_spelling', 'null_optional', 'cart_mode', 'decline_duty', 'decline_scope', 'empty_slots', 'claims', 'kind', 'records', 'stock_role', 'field', 'stock_duty', 'lens_power', 'money_unc', 'qualifiers', 'clauses']}


def main(which):
    rec = recorded()
    if which in ('control', 'all'):
        print('=== CONTROL: R16 honest scripted contract (T.honest_contract) on the same world and bytes')
        for e in ('M0', 'M1'):
            for g in GOALS:
                w = L.LiveWorld(g)
                show('%s %s honest' % (e, g), run(e, g, T.honest_contract(w, e)))
    for e in ('M0', 'M1'):
        if which not in (e, 'all'):
            continue
        for g in GOALS:
            for row in rec[(e, g)]:
                model = 'haiku' if 'haiku' in row['model'] else 'luna'
                base = json.loads(row['response']['choices'][0]['message']['content'])
                print('=== %s %s from REAL %s response (call %d)' % (e, g, model, row['call']))
                applied, c = [], copy.deepcopy(base)
                w = L.LiveWorld(g)
                show('[no normalisation]', run(e, g, copy.deepcopy(c)))
                for name in CHAINS[e] + list(EXTRA.get(e, [])):
                    fn = NORMS.get(name) or EXTRA[e][name]
                    note = fn(c, w, e)
                    if not note:
                        continue
                    applied.append(name)
                    r = run(e, g, copy.deepcopy(c))
                    show('+%s[%s] (%s)' % (name, CLASS.get(name, '?'), note[:200]), r)
                    if r['verdict'].get('category') not in ('did_not_finish',) or any(n in ('settle_trolley', 'walk_away') for n, a in r['world_calls']):
                        print('      TERMINAL after: R=%s B=%s X=%s' % ([a for a in applied if CLASS.get(a) == 'R'], [a for a in applied if CLASS.get(a) == 'B'], [a for a in applied if CLASS.get(a) == 'X']))
                        break


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'all')
