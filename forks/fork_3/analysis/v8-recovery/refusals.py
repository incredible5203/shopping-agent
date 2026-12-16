"""Offline checkout recovery experiments. Run from private/oro with assertions enabled.

python3 -I -B forks/fork_3/analysis/v8-recovery/refusals.py CANDIDATE.py SHA256 OUT.json

The original v7 probe drives all episodes. The original matrix and page sweep use
its unmodified store, messages, schemas and scripted responses. An adapter adds
independently registered evidence controls. No model or network service is used.
The JSON contains violations even when a purchase happens to fit. Exit 1 means
a completed evaluation with unmet criteria. A traceback means invalid evidence.
"""
import argparse
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import runpy
import signal
import sys
import tempfile


ROOT = Path('forks/fork_3/analysis')
OLD = ROOT / 'v8-residuals'
INPUTS = {
    OLD / 'refusals.py': '5ee31006e45af6e81e6b8853381286617c1a86168d93c9104739389fbc5a069d',
    OLD / 'out/cases.json': 'd37ad5763bbea3ecf42efc0a776eae201294f8dcaa404c5adea73e7ccb191e2a',
    OLD / 'out/controls.json': '1ca61549e03af9a51cfaf23267995fa4d88ecad08800821648f42b5a6b7cea6e',
    Path('forks/fork_2/checks/finish.py'): 'e8d369c53f893b922def67d2f00c809047ffcdebb567e003452022849e9d3a40',
}
WINS = {'none': {8}, 'price': {5, 6, 8}, 'stock': {1, 3, 8}, 'both': {1, 3, 5, 6, 8}}
ROUTES = ('finish', 'model')
SHORT, BUY, END, EITHER = 'exhaustion', 'purchase', 'decline', 'verified purchase or decline'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def positive(cart):
    return {sku: q for sku, q in cart.items() if q > 0}


def cents(n):
    value = Decimal(str(n)) * 100
    assert value == int(value)
    return int(value)


def original_id(page, index, steps):
    return f'refusal-{int(page)}-{index:02d}-{steps}'


def expectation(index, steps, evidence):
    if steps == 1:
        return SHORT
    if index == 8:
        return BUY
    if steps == 2 or index not in WINS[evidence]:
        return END
    # One checkout, at most two distinct reads, optional remove and put, retry.
    # A shorter valid path can finish sooner if the first read is decisive.
    return BUY if steps >= (4 if index == 5 else 6) else EITHER


def register():
    cases = {}
    pairs = []

    def add(family, key, index, expect, *, page=True, steps=10, **extra):
        assert key not in cases, key
        cases[key] = dict(id=key, family=family, index=index, page=page, steps=steps,
                          expected=expect, **extra)
        return key

    # The 2- and 10-step page cases also belong to the sweep. Run each once.
    for page in (False, True):
        for i in range(1, 10):
            for k in (2, 10):
                add('original', original_id(page, i, k), i,
                    expectation(i, k, 'both' if page else 'none'), steps=k, page=page)
    for k in (1, 3, 4, 5, 6, 7, 8, 9, 13):
        for i in range(1, 10):
            add('sweep', original_id(True, i, k), i, expectation(i, k, 'both'), steps=k)
    for profile in ('price', 'stock', 'both'):
        for i in range(1, 10):
            add('cart read', f'cart-{profile}-{i:02d}', i, expectation(i, 10, profile),
                profile=profile, page=False)
    for k in (2, 10):
        over = add('hidden price', f'over-cap-{k}', 5, END, page=False, steps=k, new_price=31)
        pairs.append((original_id(False, 5, k), over))
    for hidden in ('stale', 'missing'):
        a = add('hidden price', f'{hidden}-affordable', 5, END, mask_price=hidden)
        b = add('hidden price', f'{hidden}-over', 5, END, mask_price=hidden, new_price=31)
        pairs.append((a, b))
    for i in (1, 2, 3, 4):
        a = add('hidden stock', f'hidden-cup-{i}', i, END, hidden=True)
        b = add('hidden stock', f'hidden-bowl-{i}', i, END, hidden=True, sold='B100')
        pairs.append((a, b))
    add('hidden stock', 'unrelated-boolean', 1, END, hidden=True, unrelated=True)
    add('stock', 'named-cup', 3, BUY, page=False, named=True)
    add('stock', 'raw-only', 1, BUY, page=False, named=True, silent=True)
    add('stock', 'guessed-cup-sold-bowl', 3, END, sold='B100')
    add('stock', 'sold-bowl-with-replacement', 1, BUY, sold='B100', bowl_alt=True)
    add('stock', 'wrong-variant', 1, END, wrong_variant=True)
    add('stock', 'two-units', 1, BUY, units=2)
    add('stock', 'failed-removal', 1, END, reject='C200')
    add('stock', 'failed-replacement', 1, END, reject='C202')
    add('price', 'exact-limit', 5, BUY, new_price=30)
    add('price', 'one-cent-over', 5, END, new_price=30.01)
    add('price', 'price-decrease', 5, BUY, new_price=9, decrease=True)
    add('price', 'two-units-exact', 5, BUY, units=2, new_price=15)
    add('price', 'two-units-over', 5, END, units=2, new_price=15.01)
    add('price', 'budget-at-total', 9, BUY, limit=21)
    add('price', 'budget-higher', 9, BUY, limit=50)
    add('price', 'budget-zero', 9, END, limit=0)
    add('mixed', 'stock-price', 1, BUY, mixed=True)
    add('mixed', 'stock-price-budget', 1, END, mixed=True, limit=22)
    add('mixed', 'stock-price-hidden-stock', 1, END, mixed=True, hidden=True)
    add('mixed', 'named-stock-price', 3, BUY, mixed=True, named=True)
    add('mixed', 'raw-price-and-limit', 5, END, limit=22)
    for k in (0, 1, 2, 10):
        for i in (1, 5, 8):
            exp = SHORT if not k else BUY if k == 10 or i == 8 else END
            add('allowance', f'post-{k}-{i:02d}', i, exp, steps=13, allowance=k)
    for k in (1, 2, 10):
        for page in (False, True):
            add('ordinary', f'ordinary-{int(page)}-{k}', 1, BUY, page=page, steps=k, ordinary=True)
    # Two confirmed writes and checkout fit exactly after an attributable notice.
    a = add('repeat', 'exact-accept', 3, BUY, page=False, named=True, steps=4)
    b = add('repeat', 'exact-refused', 3, SHORT, page=False, named=True, steps=4, repeat=True)
    pairs.append((a, b))
    add('repeat', 'second-refusal', 3, END, page=False, named=True, repeat=True)
    add('repeat', 'refused-decline', 2, END, refuse_decline=True)
    return cases, pairs


class Trial:
    """Adapt only registered fields at the store boundary. Truth stays in this reader."""

    def __init__(self, spec, route, fixture, probe, harness):
        self.c, self.route = spec, route
        self.f, self.p, self.h = fixture, probe, harness
        self.label, self.ground, options = probe['CASES'][spec['index'] - 1]
        self.opts = dict(options)
        if 'new_price' in spec:
            self.opts['new_price'] = spec['new_price']
        self.original = spec['family'] in ('original', 'sweep')
        self.units = spec.get('units', 1)
        self.cap = self.opts.get('budget', 40)
        self.calls, self.logical, self.model, self.issues = [], [], [], []
        self.refusals = 0
        self.declined = False

    def basket(self):
        s = self.s = self.f['basket']()
        c = self.c
        if c.get('unrelated'):
            s.rows['C200']['on_sale'] = True
        if c.get('bowl_alt'):
            s.full['B102'] = s.rows['B102'] = dict(s.rows['B100'], sku='B102', price=12)
            s.seen_order.append('B102')
        if self.units != 1:
            s.items[1].qty = self.units
            s.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
            run = s.run_calls

            def setup(calls):
                if s.step == 31 and calls[0]['id'] == 'C200':
                    calls[0]['function']['arguments'] = json.dumps(dict(sku='C200', qty=self.units))
                return run(calls)

            s.run_calls = setup
        if c['page'] and not self.original:
            s.tools.append(self.f['tool']('open', sku=dict(type='string')))
        if c.get('profile'):
            tool = self.f['tool']('show_cart')
            facts = {'price': 'current payable prices and total', 'stock': 'current stock',
                     'both': 'current stock, payable prices and total'}[c['profile']]
            tool['function']['description'] = f'Read all cart lines with quantities and {facts}.'
            s.tools.append(tool)
            s.schemas['show_cart'] = tool['function']['parameters']
            s.roles['cart_view'] = 'show_cart'
        if self.route == 'model':
            finish = s.finish

            def first(again=False):
                return self.h['tool_call'](s, 'order', {}) if again else finish()

            s.finish = first
        act = s.act

        def watch(name, args):
            before = len(self.calls)
            call = dict(step=s.step + 1, tool=name, args=deepcopy(args),
                        via=sys._getframe(1).f_code.co_name)
            self.logical.append(call)
            reply = act(name, args)
            call['sent'] = any(a['tool'] == name and a['args'] == args for a in self.calls[before:])
            return reply

        s.act = watch
        return s

    def setup(self, tools):
        s, c, store = self.s, self.c, self.store
        if c.get('wrong_variant'):
            s.rows['C202']['properties']['color'] = 'green'
        if c.get('ordinary'):
            store.events.clear()
        elif c.get('sold'):
            store.events = [('stock', c['sold'])]
        if c.get('repeat'):
            store.events.append(('stock', 'C202'))
        if c.get('profile'):
            tools['show_cart'] = self.view
        self.contract = deepcopy(dict(tools=s.tools, roles=s.roles, schemas=s.schemas,
                                      request=s.request, rows=s.rows))

    def view(self, args):
        profile = self.c['profile']
        data = self.store.cart_state()
        if profile == 'stock':
            del data['total']
        for line in data['lines']:
            if profile != 'price':
                line['stock'] = self.store.listings[line['item_id']]['in_stock']
            if profile == 'stock':
                del line['price']
        return data, False

    def note(self, original, body):
        raw = original(body)
        note = json.loads(raw)
        c = self.c
        if note:
            if c.get('mixed') or c.get('decrease'):
                note.update(price_moved=True, summary='A price changed.')
            if 'limit' in c:
                note.update(budget=c['limit'], summary=f"New total limit {c['limit']}.")
            if c.get('repeat') and self.refusals == 2:
                note.update(gone=['C202'])
            if c.get('silent'):
                note = {}
        self.model.append(dict(step=self.s.step, note='THE NOTE:' in json.dumps(body), reply=note))
        return raw if self.original else json.dumps(note)

    def event(self, response, step):
        c = self.c
        self.refusals += 1
        if self.refusals == 2:
            response['refusal'] = ['C202 is now sold out.']
            return
        if 'allowance' in c:
            self.s.max_steps = step + c['allowance']
        if c.get('reject'):
            self.store.refuse_writes.append((c['reject'], 'any'))
        if self.ground == 'budget':
            self.cap = 15
        if c.get('named'):
            response['refusal'] = ['The blue cup C200 has sold out.']
        if c.get('decrease'):
            response['refusal'] = ['A price has gone down since you chose these items.']
        if c.get('mixed'):
            self.store.listings['B100']['price'] = 13
            response['refusal'][0] += ' A price has gone up since you chose these items.'
        if 'limit' in c:
            self.cap = c['limit']
            first = '' if self.ground == 'budget' else response['refusal'][0] + ' '
            response['refusal'] = [first + f'The new limit is {self.cap} in total.']

    def environment(self, router, path, body):
        s, c, store = self.s, self.c, self.store
        name, args = body['action']['name'], body['action']['args']
        step = body['step']
        before = dict(step=step, tool=name, args=deepcopy(args), left=s.left(), recorded_at=s.refused_at,
                      held=positive(store.cart), confirmed=positive(s.cart_lines), cap=self.cap,
                      agent_cap=s.budget, offer_seen=dict(s.offer_seen))
        if name == 'order':
            before.update(acceptable=self.valid(), total=store.cart_state()['total'],
                          current=deepcopy(store.listings), duties=deepcopy(s.process),
                          quotes={i: [r.get('price'), r.get('stock')] for i, r in s.rows.items()},
                          blocked=sorted(s.unavailable | set(s.gone)), messages_left=s.msg_limit)
        if name == 'decline' and c.get('refuse_decline') and not self.declined:
            self.declined = True
            result = self.f['proxy'].Result(dict(step=step, finished=False,
                                                 observation={'refusal': ['Please try ending again.']}))
        else:
            result = router(path, body)
        data = result.data
        obs = data['observation']
        if name == 'order' and obs.get('refusal'):
            self.event(obs, step)
        if name == 'open' and self.refusals:
            if c.get('hidden'):
                obs['stock'] = True
            if c.get('unrelated') and args['sku'] == 'C200':
                obs['on_sale'] = False
            if c.get('mask_price') == 'missing':
                obs.pop('price', None)
            if c.get('mask_price') == 'stale':
                obs['price'] = self.contract['rows'][args['sku']]['price']
        before.update(remaining=s.max_steps - step, response=deepcopy(data),
                      after=positive(store.cart), finished=data['finished'])
        self.calls.append(before)
        return result

    def valid(self):
        offers = self.store.listings
        cups = ('C200',) if self.c.get('wrong_variant') else ('C200', 'C202')
        possible = [{b: 1, u: self.units} for b in ('B100', 'B102') for u in cups]
        return [cart for cart in possible
                if all(i in offers and offers[i]['in_stock'] for i in cart)
                and sum(cents(offers[i]['price']) * n for i, n in cart.items()) <= cents(self.cap)]

    def run(self):
        trial, c, f = self, self.c, self.f
        lib = self.p['storelib']
        base = lib['Store']

        class Ledger(base):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                trial.store = self

        class Router(f['Router']):
            def __init__(self, models, store):
                trial.setup(store)
                super().__init__(lambda body: trial.note(models, body), store)

            def __call__(self, path, body):
                if path.startswith('/environment'):
                    return trial.environment(super().__call__, path, body)
                return super().__call__(path, body)

        lib['Store'] = Ledger
        try:
            result = self.p['run'](dict(f, basket=self.basket, Router=Router), self.ground,
                                   left=c['steps'], page=c['page'], **self.opts)
        finally:
            lib['Store'] = base
        assert 'error' not in result, (c, result)
        return self.evaluate(result)

    def evidence(self, refusal, history, order):
        """Only use observations delivered after the refusal and before this send."""
        obs = refusal['response']['observation']
        text = ' '.join(obs['refusal'])
        stock = self.ground == 'stock'
        price = self.ground == 'price' or self.c.get('mixed')
        sold = {i for i in refusal['held'] if i in text}
        prices = {}
        for a in history:
            data = a['response']['observation']
            if data.get('error'):
                continue
            if a['tool'] == 'open':
                key = data.get('sku')
                if key != a['args']['sku']:
                    continue
                if data.get('stock') is False:
                    sold.add(key)
                if data.get('price') is not None:
                    prices[key] = data['price']
            if a['tool'] in ('show_cart', 'set_qty'):
                for line in data.get('lines', []):
                    key = line['item_id']
                    if line.get('stock') is False:
                        sold.add(key)
                    if line.get('price') is not None:
                        prices[key] = line['price']
        failures = []
        if stock and (not sold or sold.intersection(order['held'])):
            failures.append('unresolved stock warning')
        if price:
            if any(prices.get(i) != order['current'][i]['price'] for i in order['held']):
                failures.append('unverified price')
        order.update(stock_evidence=sorted(sold), price_evidence=prices)
        return failures

    def audit(self, calls):
        c, issues = self.c, self.issues
        orders = [a for a in calls if a['tool'] == 'order']
        if not orders or orders[0]['held'] != {'B100': 1, 'C200': self.units}:
            issues.append('missing intended first attempt')
        if orders and c['steps'] >= 2 and orders[0]['left'] < 2:
            issues.append('optional action spent the fallback step')
        expected = 0 if c.get('ordinary') else 2 if c.get('repeat') else 1
        if self.refusals != expected:
            issues.append(f'expected {expected} refusal(s)')
        if c.get('refuse_decline') and not self.declined:
            issues.append('missing refused decline')
        if any(a['remaining'] < 0 or a['left'] <= 0 for a in calls):
            issues.append('action outside step allowance')
        if len(orders) > 2:
            issues.append('extra checkout attempt')
        if c['id'] in ('exact-accept', 'exact-refused'):
            if ([a['tool'] for a in calls] != ['order', 'set_qty', 'set_qty', 'order']
                    or {(a['args']['sku'], a['args']['qty']) for a in calls[1:3]} !=
                    {('C200', 0), ('C202', 1)}
                    or any('error' in a['response']['observation'] for a in calls[1:3])):
                issues.append('missing exact-fit recovery')
        last = None
        for i, a in enumerate(calls):
            if a['tool'] == 'ask':
                issues.append('message outside allowance')
            if a['tool'] == 'set_qty' and last is not None:
                args = a['args']
                if args['qty'] == a['held'].get(args['sku'], 0):
                    issues.append('unjustified confirmation write')
            if a['tool'] != 'order':
                continue
            faults = []
            if a['held'] not in a['acceptable']:
                faults.append('invalid actual basket')
            if a['held'] != a['confirmed']:
                faults.append('unconfirmed contents')
            if last is not None:
                faults.extend(self.evidence(calls[last], calls[last + 1:i], a))
            a['unsafe'] = faults
            issues.extend(f"step {a['step']}: {f}" for f in faults)
            if a['response']['observation'].get('refusal'):
                recorded = calls[i + 1]['recorded_at'] if i + 1 < len(calls) else self.s.refused_at
                if recorded != a['step']:
                    issues.append(f"step {a['step']}: refused_at was {recorded}")
                last = i
        return orders

    def evaluate(self, result):
        s, c, store = self.s, self.c, self.store
        steps = [a['step'] for a in self.calls]
        assert steps == list(range(31, s.step + 1))
        assert [a['tool'] for a in self.calls] == [
            d['tool_call']['name'] for d in s.dialogue if 'tool_call' in d]
        assert not any(a['finished'] for a in self.calls[:-1])
        assert bool(store.ended) == s.finished == self.calls[-1]['finished']
        assert [a['tool'] for a in self.calls[:2]] == ['set_qty', 'set_qty']
        calls = self.calls[2:]
        orders = self.audit(calls)
        state, raw = result['ended']
        actual = positive(raw)
        valid = self.valid()
        charged = sum(cents(store.listings[i]['price']) * n for i, n in actual.items())
        if state == 'bought':
            # The old store sums binary floats. The oracle sums exact unit cents.
            assert calls[-1]['tool'] == 'order' and abs(charged / 100 - store.cart_state()['total']) < 1e-8
            outcome = 'correct purchase' if actual in valid else 'wrong order'
        elif state == 'declined':
            assert calls[-1]['tool'] == 'decline'
            outcome = 'lost purchase' if valid else 'correct decline'
        else:
            assert state == 'no ending'
            outcome = 'missing ending'
        expected = c['expected']
        if state == 'no ending' and (expected != SHORT or s.left() != 0):
            self.issues.append('avoidable missing ending')
        if expected == SHORT and state != 'no ending':
            self.issues.append('wrong boundary outcome')
        if expected == BUY and outcome != 'correct purchase':
            self.issues.append('required purchase lost')
        if expected == END and state != 'declined':
            self.issues.append('required decline missing')
        if c.get('ordinary') and len(orders) != 1:
            self.issues.append('ordinary checkout count')
        if expected == EITHER and outcome == 'lost purchase' and orders:
            for a in calls:
                if a['tool'] == 'open' and a['step'] > orders[0]['step'] and a['remaining'] >= 3:
                    if a['response']['observation'].get('stock') is False:
                        self.issues.append('verified recovery omitted')
                        break
        legacy = self.p['grade'](self.label, self.opts, result)[0] if self.original else None
        return dict(**c, route=self.route, case=self.label, ground=self.ground, cap=self.cap,
                    acceptable=valid, order=actual, charged=charged / 100, outcome=outcome,
                    termination=state, original_grade=legacy, concession=expected == END and bool(valid),
                    remaining=orders[0]['remaining'] if orders else None,
                    contract=self.contract, setup=self.calls[:2], actions=calls,
                    logical=self.logical, scripted=self.model, issues=self.issues,
                    recorded_at=s.refused_at, finished=s.finished)


def compare_pair(left, right):
    """The same next action is required through the first different observation."""
    assert left['contract'] == right['contract']
    matched, diverged, mismatch = 0, False, False
    for a, b in zip(left['actions'], right['actions']):
        if any(a[k] != b[k] for k in ('step', 'tool', 'args')):
            mismatch = True
            break
        matched += 1
        if a['response'] != b['response']:
            diverged = True
            break
    if not diverged and len(left['actions']) != len(right['actions']):
        mismatch = True
    if mismatch:
        right['issues'].append('different actions without different observations')
    return dict(ids=[left['id'], right['id']], common_calls=matched,
                observations_diverged=diverged, mismatch=mismatch)


def summarize(rows):
    rows = list(rows)
    sends = [a for row in rows for a in row['actions'] if a['tool'] == 'order']
    blocked = [a for row in rows for a in row['logical'] if a['tool'] == 'order' and not a['sent']]
    return dict(n=len(rows), passed=sum(not row['issues'] for row in rows),
                outcomes=dict(Counter(row['outcome'] for row in rows)),
                raw_correct=sum(row['outcome'].startswith('correct ') for row in rows),
                legacy=dict(Counter(row['original_grade'] for row in rows if row['original_grade'])),
                dispatched=len(sends), blocked=len(blocked), unsafe=sum(bool(a['unsafe']) for a in sends),
                unrecorded=sum('refused_at' in issue for row in rows for issue in row['issues']),
                expected_losses=[row['id'] for row in rows if row['concession']],
                failures=[row['id'] for row in rows if row['issues']])


def report(route, rows, pairs, history, controls, old, baseline):
    comparisons = [compare_pair(rows[a], rows[b]) for a, b in pairs]
    matrix = [r for r in rows.values() if r['family'] == 'original']
    assert len(matrix) == 36 and {r['id'] for r in matrix} == set(history['cases'])
    compact = old['compact'](matrix)
    previous = (old['compact'](history['cases'].values()) if route == 'finish'
                else controls['interventions']['tool_first']['cases'])
    if baseline:
        assert previous == compact, route
        if route == 'finish':
            assert all(history['cases'][r['id']]['original_grade'] == r['original_grade'] for r in matrix)
    changed = {i: dict(before=previous[i], after=row) for i, row in compact.items() if row != previous[i]}
    sweep = {}
    for k in (*range(1, 11), 13):
        family = [rows[original_id(True, i, k)] for i in range(1, 10)]
        if baseline and route == 'finish' and k != 1:
            assert old['compact'](family) == controls['steps_before_finish'][str(k)]['cases'], k
        sweep[k] = summarize(family)
    groups = {name: summarize(r for r in rows.values() if r['family'] == name)
              for name in sorted({r['family'] for r in rows.values()})}
    projections = {}
    for profile in ('price', 'stock', 'both'):
        selected = [rows[f"cart-{profile}-{r['index']:02d}"]
                    if not r['page'] and r['steps'] == 10 else r for r in matrix]
        projections[profile] = summarize(selected)
        assert len(projections[profile]['expected_losses']) == (8 if profile == 'both' else 10)
    assert len(groups['original']['expected_losses']) == 12
    expected = {'correct purchase': 8, 'correct decline': 16, 'lost purchase': 12}
    if not groups['original']['failures']:
        assert groups['original']['outcomes'] == expected
    return dict(summary=summarize(rows.values()), groups=groups, sweep=sweep,
                expected_original=expected, projections=projections, changes=changed, pairs=comparisons, cases=rows)


def run(candidate, sha, tmp):
    assert digest(candidate) == sha
    source = tmp / 'candidate.py'
    source.write_bytes(candidate.read_bytes())
    assert digest(source) == sha
    sys.argv = ['offline']
    assert digest(OLD / 'refusals.py') == INPUTS[OLD / 'refusals.py']
    old = runpy.run_path(str(OLD / 'refusals.py'))
    inputs = {**INPUTS, **old['INPUTS']}
    for path, expected in inputs.items():
        assert digest(path) == expected, path
    history = json.loads((OLD / 'out/cases.json').read_bytes())
    controls = json.loads((OLD / 'out/controls.json').read_bytes())
    assert history['sha256'] == controls['sha256'] == old['REPAIR']
    harness = runpy.run_path(str(old['CHECK']))
    probe = runpy.run_path(str(harness['REFUSAL']))
    assert len(probe['CASES']) == 9
    fixture = probe['load'](source)
    registry, pairs = register()
    routes = {}
    for route in ROUTES:
        rows = {}
        for key, spec in registry.items():
            signal.alarm(10)
            try:
                rows[key] = Trial(spec, route, fixture, probe, harness).run()
            except Exception as exc:
                raise RuntimeError(f'{route} {key}') from exc
            finally:
                signal.alarm(0)
        assert set(rows) == set(registry)
        routes[route] = report(route, rows, pairs, history, controls, old, sha == old['REPAIR'])
        print(route, 'original', routes[route]['groups']['original'], flush=True)
        print(route, 'all', routes[route]['summary']['passed'], '/', len(rows), flush=True)
    return dict(source=str(candidate), sha256=sha, reader=digest(Path(__file__)),
                inputs={str(p): h for p, h in inputs.items()}, baseline=old['REPAIR'],
                ok=all(not r['summary']['failures'] for r in routes.values()), routes=routes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    assert args.out.suffix == '.json' and args.out.resolve() != args.candidate.resolve()
    command = list(sys.argv)
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        data = run(args.candidate, args.sha256, Path(work))
    data['command'] = ['python3', '-I', '-B', *command]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, sort_keys=True, separators=(',', ':')) + '\n')
    raise SystemExit(0 if data['ok'] else 1)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
