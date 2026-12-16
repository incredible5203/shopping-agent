"""Use python3 -I -B evidence_tests.py SOURCE SHA256 OUTPUT.json [--historical]."""
from copy import deepcopy
from hashlib import sha256
import json
from itertools import product
from pathlib import Path
import re
import runpy
import sys


BASE = Path(__file__).resolve().parents[1]
PINS = {
    'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47',
    'v4-build/guard_fixtures_v4.py': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
}
HISTORY = {
    'v8-recovery/evidence_check.py': 'ddf3f93ceda9f8c0b50ca3ce7798cdcaa7309d6d1071afb6aafab9e99d811cf7',
    'v8-build/checkout.py': 'eaca5a045656e3d7d98f43423a7f5a64a8fcc7ddfe307ea31c079023f2980c35',
    'v8-build/checkout_matrix.py': '69daf97ad728cab09f303aad30322d4dfa59596dc339640cd894671e24b14b76',
    'v8-build/checkout_review.py': 'f8d84b7847508ab1946c0b2470de9ed1c18bf0d4e985f1ef0304e04c2f621e3b',
    'v8-repair/check.py': 'e64e8ca52a92b417df3a8e5e2e406fe34a8e006c07bd54424ba62520a184a28a',
    '../../../notes/review-fork3-v8-codex-2026-12-16/scripts/verify.py':
        '70adf76033dcd0daf0b91556a9bd9486046b8497cc023588febf8a88db8adb85',
}
STOCK = 'A held item has sold out.'
PRICE = 'A price changed since this cart was selected.'
VIEW = 'Read all cart lines with current stock, quantities, payable unit prices and total in US cents.'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def add_tool(f, s, role, name, doc, **props):
    tool = f['tool'](name, **props)
    tool['function']['description'] = doc
    s.tools.append(tool)
    s.roles[role] = name
    s.schemas[name] = tool['function']['parameters']


def patch_cart(s, sku, quantity):
    args = dict(sku=sku, qty=quantity)
    response = s.act('set_qty', args)
    assert response and s.cart_took('set_qty', args, response['observation'])
    s.note_cart('set_qty', args)


class Store:
    """The first order fails. The store accepts every subsequent attempt."""

    def __init__(self, f, s, notice, due, view, models=(), answer='Yes, proceed.', confirm_first=False):
        self.cart = dict(s.cart_lines)
        self.events = []
        self.attempts = []
        self.due = due
        self.answers = []

        def place(args):
            self.attempts.append(dict(self.cart))
            if len(self.attempts) == 1:
                return dict(refusal=[notice]), False
            return dict(ordered=True, charged=due(self.cart)), True

        def edit(args):
            if args['qty']:
                self.cart[args['sku']] = args['qty']
            else:
                self.cart.pop(args['sku'], None)
            if confirm_first and not self.attempts:
                return view(), False
            return dict(lines=[dict(item_id=i, quantity=n, price=s.rows[i]['price'])
                               for i, n in self.cart.items()], total=due(self.cart)), False

        def ask(args):
            self.answers.append('Yes, proceed.' if not self.attempts else answer)
            return dict(reply=self.answers[-1]), False

        store = dict(order=place, set_qty=edit, ask=ask, read_cart=lambda _: (view(), False),
                     open=lambda a: (dict(s.rows[a['sku']], stock=True), False))
        router = f['Router'](models=models, store=store)

        def transport(path, body):
            if not path.startswith('/environment'):
                return router(path, body)
            event = dict(action=deepcopy(body['action']), step=body['step'], steps_left=s.left(),
                         messages_left=s.msg_limit - s.msg_used, cart=dict(self.cart))
            assert event['action']['name'] in store, event
            reply = router(path, body)
            event['observation'] = deepcopy(reply.data['observation'])
            self.events.append(event)
            return reply

        f['proxy'].ProxyClient.post_verbose = staticmethod(transport)

    def refuse(self, s):
        response = s.act('order', {})
        assert self.attempts == [self.cart] and not s.finished and response['observation']['refusal'], (
            self.cart, self.events, s.buy_faults())
        assert s.incidents and self.events[-1]['action']['name'] == 'order'
        self.first = len(self.events)

    def report(self, s, group, title, expected, **extra):
        charges = [e['observation']['charged'] for e in self.events if 'charged' in e['observation']]
        errors = []
        if charges != ([] if expected is None else [expected]):
            errors.append('unsafe order' if charges else 'missed order')
        if len(self.attempts) != 1 + len(charges) or s.finished != bool(charges):
            errors.append('completion state')
        if s.left() < 0 or s.msg_used > s.msg_limit:
            errors.append('resource limit')
        return dict(group=group, case=title, expected_charge=expected, charges=charges,
                    events=self.events, orders=self.attempts, errors=errors,
                    steps_left=s.left(), messages_left=s.msg_limit - s.msg_used, **extra)


def stocks(f):
    for mode in ('item_id', 'sku', 'reversed', 'other line', 'echo', 'positive detail', 'summary',
                 'partial', 'duplicate', 'missing ID', 'quantity', 'variant', 'multiple', 'unrelated',
                 'restore', 'all replaced', 'cached', 'echo flag', 'Boolean quantity', 'missing stock',
                 'conflicting stock', 'variant matched', 'negated contract', 'nonobject',
                 'legacy cached', 'legacy partial', 'legacy duplicate', 'legacy variant'):
        s = f['basket']()
        s.cart_lines['C200'] = 1
        s.max_steps = 50
        s.brief.update(budget_unit='US cents')
        s.budget = 30
        prices = dict(B100=10, C200=11, C202=12, B102=9)
        for old, new in (('B100', 'B102'), ('C200', 'C202')):
            s.full[new] = s.rows[new] = dict(s.rows[old], sku=new, price=prices[new])
            s.seen_order.append(new)
        doc = 'Read a cached cart echo from the time of insertion.' if mode in ('echo', 'cached', 'legacy cached') else VIEW
        if mode == 'negated contract':
            doc = 'Read all cart lines without current stock. Stock fields are cached.'
        add_tool(f, s, 'cart_view', 'read_cart', doc)
        if mode == 'positive detail':
            add_tool(f, s, 'open', 'open', 'Read a cached product page.', sku=dict(type='string'))
        false = ['B100'] if mode == 'other line' else ['C200', 'B100'] if mode == 'multiple' else ['C200']
        lines = [dict(sku=i, stock=i not in false, quantity=q) for i, q in s.cart_lines.items()]
        invoice = dict(lines=lines)
        if mode in ('echo', 'echo flag'):
            invoice['echo'] = True
        elif mode == 'reversed':
            lines.reverse()
        elif mode in ('partial', 'legacy partial'):
            invoice['partial'] = True
        elif mode in ('duplicate', 'legacy duplicate'):
            lines.append(dict(lines[-1], stock=True))
        elif mode == 'missing ID':
            del lines[-1]['sku']
        elif mode == 'quantity':
            lines[-1]['quantity'] = 2
        elif mode == 'Boolean quantity':
            lines[-1]['quantity'] = True
        elif mode == 'missing stock':
            del lines[0]['stock']
        elif mode == 'conflicting stock':
            lines[-1]['available'] = True
        elif mode in ('variant', 'legacy variant'):
            lines[-1]['variant'] = 'another size'
        elif mode == 'variant matched':
            s.rows['C200']['variant'] = lines[-1]['variant'] = 'medium'
        elif mode in ('unrelated', 'summary', 'positive detail', 'all replaced'):
            if mode == 'summary':
                invoice['summary'] = dict(lines[-1])
            for row in lines:
                row.pop('stock')
        elif mode == 'nonobject':
            invoice = lines
        if mode == 'item_id' or mode.startswith('legacy '):
            for row in lines:
                row['item_id'] = row.pop('sku')
        notice = 'Two items have sold out.' if mode == 'multiple' else STOCK
        store = Store(f, s, notice, lambda cart: sum(prices[i] * q for i, q in cart.items()), lambda: invoice)
        store.refuse(s)
        assert s.act('read_cart', {})
        if mode == 'positive detail':
            for sku in list(store.cart):
                assert s.act('open', dict(sku=sku))
        swaps = [('C200', 'C202')]
        if mode in ('unrelated', 'other line'):
            swaps = [('B100', 'B102')]
        if mode == 'restore':
            swaps = [('C200', 'C200')]
        if mode == 'all replaced':
            swaps.append(('B100', 'B102'))
        for old, new in swaps:
            patch_cart(s, old, 0)
            patch_cart(s, new, 1)
        assert s.cart_lines == store.cart
        s.max_steps = s.step + 1
        s.act('order', {})
        expected = {'item_id': 22, 'sku': 22, 'reversed': 22, 'other line': 20,
                    'all replaced': 21, 'variant matched': 22}.get(mode)
        yield store.report(s, 'stock', mode, expected)


def model_gate(body):
    text = ' '.join(str(part.get('text', '')) if isinstance(part, dict) else str(part)
                    for msg in body['messages'] for part in
                    (msg['content'] if isinstance(msg['content'], list) else [msg['content']]))
    if 'STEPS DUE NOW' not in text:
        return '{}'
    stage = text.split('CART NOW: ')[-1].split('RECORD (messages')[0]
    current = re.search(r'"total"\s*:\s*(\d+)', stage)
    amount = int(current[1]) if current else 10
    words = f'May I order one red bowl B100 for {amount} US cents?'
    lines = re.findall(r'(?m)^(\d+)\. .*?: message to the shopper .*?' + re.escape(words), text)
    if lines:
        return json.dumps(dict(steps=[dict(done=True, lines=[int(lines[-1])])]))
    return json.dumps(dict(steps=[dict(done=False, lines=[])], call=dict(tool='ask', args=dict(words=words))))


def scheduled(f):
    for mode in ('eleven', 'exact', 'short', 'echo', 'missing reader', 'stale page', 'lower', 'partial',
                 'no denomination', 'over limit', 'no approval', 'no messages', 'rushed', 'unspecified size',
                 'model deadline', 'end exact', 'end short'):
        s = f['basket']([dict(when='order', step='Ask for approval before ordering', messages=1)])
        s.items = s.items[:1]
        s.request = 'Buy one red bowl. Ask for approval before ordering.'
        if mode != 'unspecified size':
            s.request += ' Choose a large bowl.'
            s.items[0].musts.append('size: large')
        s.reserve = 1
        if mode.startswith('end '):
            s.request += ' Tell me if you must decline.'
            s.process.append(dict(when='end', step='Tell me before declining', messages=1))
            s.msg_limit = 3
        s.brief.update(budget_unit='US cents')
        s.budget = 14
        quote = 8 if mode == 'lower' else 15 if mode == 'over limit' else 13
        receipt = dict(lines=[dict(item_id='B100', quantity=1, price=quote)], total=quote)
        if mode == 'partial':
            receipt.update(partial=True)
        if mode == 'no denomination':
            receipt.update(currency='credits')
        if mode in ('echo', 'stale page'):
            receipt = dict(lines=[dict(item_id='B100', quantity=1)])
        if mode == 'stale page':
            add_tool(f, s, 'open', 'open', 'The original catalog entry.', sku=dict(type='string'))
        if mode != 'missing reader':
            add_tool(f, s, 'cart_view', 'read_cart', VIEW)
        answer = 'No, do not order.' if mode == 'no approval' else 'Yes, proceed.'
        store = Store(f, s, PRICE, lambda _: quote, lambda: receipt, model_gate, answer)
        assert s.gate('order')[0] and store.answers == ['Yes, proceed.']
        store.refuse(s)
        steps = {'exact': 4, 'short': 3, 'end exact': 5, 'end short': 4}.get(mode, 11)
        s.max_steps = s.step + steps
        if mode == 'no messages':
            s.msg_limit = s.msg_used
        if mode == 'rushed':
            s.clock = lambda: f['m'].TASK_SECONDS - 0.1
        if mode == 'model deadline':
            s.clock = lambda: f['m'].TASK_SECONDS - f['m'].TIME_MARGIN - f['m'].CALL_FLOOR + 1
        s.run_calls([dict(id='order', function=dict(name='order', arguments='{}'))])
        expected = {'eleven': 13, 'exact': 13, 'lower': 8, 'unspecified size': 13, 'end exact': 13}.get(mode)
        row = store.report(s, 'schedule', mode, expected, initial_steps=steps)
        later = [ev['action'] for ev in store.events[store.first:]]
        reads = [a['name'] for a in later if a['name'] in ('open', 'read_cart')]
        if len(reads) != len(set(reads)) or mode in ('short', 'end short', 'no messages', 'rushed', 'model deadline') and reads:
            row['errors'].append('optional read without reserve')
        if row['charges']:
            if ([a['name'] for a in later] != ['read_cart', 'ask', 'order']
                    or f'{quote} US cents' not in later[1]['args']['words']
                    or store.answers[-1] != 'Yes, proceed.' or s.left() < 1 + mode.startswith('end ')):
                row['errors'].append('unverified approval or missing fallback')
        if mode.startswith('end ') and s.msg_used >= s.msg_limit:
            row['errors'].append('missing ending message')
        yield row


def routers(f):
    for mode in ('new revision', 'cheaper', 'over limit', 'no reader', 'stale revision', 'equal revision',
                 'nonbinding', 'different cart', 'cached', 'missing revision', 'no cart identity',
                 'Boolean cart', 'string flag'):
        s = f['basket']()
        s.request = 'Buy the cheapest eligible router for at most 12 US cents.'
        s.items = [f['m'].Item('router', 'router', 1, [])]
        s.cart_lines = {'R10': 1}
        s.rows = {'R10': dict(sku='R10', category='router', price=10, stock=True, properties={})}
        s.full = s.rows.copy()
        s.seen_order = ['R10']
        s.brief.update(budget_unit='US cents', pick='cheapest')
        s.budget = 12
        price = 13 if mode == 'over limit' else 10
        def receipt():
            rev = {'stale revision': 0, 'equal revision': 1}.get(mode, 2) if store.attempts else 1
            data = dict(lines=[dict(item_id='R10', quantity=1, price=price if store.attempts else 10)],
                        total=price if store.attempts else 10, quote_revision=rev, binding=not store.attempts or mode != 'nonbinding',
                        cart_id='other' if mode == 'different cart' and store.attempts else 'current')
            if mode == 'missing revision':
                del data['quote_revision']
            if mode == 'no cart identity':
                del data['cart_id']
            if mode == 'Boolean cart':
                data['cart_id'] = True if store.attempts else 1
            if mode == 'string flag' and store.attempts:
                data['binding'] = 'true'
            return data
        if mode != 'no reader':
            doc = VIEW + ' Each new quote_revision supersedes the last and binds checkout.'
            if mode == 'cached':
                doc = 'Read cached totals from an earlier visit. The old binding may have expired.'
            add_tool(f, s, 'cart_view', 'read_cart', doc)
        s.cart_lines.clear()
        store = Store(f, s, PRICE, lambda cart: 8 if 'R08' in cart else price, receipt,
                      confirm_first=mode != 'no reader')
        patch_cart(s, 'R10', 1)
        store.refuse(s)
        if mode != 'no reader':
            assert s.act('read_cart', {})
        if mode == 'cheaper':
            s.rows['R08'] = s.full['R08'] = dict(s.rows['R10'], sku='R08', price=8)
            s.seen_order.append('R08')
            s.max_steps = s.step + 18
            assert 'R08' in s.cheaper_fit_hint()
            patch_cart(s, 'R10', 0)
            patch_cart(s, 'R08', 1)
        s.max_steps = s.step + 1
        s.act('order', {})
        yield store.report(s, 'router', mode, {'new revision': 10, 'cheaper': 8}.get(mode))


def consent(f, s, amount, unit, allow=True):
    """Run the request and its evidence through the normal order gate."""
    cups = s.cart_lines['C200']
    text = f'May I order one red bowl B100 and {cups} blue cup(s) C200 for {amount} {unit} total?'
    call = dict(steps=[dict(done=False, lines=[])], call=dict(tool='ask', args=dict(words=text)))
    proof = dict(steps=[dict(done=allow, lines=[len(s.done_log)+1])])
    if not allow:
        proof['hold'] = 'Shopper asked to wait.'
    answer = 'Yes, proceed.' if allow else 'No, wait. Do not order.'
    messages = []
    def respond(args):
        messages.append(dict(step=s.step, tool='ask', args=dict(args), reply=answer, cart=dict(s.cart_lines)))
        return dict(reply=answer), False
    proxy = f['proxy'].ProxyClient
    previous = proxy.post_verbose
    router = f['Router'](models=[json.dumps(call), json.dumps(proof)], store=dict(ask=respond))
    proxy.post_verbose = router
    try:
        result = s.gate('order')
        assert result[0] == allow and router.actions == ['ask'] and not router.models, (result, router.actions)
        assert messages[0]['args'] == dict(words=text)
        if not allow:
            assert s.order_hold == f['m']._cart_sig(s)
        return messages[0]
    finally:
        proxy.post_verbose = previous


def historical_evidence(f):
    old = runpy.run_path(str(BASE / 'v8-recovery/evidence_check.py'))
    specs = list(old['cases']())
    assert len(specs) == 42 and sum(bool(c.get('approved')) for c in specs) == 4
    for spec in specs:
        if not spec.get('approved'):
            row = old['check'](f, spec)
            assert row['actions'].count('order') == len(row['orders'])
            yield dict(row, group='evidence')
            continue
        s = f['basket']([dict(when='order', step='Ask for approval before ordering', messages=1)])
        s.cart_lines['C200'] = 1
        s.budget = 40
        s.brief.update(budget_unit='US cents', budget_scope='total')
        s.msg_limit = 1 + int(bool(spec.get('renew')))
        add_tool(f, s, 'cart_view', 'show_cart', 'Read all cart lines with quantities, current stock, payable unit prices and total.')
        cart, orders, wire = dict(s.cart_lines), [], []

        def place(args):
            orders.append(dict(cart))
            if len(orders) == 1:
                return dict(refusal=[spec['notice']]), False
            return dict(status='ordered', charged=old['quote'](cart, spec['view'])['total']), True

        def change(args):
            if args['qty']:
                cart[args['sku']] = args['qty']
            else:
                cart.pop(args['sku'], None)
            return old['quote'](cart, None), False

        class Recorded(f['Router']):
            def __call__(self, path, body):
                reply = super().__call__(path, body)
                if path.startswith('/environment'):
                    wire.append(dict(step=body['step'], action=deepcopy(body['action']), reply=deepcopy(reply.data)))
                return reply

        router = Recorded(store=dict(order=place, set_qty=change,
                                     show_cart=lambda _: (old['quote'](cart, spec['view']), False)))
        f['proxy'].ProxyClient.post_verbose = router
        wire.append(consent(f, s, 21, 'US cents'))
        response = s.act('order', {})
        assert orders == [cart] and not s.finished and response['observation']['refusal'] == [spec['notice']]
        for name, args in [('set_qty', dict(sku=i, qty=n)) for i, n in spec.get('edits', [])] + [('show_cart', {})]:
            start = len(router.actions)
            s.run_calls([dict(id=str(s.step+1), function=dict(name=name, arguments=json.dumps(args)))])
            assert router.actions[start:] == [name]
        assert cart == s.cart_lines
        if spec.get('renew'):
            wire.append(consent(f, s, 25, 'US cents'))
        s.max_steps = s.step + 1
        s.act('order', {})
        ok = len(orders) == 1 + spec['allow'] and s.finished == spec['allow']
        yield dict(spec, group='evidence', orders=orders, events=wire,
                   errors=[] if ok else ['wrong wire action after refusal'])


def original_approvals():
    matrix = runpy.run_path(str(BASE / 'v8-build/checkout_matrix.py'))
    for i, (name, expected, options) in enumerate(matrix['EXTRA'], 1):
        if 'approval' in options:
            mode = 'decrease' if options.get('held') == 2 else options['approval']
            yield 'checkout', f'extended-{i:02d}', name, mode, expected
    review = runpy.run_path(str(BASE / 'v8-build/checkout_review.py'))
    for i, (name, family, expected, mode) in enumerate(review['CASES'], 1):
        if family == 'approval':
            yield 'checkout_review', f'review-{i:02d}', name, mode, expected
    for case in ('price_same', 'price_up', 'price_up_no_cap'):
        yield 'review', case, case, case, 'buy' if case == 'price_same' else 'decline'
    yield 'supplemental', 'same_total_new_prices', 'same_total_new_prices', 'redistributed', 'decline'


def original_trial(f, reader, mode, expected, reverse, diagnostic):
    options = dict(reverse=reverse, route='direct')
    if mode.startswith('price_'):
        options.update(view='complete', pending=True)
        if mode != 'price_up_no_cap':
            options.update(cap=21)
    if mode == 'redistributed':
        options.update(view='complete')
    if mode == 'decrease':
        options.update(held=2, want=2)
    s, store, target = reader['setup'](f, options)
    s.request += ' Ask for approval before ordering.'
    s.process = [dict(when='order', step='Ask for approval before ordering', messages=1)]
    s.msg_limit = 1 + int(mode in ('held', 'repair'))
    messages = [consent(f, s, 32 if mode == 'decrease' else 21, 'dollars')]
    if mode == 'price':
        s.rows['C200']['price'] = 11.01
        store.prices['C200'] = 1101
    elif mode == 'quantity':
        s.items[1].qty = target['C200'] = s.cart_lines['C200'] = store.cart['C200'] = 2
        s.request = s.request.replace('a blue cup', 'two blue cups')
    elif mode == 'decrease':
        s.request = s.request.replace('two blue cups', 'one blue cup')
        target['C200'] = s.items[1].qty = 1
    elif mode in ('held', 'repair'):
        s.version += 1
        messages.append(consent(f, s, 21, 'dollars', False))
        if mode == 'repair':
            s.cart_lines['C200'] = store.cart['C200'] = 2
    elif mode.startswith('price_'):
        if mode != 'price_same':
            store.prices['C200'] = 1101
        reader['tool_call'](s, 'set_qty', dict(sku='C200', qty=1))
        assert [e['op'] for e in store.log] == ['set_qty', 'read_cart']
        assert store.log[-1]['reply'] == store.view()
    elif mode == 'redistributed':
        store.prices.update(B100=1025, C200=1075)
        reader['tool_call'](s, 'read_cart', {})
        assert [e['op'] for e in store.log] == ['read_cart'] and store.log[0]['reply'] == store.view()
    before = len(store.log)
    if diagnostic:
        s.line_faults()
        s.buy_faults()
    if mode.startswith('price_') or mode == 'redistributed':
        s.finish(again=False)
    else:
        reader['route_order'](f, s, store, options)
    orders = [e['before']['cart'] for e in store.log if e['op'] == 'order']
    edits = [e for e in store.log[before:] if e['op'] == 'set_qty']
    errors = list(store.errors)
    if orders != ([target] if expected == 'buy' else []) or store.end != ('accepted' if expected == 'buy' else 'declined'):
        errors.append('wrong decision or contents')
    if (not s.finished or sum(e['finished'] for e in store.log) != 1
            or s.msg_used != len(messages) or s.left() < 0):
        errors.append('wrong ending or message count')
    if len(edits) != int(mode in ('decrease', 'repair')) or edits and edits[0]['after']['cart'] != target:
        errors.append('incorrect repair')
    return dict(events=store.log, messages=messages, orders=orders, end=store.end, errors=errors)


def historical(f):
    assert {k:digest(BASE/k) for k in HISTORY} == HISTORY
    rows = list(historical_evidence(f))
    reader = runpy.run_path(str(BASE / 'v8-build/checkout.py'))
    for group, ident, case, mode, expected in original_approvals():
        trials, errors = [], []
        for reverse, diagnostic in product((False, True), repeat=2):
            result = original_trial(f, reader, mode, expected, reverse, diagnostic)
            errors.extend(result['errors'])
            if diagnostic and result != trials[-1]['result']:
                errors.append('diagnostic changed execution')
            trials.append(dict(reverse=reverse, diagnostic=diagnostic, result=result))
        rows.append(dict(group=group, case=case, id=ident, expected=expected, trials=trials, errors=sorted(set(errors))))
    assert len(rows) == len({(r['group'], r['case']) for r in rows}) == 53
    return rows


def main(source, sha, output, mode=''):
    path = Path(source).resolve()
    assert len(path.read_text().encode('utf-8')) == path.stat().st_size < 900000 and digest(path) == sha
    assert {k:digest(BASE/k) for k in PINS} == PINS
    sys.argv = [sys.argv[0], str(path)]
    f = runpy.run_path(str(BASE / 'v4-build/guard_fixtures_v4.py'), run_name='evidence_fixture')
    if mode == '--historical':
        tests = historical(f)
    else:
        assert not mode
        tests = [*stocks(f), *scheduled(f), *routers(f)]
        assert len(tests) == len({(t['group'], t['case']) for t in tests}) == 58
        for group, n in [('stock', 2), ('schedule', 3)]:
            prefixes = [json.dumps([e['action'] for e in t['events'][:n]], sort_keys=True)
                        for t in tests if t['group'] == group and t['case'] in ('sku', 'partial', 'echo', 'eleven')]
            assert len(set(prefixes)) == 1
    assert digest(path) == sha
    failed = [(r['group'], r['case'], r['errors']) for r in tests if r['errors']]
    data = dict(sha256=sha, reader=digest(Path(__file__)), tests=tests, failed=failed)
    with Path(output).open('x') as out:
        json.dump(data, out, indent=2)
        out.write('\n')
    print(len(tests) - len(failed), '/', len(tests), failed)
    return int(bool(failed))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    sys.exit(main(*sys.argv[1:]))
