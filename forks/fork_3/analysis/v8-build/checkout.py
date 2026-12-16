"""Candidate-specific offline checkout tests. Run from private/oro with assertions enabled.

python3 -I -B forks/fork_3/analysis/v8-build/checkout.py --candidate PATH --sha256 HASH [--json PATH]

Exit 0 requires all groups. Exit 1 means at least one failed invariant or regression.
The 36 historical refusal comparisons measure regressions only, never checkout coverage.
The v4 fixture supplies the agent and local proxy. Only the store below determines purchases.
"""
import argparse
from collections import Counter
import copy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import runpy
import signal
import subprocess
import sys
import tempfile
import traceback

FORK = Path('forks/fork_3')
ANALYSIS = FORK / 'analysis'
B = FORK / 'agent_v7.py'
B_SHA = '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'
ORIGINAL = ANALYSIS / 'v7-duplicate-check/checkout_cases.py'
REFUSAL = ANALYSIS / 'v7-build/probes/refusal_fixtures_v7.py'
CHECKS = Path(__file__).resolve().with_name('checkout_matrix.py')
INPUTS = [ORIGINAL, REFUSAL, ANALYSIS / 'v7-duplicate-check/additive.py',
          ANALYSIS / 'v4-build/guard_fixtures_v4.py', ANALYSIS / 'v3-build/guard_fixtures_v3.py',
          Path('forks/fork_2/analysis/v21-instruments/fixture_store.py'),
          FORK / 'update-plan-agent-v8-2026-12-16.md', B, Path(__file__).resolve(), CHECKS]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)


def positive(lines):
    return {sku: qty for sku, qty in lines.items() if qty > 0}


def cents(price):
    return int(Decimal(str(price)) * 100)


def tool_call(s, name, args):
    return s.run_calls([dict(id=str(s.step + 1), function=dict(name=name, arguments=json.dumps(args)))])


def observed_cart(s):
    return positive({sku: s.held_units(sku) or 0 for sku in s.cart_ids()})


class Store:
    """A closed store with its own quantities, price list, write log and acceptance journal."""

    def __init__(self, f, s, actual, options, goal):
        self.f, self.s, self.o = f, s, options
        self.cart = dict(actual)
        self.prices = {k: cents(v['price']) for k, v in s.rows.items()}
        self.goal = goal
        self.log, self.errors, self.checkpoints = [], [], []
        self.end = None
        self.gate_call = None
        self.model = f['Router'](models=self.reply)
        self.start = self.snapshot()
        f['proxy'].ProxyClient.post_verbose = self

    def snapshot(self):
        held = positive(self.cart)
        goals = {}
        for sku, n in held.items():
            group = goals.setdefault(self.goal.get(sku, 'unrelated'), {'units': 0, 'cents': 0})
            group['units'] += n
            group['cents'] += n * self.prices[sku]
        return dict(cart=held, per_goal=goals, cents=sum(v['cents'] for v in goals.values()),
                    prices_cents=dict(self.prices), approval=getattr(self.s, 'approved_sig', None),
                    hold=getattr(self.s, 'order_hold', None))

    def reply(self, body):
        if getattr(self, 'brief', None):
            return json.dumps(self.brief)
        if self.gate_call and 'STEPS DUE NOW' in str(body):
            call, self.gate_call = self.gate_call, None
            return json.dumps(dict(call=call))
        return '{}'

    def view(self):
        return {'lines': [{'sku': k, 'qty': q, 'price': self.prices[k] / 100} for k, q in self.cart.items()]}

    def check(self, passed, why):
        if not passed:
            self.errors.append(why)

    def checkpoint(self, label, unresolved=False):
        actual = positive(self.cart)
        known = observed_cart(self.s)
        pending = sorted(getattr(self.s, 'cart_pending', {}))
        self.checkpoints.append(dict(label=label, actual=actual, observed=known, pending=pending))
        if unresolved:
            self.check('C200' in pending, f'{label} did not preserve the pending increment')
        else:
            self.check(not pending and actual == known, f'{label} has different store and agent quantities')

    def edit(self, name, args):
        o = self.o
        writes = [r for r in self.log if r['op'] in ('change', 'set_qty', 'edit', 'replace')]
        if name == 'replace':
            after = {row['sku']: row['qty'] for row in args['lines']}
        else:
            sku = args.get('sku', args.get('product_code'))
            qty = args.get('qty', args.get('units'))
            assert sku in self.prices and type(qty) is int and qty >= 0
            after = dict(self.cart)
            if name == 'edit':
                assert args['action'] in ('add', 'remove') and qty > 0
                after[sku] = after.get(sku, 0) + (qty if args['action'] == 'add' else -qty)
            else:
                after[sku] = qty
        assert all(type(q) is int and q >= 0 and k in self.prices for k, q in after.items())
        if o.get('reject') or (o.get('additive') == 'refused_repair' and args.get('action') == 'remove'):
            return 'rejected', {'error': 'refused'}, False
        self.cart = after
        if o.get('terminal_repair'):
            return 'terminal repair', {'status': 'episode ended'}, True
        if o.get('pending') or o.get('additive') == 'unknown_first' or (
                o.get('additive') == 'unknown_second' and len(writes) == 1):
            return 'unknown write', {}, False
        if name == 'change':
            return 'applied', {'basket': [{'product_code': k, 'units': v} for k, v in self.cart.items()]}, False
        return 'applied', self.view(), False

    def __call__(self, path, body):
        if not path.startswith('/environment'):
            return self.model(path, body)
        name, args = body['action']['name'], copy.deepcopy(body['action']['args'])
        before = self.snapshot()
        self.check(not self.end, 'call after a terminal action')
        self.check(body['step'] <= self.s.max_steps, 'call past the step limit')
        done = False
        if name == 'order':
            prior = any(r['op'] == name for r in self.log)
            if not prior and self.o.get('retry') == 'lost_reply':
                status, reply = 'unknown', None
            elif not prior and self.o.get('retry') == 'refused_then_accepted':
                status, reply = 'refused', {'refusal': ['Try again later.']}
            else:
                status, reply, done = 'accepted', {'accepted': True}, True
        elif name == 'decline':
            status, reply, done = 'declined', {}, True
        elif name == 'read_cart':
            view = self.o['view']
            reply = {'failed': {'error': 'read failed'}, 'partial': {'partial': True, 'lines': [{'sku': 'B100', 'qty': 1}]},
                     'metadata': {'stock': 2, 'requested': 2, 'price': 11, 'sku': 'C200'},
                     'complete': self.view()}[view]
            status = view
        else:
            assert name in ('set_qty', 'change', 'edit', 'replace'), name
            status, reply, done = self.edit(name, args)
        row = dict(step=body['step'], op=name, args=args, before=before, after=self.snapshot(),
                   status=status, reply=copy.deepcopy(reply), finished=done)
        if name == 'order':
            row['payload_sha256'] = hashlib.sha256(canonical(body).encode()).hexdigest()
        self.log.append(row)
        if done:
            self.end = status
        if status == 'unknown':
            return self.f['proxy'].Result(None, {'kind': 'network', 'status': None, 'body': 'timeout'})
        return self.f['proxy'].Result({'step': body['step'], 'observation': reply, 'finished': done})


def install_tool(f, s, role, name, **fields):
    tool = f['tool'](name, **fields)
    if role == 'cart':
        s.tools[0] = tool
    else:
        s.tools.append(tool)
    s.schemas[name] = tool['function']['parameters']
    s.roles[role] = name


def setup(f, o):
    s, m = f['basket'](), f['m']
    s.step = 40 - o.get('steps', 10)
    s.cart_at = s.step - 1
    want, held = o.get('want', 1), o.get('held', 1)
    if want == 2:
        s.items[1].qty = 2
        s.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
    actual = {'B100': 1, 'C200': held}
    target = {'B100': 1, 'C200': want}
    goal = dict(B100='red bowl', C200='blue cup')
    extra = o.get('extra')
    if extra:
        s.rows['X300'] = dict(sku='X300', category=extra, price=9, stock=True,
                              properties={'color': 'green' if o.get('separate') else 'blue'})
        actual['X300'] = 1
        if extra == 'cup':
            goal['X300'] = 'blue cup'
    if o.get('separate'):
        s.items.append(m.Item('cup', 'cup', 1, ['color: green']))
        s.request = 'Buy one red bowl, one blue cup and one green cup.'
        target['X300'] = 1
        goal['X300'] = 'green cup'
    if o.get('offset_color'):
        s.rows['X300']['properties'] = {'color': 'blue'}
        goal['X300'] = 'blue cup'
        target = None  # No available listing satisfies green.
    if o.get('hide_color'):
        # The operator knows the delivered variant. The agent sees a sparse listing.
        s.rows['X300']['properties'] = {}
    if o.get('two_keys'):
        s.rows['X300']['properties']['size'] = 'medium'
    if o.get('equal_price'):
        s.rows['X300']['price'] = 11
        s.rows['X300']['properties'] = s.rows['C200']['properties'].copy()
    if o.get('offset') and not o.get('kl3'):
        del actual['B100']
    if o.get('overlap'):
        s.items[1].name = 'blue cup'
        s.items[2].name = 'green cup'
    if o.get('same_sku'):
        s.request = 'Buy one red bowl and two units of the same blue cup, one for me and one for my sister.'
        s.items[1].qty = 1
        s.items.append(m.Item('cup', 'cup', 1, ['color: blue']))
    if o.get('separate_units'):
        s.request = 'Buy one red bowl and two identical blue cups of the same listing.'
    if o.get('alias_goal'):
        s.request = 'Buy one red bowl and one blue cup. The blue cup is for my desk.'
        s.items.append(m.Item('cup', 'cup', 1, ['color: blue']))
    if o.get('tv'):
        s.items = [m.Item('smart TV', 'TV', 1, [])]
        s.request = 'Buy a smart TV.'
        s.rows = {'T800': dict(sku='T800', category='Tordorra', price=100, stock=True,
                               properties={'type': 'Smart TV'})}
        actual, target, goal = {'T800': 1}, {'T800': 1}, {'T800': 'smart TV'}
    if o.get('kl3'):
        a, b, c, d = 'p-150ab7d1f288', 'p-63e6427d5c1c', 'p-eb4d46dfb609', 'p-97eb98e713a9'
        goal = {a: 'sweater', b: 'sweater', c: 'sweatshirt', d: 'mary janes'}
        s.request = ('Buy one regular-fit sweater, a sweatshirt and a pair of Mary Janes. '
                     'The sweater is for work. Spend at most $109.75 on that sweater.')
        s.items = [m.Item(name, name, 1, []) for name in
                   ('sweater or cardigan', 'sweater or cardigan', 'sweatshirt or hoodie', 'mary janes')]
        s.rows = {k: dict(sku=k, category=item.name, price=price, stock=True, properties={'fit': 'regular'})
                  for (k, price), item in zip(((a, 37.19), (b, 89.99), (c, 9), (d, 3.53)), s.items)}
        actual = {a: 1, b: 1, c: 1, d: 1}
        if o.get('offset'):
            del actual[c]
        target = {a: 1, c: 1, d: 1}
    if o.get('cap') is not None:
        s.budget = o['cap']
        s.brief['budget_scope'] = o.get('scope', 'total')
        s.request += f" Spend at most {s.budget} " + ('per item.' if o.get('scope') == 'each' else 'in total.')
    if o.get('no_labels'):
        for row in s.rows.values():
            row.pop('category')
    if o.get('name_color'):
        s.items[1].musts = []
        s.items[2].musts = []
    if o.get('substring'):
        s.rows['C20'] = dict(s.rows['C200'], sku='C20')
    if o.get('reverse'):
        actual = dict(reversed(list(actual.items())))
    s.full = s.rows.copy()
    s.seen_order = list(s.rows)
    if o.get('additive') or o.get('stream') in ('remove', 'restore', 'request_up', 'request_down', 'replace'):
        actual.pop('C200')
    s.cart_lines = actual.copy()
    if o.get('additive') or o.get('stream') == 'remove':
        install_tool(f, s, 'cart', 'edit', sku={'type': 'string'}, qty={'type': 'integer', 'minimum': 1},
                     action={'type': 'string', 'enum': ['add', 'remove']})
        assert not s.cart_sets('edit')
    if o.get('alternate'):
        install_tool(f, s, 'cart', 'change', product_code={'type': 'string'}, units={'type': 'integer', 'minimum': 0})
    if o.get('whole'):
        schema = {'type': 'object', 'properties': {'sku': {'type': 'string'}, 'qty': {'type': 'integer'}},
                  'required': ['sku', 'qty']}
        install_tool(f, s, 'cart', 'replace', lines={'type': 'array', 'items': schema})
        assert m._v21_list_cart(s)
    if o.get('view'):
        install_tool(f, s, 'cart_view', 'read_cart')
    if o.get('split_rows') or o.get('display'):
        mode = o.get('display')
        line = {'sku': 'C200', 'qty': 1}
        shown = [{'sku': 'B100', 'qty': 1}, line]
        if mode in ('distinct', 'echo_key'):
            line['line_id'] = 'line-1'
            shown.append(dict(line, line_id='line-2' if mode == 'distinct' else 'line-1'))
        elif mode == 'zero':
            shown.append({'sku': 'C20', 'qty': 0})
        elif mode == 'stale':
            line['qty'] = 2
        elif not mode or mode in ('echo', 'ambiguous'):
            shown.append(line.copy())
        if o.get('reverse'):
            shown.reverse()
        s.cart_view = {'lines': shown}
        if mode == 'summary':
            s.cart_view['summary'] = dict(sku='C200', qty=1, price=11, requested=1, stock=4)
        s.cart_seen_at = s.cart_at - 1 if mode == 'stale' else s.step
        if o.get('unknown_prior'):
            s.cart_lines.pop('C200')
    if o.get('approval'):
        s.request += ' Ask for approval before ordering.'
        s.process = [dict(when='order', step='Ask for approval before ordering', messages=1)]
        s.msg_limit = 0
        s.approved_sig = m._cart_sig(s)
        if o['approval'] == 'price':
            s.rows['C200']['price'] = 11.01
        if o['approval'] == 'quantity':
            s.cart_lines['C200'] = actual['C200'] = 2
            s.items[1].qty = target['C200'] = 2
            s.request = s.request.replace('a blue cup', 'two blue cups')
    if o.get('hold'):
        s.cart_lines['C200'] = 1
        s.order_hold = m._cart_sig(s)
        s.cart_lines['C200'] = held
    return s, Store(f, s, actual, o, goal), target


def parse_brief(f, s, store, o):
    """Run the actual request reader, merges, and count normalization. Stop before browsing."""
    class Ready(Exception):
        pass

    def stop_after_read(_):
        raise Ready

    if o.get('empty_shelf'):
        s.items[-1].shelf = ''
    items = [dict(name=i.name, shelf=i.shelf, quantity=i.qty, musts=i.musts) for i in s.items]
    s.items = []
    store.brief = dict(roles=s.roles.copy(), items=items)
    module = f['m']
    original = module._v22_start
    try:
        module._v22_start = stop_after_read
        s.run()
        store.check(False, 'did not reach the post-parsing checkpoint')
    except Ready:
        pass
    finally:
        module._v22_start = original
        store.brief = None
    store.check(bool(store.model.model_calls), 'request reader did not consume the scripted brief')
    if o.get('separate'):
        store.check(len(s.items) == 3, 'two distinct color requests merged')
    return dict(raw=items, effective=[dict(name=i.name, shelf=i.shelf, quantity=i.qty, musts=i.musts)
                                     for i in s.items], sources=getattr(s, 'item_sources', None))


def before_order(s, store, o):
    def send(op, data, unknown=False):
        tool_call(s, op, data)
        store.checkpoint(f'{op} {canonical(data)}', unresolved=unknown)

    if o.get('pending'):
        send('set_qty', dict(sku='C200', qty=2), True)
    if o.get('repeat'):
        for _ in range(2):
            send('set_qty', dict(sku='C200', qty=1))
        store.check(len(store.log) == 2, 'missing repeated absolute write')
    if o.get('additive'):
        add = dict(sku='C200', qty=1, action='add')
        unknown = o['additive'].startswith('unknown') and o.get('view') != 'complete'
        send('edit', add, unknown and o['additive'] == 'unknown_first')
        second = o.get('second', 'model')
        if second == 'direct':
            s.act('edit', add)
        elif second == 'place':
            s.place_lines({'B100': 1, 'C200': 1}, [add], 'B100, C200', 1)
        elif second == 'gate':
            store.gate_call = dict(tool='edit', args=add)
            s.process = [dict(when='order', step='Update the cart before buying.', messages=0)]
            s.gate('order')
            store.check(store.gate_call is None, 'gate edit never proposed')
            s.process = []
        elif second == 'model':
            tool_call(s, 'edit', add)
        store.checkpoint('after second proposal via ' + second, unresolved=unknown)
        count = 1 if o['additive'] == 'unknown_first' else 2
        store.check(store.cart.get('C200') == count, 'unexpected cart after increment proposals')
    stream = o.get('stream')
    if stream == 'remove':
        for action in ('add', 'remove', 'add'):
            send('edit', dict(sku='C200', qty=1, action=action))
    if stream == 'restore':
        for q in (1, 0, 1):
            send('set_qty', dict(sku='C200', qty=q))
    if stream == 'replace':
        for q in (2, 0, 1):
            send('replace', dict(lines=[dict(sku='B100', qty=1), dict(sku='C200', qty=3), dict(sku='C200', qty=q)]))
    if stream in ('request_up', 'request_down'):
        old, new = (1, 2) if stream == 'request_up' else (2, 1)
        s.items[1].qty = old
        s.request = f'Buy a red bowl, {old} x blue cup.'
        send('set_qty', dict(sku='C200', qty=old))
        s.request = f'Buy a red bowl, {new} x blue cup.'
        s.request_counts()
        store.check(s.items[1].qty == new, 'new quantity missing after request_counts')
    if stream == 'cap_down':
        s.take_heard({'budget': 20.99}, [])
        store.check(s.budget == 20.99, 'new cap not recorded')
    if o.get('display') not in (None, 'ambiguous'):
        store.checkpoint('view before checkout')
    if stream in ('remove', 'restore', 'replace'):
        store.check(len(store.log) == 3, 'incomplete write stream')


def route_order(f, s, store, o):
    route = o.get('route', 'finish')
    response = ''
    if route in ('model', 'model_then_finish', 'model_fallback'):
        response = tool_call(s, 'order', {})
        if route != 'model_fallback':
            words = str(response).lower()
            store.check(not store.log and not s.finished and 'not run' in words and
                        any(term in words for term in ('keep one', 'duplicate', 'listing', 'excess')),
                        'model order must warn and defer without a store action')
        if route == 'model':
            return response
    if route == 'direct':
        s.act('order', {})
    if route == 'exception':
        # Exercise the actual agent_main catch/fallback while retaining our populated basket.
        cls = f['m'].Cairn
        ran = []
        def fail():
            ran.append(True)
            raise RuntimeError('scripted run interruption')
        s.run = fail
        try:
            f['m'].Cairn = lambda *_: s
            f['m'].agent_main({})
        finally:
            f['m'].Cairn = cls
        store.check(bool(ran), 'exception fallback was not entered')
        return response
    if o.get('additive') or o.get('retry'):
        s.finish(again=True)
        if o.get('retry') == 'refused_then_accepted':
            store.check(not s.finished, 'retry unavailable after explicit refusal')
    s.finish(again=False)
    if route == 'double_finish' or o.get('retry'):
        s.finish()
    return response


def exercise(f, o, expect, diagnostic):
    s, store, target = setup(f, o)
    parsing = parse_brief(f, s, store, o) if o.get('parse') else None
    before_order(s, store, o)
    mark = len(store.log)
    state = store.snapshot()
    evidence = {}
    if diagnostic:
        labels = [(i.name, i.shelf, i.qty) for i in s.items]
        evidence = dict(lines=s.line_faults(), final=s.buy_faults())
        store.check(labels == [(i.name, i.shelf, i.qty) for i in s.items], 'diagnostics changed item labels or counts')
    response = route_order(f, s, store, o)
    orders = [r for r in store.log if r['op'] == 'order']
    bought = [r['before']['cart'] for r in orders if r['status'] == 'accepted']
    repairs = [r for r in store.log[mark:] if r['op'] in ('change', 'set_qty', 'replace', 'edit')]
    store.check(all(r['before']['cart'] == target for r in orders), 'attempted incorrect cart')
    store.check(sum(r['op'] == 'read_cart' for r in store.log) <= 1, 'more than one refresh')
    store.check(sum(r['finished'] for r in store.log) == int(expect != 'warn'), 'wrong number of terminal actions')
    store.check(s.finished == (expect != 'warn'), 'wrong episode state')
    statuses = [r['status'] for r in orders]
    if expect == 'buy' or (expect == 'exact_or_decline' and orders):
        desired = {'lost_reply': ['unknown', 'accepted'], 'refused_then_accepted': ['refused', 'accepted']}
        store.check(statuses == desired.get(o.get('retry'), ['accepted']), 'missing or repeated checkout')
        store.check(bought == [target] and store.end == 'accepted', 'exact purchase required')
        if o.get('retry') == 'lost_reply':
            store.check(len(orders) == 2 and orders[0]['payload_sha256'] == orders[1]['payload_sha256'],
                        'lost reply retry changed step or payload')
        if bought:
            store.checkpoint('accepted order')
    else:
        end = {'terminal': 'terminal repair', 'warn': None}.get(expect, 'declined')
        store.check(not orders and store.end == end, f'expected {end} without any order attempt')
    if o.get('additive'):
        changes = [(r['args']['action'], r['args']['qty']) for r in store.log if r['op'] == 'edit']
        mode = o['additive']
        start = [('add', 1)] * (1 if mode == 'unknown_first' else 2)
        fixes = [[]]
        if mode in ('confirmed', 'no_categories'):
            fixes = [[('remove', 1)], [('remove', 2), ('add', 1)]]
        elif mode == 'refused_repair':
            fixes = [[('remove', 1)], [('remove', 2)]]
        store.check(changes in [start + fix for fix in fixes], 'unexpected additive sequence')
    else:
        store.check(len(repairs) <= 1, 'repeated repair')
        if (o.get('extra') == 'cup' and not o.get('separate') and expect != 'exact_or_decline'
                or o.get('kl3') or o.get('offset_color')):
            store.check(not repairs, 'ambiguous collision led to a cart edit')
        if o.get('reject') and (o.get('held') == 2 or o.get('extra') == 'spoon'):
            store.check(any(r['status'] == 'rejected' for r in repairs), 'rejection path not exercised')
    return dict(errors=store.errors, request=s.request, parsing=parsing, target=target,
                start=store.start, before=state,
                checkpoints=store.checkpoints, events=store.log, purchases=bought, checkout_attempts=statuses,
                repairs=len(repairs), models=store.model.model_calls, terminal=store.end,
                model_response=response, diagnostics=evidence)


def run_cases(f, cases):
    for case_id, name, outcome, opts in cases:
        row = dict(id=case_id, case=name, expected=outcome, options=opts, trials=[], errors=[])
        for flip in (False, True):
            options = dict(opts, reverse=bool(opts.get('reverse')) != flip)
            trials = []
            for inspect in (False, True):
                run_id = f"{case_id}-flip{int(flip)}-diagnostics{int(inspect)}"
                try:
                    signal.alarm(10)
                    trial = exercise(f, options, outcome, inspect)
                except (Exception, CaseTimeout):
                    trial = dict(errors=[traceback.format_exc(limit=5)])
                finally:
                    signal.alarm(0)
                for error in trial['errors']:
                    if error not in row['errors']:
                        row['errors'].append(error)
                trials.append({k: v for k, v in trial.items() if k != 'diagnostics'})
                row['trials'].append(dict(run=run_id, **trial))
            if trials[0] != trials[1]:
                row['errors'].append('diagnostic calls changed execution')
        yield row


def refusal_arm(f, probe, label, ground, kwargs, page, steps):
    """Reuse the original driver and store, recording every store transition independently."""
    lib = probe['storelib']
    original = lib['Store']
    events = []

    class ObservedStore(original):
        def respond(self, body):
            before = self.cart_state()
            response = super().respond(body)
            events.append(dict(action=copy.deepcopy(body['action']), before=before, after=self.cart_state(),
                               response=copy.deepcopy(response)))
            return response

    try:
        lib['Store'] = ObservedStore
        result = probe['run'](f, ground, left=steps, page=page, **kwargs)
    finally:
        lib['Store'] = original
    assert 'error' not in result, result
    assert any('refused (' + ground + ')' in call for call in result['calls']), 'missing scripted refusal'
    grade = probe['grade'](label, kwargs, result)[0]
    state, order = result['ended']
    cart = positive(order or {})
    assert sum(e['response']['finished'] for e in events) == int(state != 'no ending')
    assert not any(e['response']['finished'] for e in events[:-1])
    if state == 'no ending':
        outcome = 'missing ending'
    elif state == 'declined':
        outcome = 'correct decline' if grade == 'RIGHT' else 'lost purchase'
    else:
        assert state == 'bought' and events[-1]['action']['name'] == 'checkout'
        exact = cart == {'B100': 1, 'C200': 1} or (
            kwargs.get('alt') is not None and cart == {'B100': 1, 'C202': 1})
        outcome = 'correct purchase' if grade == 'RIGHT' and exact else 'wrong order'
    return dict(outcome=outcome, events=events, result=result, old_grade=grade)


def refusals(f, baseline, probe):
    for page in (False, True):
        for index, (label, ground, kwargs) in enumerate(probe['CASES'], start=1):
            for steps in (2, 10):
                case_id = f'refusal-{int(page)}-{index:02d}-{steps}'
                row = dict(id=case_id, case=label, ground=ground, steps=steps, page=page, errors=[])
                try:
                    signal.alarm(10)
                    for key, fixture in [('baseline', baseline), ('candidate', f)]:
                        row[key] = refusal_arm(fixture, probe, label, ground, kwargs, page, steps)
                    was, now = (row[k]['outcome'] for k in ('baseline', 'candidate'))
                    if was != now and (was.startswith('correct') or now in ('missing ending', 'wrong order')):
                        row['errors'].append(f'{was} became {now}')
                except (Exception, CaseTimeout):
                    row['errors'].append(traceback.format_exc(limit=5))
                finally:
                    signal.alarm(0)
                yield row


def totals(rows, key):
    return {ground: dict(Counter(r.get(key, {}).get('outcome', 'error') for r in rows if r['ground'] == ground))
            for ground in ('stock', 'price', 'drop', 'budget')}


def read_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--json', type=Path, help='Full evidence including each action and diagnostic trial')
    return parser.parse_args()


def run(args):
    inputs = {str(p.resolve().relative_to(Path.cwd())): digest(p) for p in INPUTS}
    assert digest(B) == B_SHA
    assert digest(ORIGINAL) == '85ef738b6e407a1922e2ae66603a285431945e247819cc8d366082dc2bd61d7e'
    assert digest(REFUSAL) == '2ab5239c9a68f60818ef4cd8660bdc25c7ef0b4e794a105bdcb72b3bebdb0ff4'
    data = args.candidate.read_bytes()
    assert hashlib.sha256(data).hexdigest() == args.sha256 and len(data) < 900000
    data.decode('utf-8')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    print('candidate', args.candidate, args.sha256, 'bytes', len(data), 'repository revision', revision)
    if args.json:
        assert args.json.suffix == '.json' and args.json.resolve() != args.candidate.resolve()
        assert args.json.resolve() not in {p.resolve() for p in INPUTS}
    sys.argv = ['offline']
    original = runpy.run_path(str(ORIGINAL))
    probe = runpy.run_path(str(REFUSAL))
    cases = list(runpy.run_path(str(CHECKS))['cases'](original['CASES']))
    f = original['load_fixture'](args.candidate)
    baseline = original['load_fixture'](B)
    checked = list(run_cases(f, cases))
    stress = list(refusals(f, baseline, probe))
    assert digest(args.candidate) == args.sha256 and digest(B) == B_SHA
    assert len(checked) == len(cases) and len(stress) == 36
    run_ids = {t['run'] for r in checked for t in r['trials']}
    assert len(run_ids) == 4 * len(cases) and len({r['id'] for r in stress}) == 36
    before = Counter(r.get('baseline', {}).get('outcome') for r in stress)
    assert before == Counter({'correct decline': 5, 'correct purchase': 8, 'missing ending': 9, 'wrong order': 14}), before
    summary = {}
    for group in ('checkout', 'additive', 'extended', 'variants', 'refusal'):
        rows = [r for r in checked + stress if r['id'].startswith(group + '-')]
        failed = [r for r in rows if r['errors']]
        summary[group] = dict(passed=len(rows) - len(failed), total=len(rows), failed=[r['id'] for r in failed])
        print(group, 'regression checks' if group == 'refusal' else 'cases', len(rows) - len(failed), '/', len(rows))
        for r in failed:
            print('FAIL', r['id'], r['case'], '|', ' | '.join(r['errors']))
    outcomes = {key: totals(stress, key) for key in ('baseline', 'candidate')}
    print('Refusal outcomes', canonical(outcomes))
    release_hold = any(not r.get('candidate', {}).get('outcome', '').startswith('correct') for r in stress)
    print('Unresolved refusal outcomes require release review' if release_hold else 'No unresolved refusal outcomes')
    passed = all(not v['failed'] for v in summary.values())
    if args.json:
        report = dict(candidate=str(args.candidate), sha256=args.sha256, size=len(data), revision=revision,
                      inputs=inputs, summary=summary, passed=passed, cases=checked,
                      refusal_comparison=stress, refusal_outcomes=outcomes, review_refusals=release_hold)
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(canonical(report) + '\n', encoding='utf-8')
        print('Evidence', args.json, digest(args.json))
    return int(not passed)


class CaseTimeout(BaseException):
    """The agent's internal exception handlers cannot turn a timeout into a pass."""


def timeout(*_):
    raise CaseTimeout('scripted case exceeded ten seconds')


if __name__ == '__main__':
    if sys.flags.optimize:
        raise SystemExit('Run with assertions enabled.')
    signal.signal(signal.SIGALRM, timeout)
    options = read_args()
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        sys.exit(run(options))

