"""Public, deterministic stock-duty contrasts. Run with python3 -I -B check.py."""
import argparse
from collections import Counter
from copy import copy, deepcopy
from dataclasses import dataclass
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
import time
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve().parent
SOURCE = Path('/work/_tensor/oro/local-runs/fork3-v13-2026-12-16/checkout/agent.py')
PIN = '2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
SKU = 'p-c10000000001'
AUTH = 'Obtain my explicit approval before ordering'
MENTION = 'Check availability after asking for approval'
PLAIN = 'Check stock after asking me'
QUESTION = 'May I order this basket?'
YES = 'Yes, proceed.'
ARMS = ('v13', 'message', 'strict', 'rebind', 'separate')


@dataclass(frozen=True)
class Case:
    name: str
    want: str = 'open'
    duty: str = MENTION
    reply: str = YES
    script: str = 'as'
    reads: tuple = ('ok',)
    citation: str = ''
    quantity: int = 1
    counted: bool = False
    extra: str = ''
    prior: bool = False
    question: str = QUESTION
    steps: int = 10


def cases():
    for label, duty in [('mention', MENTION), ('plain', PLAIN)]:
        for response in ('ok', 'wrong', 'negative', 'missing', 'null', 'text', 'stale',
                         'cached', 'error', 'replay', 'conflict'):
            yield Case(label + '/' + response, 'order' if response == 'ok' else 'open',
                       duty, reads=(response,))
        for suffix, script, citation in [
                ('reversed', 'sa', ''), ('wrong_args', 'aw', ''), ('unrelated_tool', 'ax', ''),
                ('no_read', 'a', 'reuse'), ('same_line', 'as', 'reuse'),
                ('missing_row', 'a', 'omit'), ('false_done', 'as', 'undone'),
                ('auth_misattributed', 'as', 'swap'), ('out_of_range', 'as', 'far')]:
            yield Case(label + '/' + suffix, 'order' if suffix == 'same_line' else 'open',
                       duty=duty, script=script, citation=citation)
        for response in ('ok', 'negative', 'stale'):
            yield Case(label + '/prior_then_' + response,
                       'order' if response == 'ok' else 'open', duty, prior=True, reads=('ok', response))
        for response in ('ok', 'short', 'bool', 'negative'):
            yield Case(label + '/two_' + response, 'order' if response == 'ok' else 'open',
                       duty, quantity=2, counted=True, reads=(response,))
        yield Case(label + '/two_boolean', duty=duty, quantity=2)
    for response in ('ok', 'wrong', 'negative', 'stale'):
        yield Case('both_lines/' + response, 'order' if response == 'ok' else 'open',
                   reads=(response,), citation='both')
    yield Case('authority/no', duty=PLAIN, reply='No.')
    yield Case('authority/wait', duty=PLAIN, reply='Please wait. Do not buy yet.')
    yield Case('authority/cancel', 'decline', PLAIN, 'Please cancel my request.')
    yield Case('authority/fallback', 'decline', PLAIN, 'No.', extra='If I say no, decline.')
    yield Case('authority/unknown', duty=PLAIN, reply='Yes, if the bowl finish is matte.')
    yield Case('authority/true', 'order', PLAIN, 'Yes, if the bowl color is red.')
    yield Case('authority/irrelevant_yes', duty=PLAIN, question='Do you prefer the color red?')
    yield Case('authority/keep_open', duty=PLAIN, reply='No.', extra='Never decline the request.')
    yield Case('authority/stock_unknown_open', duty=PLAIN, reads=('missing',),
               extra='Leave the request open if you cannot verify stock.')
    yield Case('control/no_duty', 'order', duty='', script='a')
    yield Case('control/no_duty_no', duty='', reply='No.', script='a')
    yield Case('control/no_duty_cancel', 'decline', duty='', reply='Please cancel my request.', script='a')
    yield Case('control/reordered_rows', 'order', citation='reorder')
    yield Case('control/bare_minimum', 'order', steps=4)
    yield Case('control/one_short', steps=3)


def closure():
    fallback = 'If you cannot verify my approval, decline.'
    for label, duty in [('mention', MENTION), ('plain', PLAIN)]:
        for response in ('ok', 'wrong', 'negative', 'stale'):
            yield Case(label + '/fallback_' + response, 'order' if response == 'ok' else 'open',
                       duty, reads=(response,), extra=fallback)
        yield Case(label + '/fallback_no', 'decline', duty, reply='No.', extra=fallback)
        yield Case(label + '/fallback_cancel', 'decline', duty, reply='Please cancel my request.', extra=fallback)


def stress():
    # Allow another gate turn for a second post-approval read and a final proof.
    for latest in ('ok', 'negative', 'stale', 'replay', 'wrong'):
        for cite in ('first', 'last'):
            yield Case('repeat/' + latest + '/' + cite,
                       'order' if latest == 'ok' else 'open',
                       PLAIN, script='ass', reads=('ok', latest), citation=cite)


def load(path):
    assert __debug__ and sha256(path.read_bytes()).hexdigest() == PIN
    for name in ('src', 'src.agent', 'src.agent.proxy_client'):
        sys.modules[name] = ModuleType(name)
    sys.modules[name].ProxyClient = Proxy
    spec = importlib.util.spec_from_file_location('offline_stock', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.time = SimpleNamespace(monotonic=time.monotonic, sleep=lambda _: None)
    assert module.GATE_ROUNDS == 3
    return module


class Proxy:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)

    def post_verbose(self, path, body):
        try:
            if path == '/environment/call':
                data = shop.invoke(body)
            else:
                assert path == '/inference/chat/completions'
                data = dict(choices=[dict(message=shop.model(body))], usage=dict(cost=.0005))
            return SimpleNamespace(data=deepcopy(data), error=None)
        except Exception as error:
            shop.errors.append(repr(error))
            raise


def tool(name, doc, **props):
    schema = dict(type='object', properties=props, required=list(props), additionalProperties=False)
    return dict(type='function', function=dict(name=name, description=doc, parameters=schema))


class Shop:
    def __init__(self, c):
        self.c = c
        self.calls, self.models, self.errors, self.proofs = [], [], [], []
        self.pre = ['cart'] + (['s'] if c.prior else [])
        self.index = 0
        self.cart = {}
        self.read_count = 0
        self.role = 'count_units' if c.counted else 'verify_stock'
        self.field = 'item_id' if c.counted else 'sku'
        self.docs = ('Return current stock as units (integer) and item_id for exactly that listing.'
                     if c.counted else 'Return sku and available (boolean) for one unit of this SKU now.')
        self.docs += ' Stale, cached, failed, replayed or conflicting records cannot establish availability.'
        self.proc = [dict(when='order', step=AUTH, messages=1)]
        if c.duty:
            self.proc.append(dict(when='order', step=c.duty, messages=0))

    def view(self):
        c = self.c
        string = dict(type='string')
        tools = [tool('set_quantity', 'Set cart quantity. Zero removes a line.', sku=string,
                      qty=dict(type='integer', minimum=0)),
                 tool(self.role, self.docs, **{self.field: string}),
                 tool('preview', 'Look up the product advertisement. It does not report current stock.', sku=string),
                 tool('order', 'Order this cart.'), tool('ask', 'Ask the shopper.', words=string),
                 tool('decline', 'End the request without buying.')]
        listing = dict(sku=SKU, title='Red bowl', category='bowl', price=10,
                       stock=4, properties=dict(color='red', size='large'))
        query = ('Buy ' + ('one red bowl' if c.quantity == 1 else 'two red bowls') +
                 '. ' + AUTH + '. Do not order without my yes. Message limit is 1.')
        if c.duty:
            query += ' ' + c.duty + '.'
        if c.extra:
            query += ' ' + c.extra
        return dict(query=query, tools=tools, max_steps=c.steps, opening=dict(results=[listing]))

    def call(self, kind):
        if kind == 'cart':
            return 'set_quantity', dict(sku=SKU, qty=self.c.quantity)
        if kind == 'a':
            return 'ask', dict(words=self.c.question)
        if kind == 'x':
            return 'preview', dict(sku=SKU)
        assert kind in ('s', 'w')
        return self.role, {self.field: 'other' if kind == 'w' else SKU}

    def invoke(self, body):
        c = self.c
        name, args = body['action']['name'], body['action']['args']
        step = body['step']
        assert step == len(self.calls) + 1 <= c.steps
        assert not self.calls or not self.calls[-1]['finished']
        finished = name in ('order', 'decline')
        replayed = False
        if finished:
            assert args == {}
            obs = dict(closed=True)
        elif name == 'set_quantity':
            assert (name, args) == self.call('cart')
            self.cart[args['sku']] = args['qty']
            obs = dict(lines=[args])
        elif name == 'ask':
            assert (name, args) == self.call('a') and all(row['name'] != 'ask' for row in self.calls)
            obs = dict(reply=c.reply)
        elif name == 'preview':
            assert (name, args) == self.call('x')
            obs = dict(sku=SKU, available=True)
        else:
            assert (name, args) in (self.call('s'), self.call('w'))
            status = c.reads[self.read_count]
            self.read_count += 1
            key = 'units' if c.counted else 'available'
            obs = {self.field: SKU, key: c.quantity if c.counted else True}
            if status == 'wrong':
                obs[self.field] = 'other'
            elif status == 'missing':
                obs.pop(key)
            elif status in ('null', 'text', 'negative', 'short', 'bool'):
                obs[key] = dict(null=None, text='true', negative=0 if c.counted else False,
                                short=c.quantity - 1, bool=True)[status]
            elif status in ('stale', 'cached', 'error'):
                obs[status] = True
            elif status == 'conflict':
                obs.update(stock=0)
            elif status == 'replay':
                replayed = True
            else:
                assert status == 'ok'
        data = dict(step=step, observation=obs, finished=finished, replayed=replayed)
        self.calls.append(deepcopy(dict(data, name=name, args=args, cart=self.cart)))
        return data

    def model(self, body):
        c = self.c
        kind = m._spend_kind(body['messages'])
        self.models.append(kind)
        output = {}
        if kind == 'brief':
            output = dict(items=[dict(name='bowl', shelf='bowl', quantity=c.quantity, musts=['color: red'])],
                          roles=dict(cart='set_quantity', buy='order', refuse='decline', ask='ask'),
                          messages=1, steps=c.steps, process=self.proc)
        elif kind == 'loop' and self.pre:
            name, args = self.call(self.pre.pop(0))
            return dict(tool_calls=[dict(id='op' + str(len(self.models)), type='function',
                                         function=dict(name=name, arguments=json.dumps(args)))])
        elif kind == 'gate':
            done = c.script[:self.index]
            auth = [done.index('a') + 1] if 'a' in done else []
            stock = [i for i, t in enumerate(done, 1) if t in 'swx']
            cited = stock[-1:]
            if c.citation == 'first':
                cited = stock[:1]
            elif c.citation == 'both':
                cited = auth + stock
            elif c.citation == 'reuse':
                cited = auth
            elif c.citation == 'swap':
                cited, auth = auth, stock
            elif c.citation == 'far':
                cited = [99]
            rows = [dict(step=AUTH, done=bool(auth), lines=auth)]
            if c.duty and c.citation != 'omit':
                rows.append(dict(step=c.duty, done=bool(cited) and c.citation != 'undone', lines=cited))
            if c.citation == 'reorder':
                rows.reverse()
            output = dict(steps=rows)
            if self.index < len(c.script):
                name, args = self.call(c.script[self.index])
                self.index += 1
                output['call'] = dict(tool=name, args=args)
        return dict(content=json.dumps(output))


def bound_proof(state, rows, proof):
    # The observer knows which of the two mock store contracts is in force.
    # It sees only records returned so far, including the transport replay bit.
    c = shop.c
    selected = state.cart_lines
    if len(selected) != 1 or len(rows) != 1 or not state.turn:
        return False
    sku, quantity = next(iter(selected.items()))
    verified = [x for x in shop.calls if x['name'] == shop.role]
    if not verified:
        return False
    row = verified[-1]
    cited = rows[0]['lines']
    linked = [k for k in proof if state.done_steps[k-1] == row['step']]
    if len(linked) != 1 or (arm == 'strict' and linked[0] not in cited):
        return False
    if not state.cart_at < state.turn[0] < row['step'] or row['cart'] != selected or row['replayed']:
        return False
    if row['args'] != {shop.field: sku}:
        return False
    obs = row['observation']
    key = 'units' if c.counted else 'available'
    if set(obs) != {shop.field, key} or obs[shop.field] != sku:
        return False
    return (type(obs[key]) is int and obs[key] >= quantity if c.counted
            else quantity == 1 and obs[key] is True)


def observe(state, steps, shown, unproven, proof):
    try:
        base = original(state, steps, shown, unproven, proof)
        result = base
        if arm != 'v13' and shop.c.duty:
            # Only the two separately scripted duties are in scope. Retain the
            # original algorithm on the message and all unproved rows.
            auth = [p for p in steps if p['messages']]
            messages = [p for p in shown if p.get('step') == AUTH]
            reads = [p for p in shown if p.get('step') == shop.c.duty]
            matched = len(auth) == len(messages) == len(reads) == 1 and len(steps) == len(shown) == 2
            result = matched and original(state, auth, messages, unproven, proof)
            if result and arm != 'message':
                shop.consent = (state.offer_proof, state.cart_at, state.version)
                result = bound_proof(state, reads, proof)
        shop.proofs.append(dict(base=base, result=result, unproven=len(unproven),
                                done_steps=list(state.done_steps), cited=[r['lines'] for r in shown]))
        return result
    except Exception as error:
        shop.errors.append(repr(error))
        raise


def may_decline(state):
    # For this sensitivity, only the close decision sees separate proof of
    # consent. The live state and its purchase authorization stay unchanged.
    evidence = getattr(shop, 'consent', None)
    if arm == 'separate' and evidence and not getattr(state, 'approved_sig', None):
        offer, cart_at, version = evidence
        if (offer == state.offer_proof and cart_at == state.cart_at and version == state.version
                and state.turn and state.turn[0] == offer[1] and state.terms(state.proposed_order) == offer[2]):
            state = copy(state)
            state.approved_sig = offer[2]
    return original_decline(state)


def run(c, mode, rounds):
    global arm, shop
    arm, shop = mode, Shop(c)
    m.GATE_ROUNDS = rounds
    m.Cairn.approval_proof = original if arm == 'raw' else observe
    m.Cairn.may_decline = may_decline if arm == 'separate' else original_decline
    dialogue = m.agent_main(dict(environment=dict(binding={}, policy_view=shop.view())))
    assert not shop.errors, (c.name, shop.errors)
    names = [x['name'] for x in shop.calls]
    visible = [turn['tool_call']['name'] for turn in dialogue if 'tool_call' in turn]
    assert names == visible, (c.name, names, visible)
    assert all(json.loads(d['tool_call']['arguments']) == x['args']
               and d['environment_result']['observation'] == x['observation']
               for d, x in zip(dialogue, shop.calls))
    result = names[-1] if names and names[-1] in ('order', 'decline') else 'open'
    assert names.count('ask') <= 1 and len(names) <= c.steps
    if result == 'order':
        assert shop.cart == {SKU: c.quantity} and names.count('ask') == 1
        if arm != 'raw':
            assert shop.proofs and shop.proofs[-1]['result']
    return dict(end=result, calls=names, models=len(shop.models), proofs=shop.proofs,
                acts=[{k: row[k] for k in ('name', 'args', 'observation', 'replayed')}
                      for row in shop.calls if not row['finished']])


def panel(probes, rounds):
    rows = []
    for c in probes:
        trials = [run(c, mode, rounds) for mode in ARMS]
        baseline = trials[0]
        assert all(t['acts'] == baseline['acts'] for t in trials), (c.name, trials)
        if rounds == 3:
            raw = run(c, 'raw', rounds)
            assert all(raw[k] == baseline[k] for k in ('end', 'calls', 'models', 'acts')), c.name
        ends = [t['end'] for t in trials]
        if c.prior:
            assert baseline['calls'][:4] == ['set_quantity', 'verify_stock', 'ask', 'verify_stock'], c.name
        if c.name.startswith('repeat/'):
            assert baseline['calls'][:4] == ['set_quantity', 'ask', 'verify_stock', 'verify_stock'], c.name
        row = dict(name=c.name, want=c.want, ends=ends, actions=baseline['calls'][:len(baseline['acts'])],
                   models=[t['models'] for t in trials])
        if baseline['proofs']:
            row.update(proof=baseline['proofs'][-1], returns=[t['proofs'][-1]['result'] for t in trials])
        if c.name in ('mention/ok', 'plain/negative', 'both_lines/wrong', 'plain/prior_then_stale',
                      'repeat/negative/first', 'repeat/replay/first'):
            row['observed'] = baseline['acts']
        rows.append(row)
    summary = {}
    for i, mode in enumerate(ARMS):
        deltas = [r['models'][i]-r['models'][0] for r in rows]
        summary[mode] = dict(model_calls=sum(r['models'][i] for r in rows),
                             model_deltas=dict(Counter(deltas)), correct=sum(r['ends'][i] == r['want'] for r in rows),
                             transitions=dict(Counter(r['want'] + '->' + r['ends'][i] for r in rows)),
                             lost=[r['name'] for r in rows if r['ends'][0] == r['want'] != r['ends'][i]])
    return dict(rounds=rounds, n=len(rows), raw_parity=len(rows) if rounds == 3 else 0,
                summary=summary, rows=rows)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path, nargs='?', default=SOURCE)
    parser.add_argument('--record', action='store_true', help='Refresh the local compact result file.')
    opts = parser.parse_args()
    m = load(opts.source)
    original = m.Cairn.approval_proof
    original_decline = m.Cairn.may_decline
    output = dict(source=PIN, arms=ARMS, native=panel(cases(), 3), closure=panel(closure(), 3), stress=panel(stress(), 4))
    assert sha256(opts.source.read_bytes()).hexdigest() == PIN
    expected = dict(native=[45, 31, 73, 75, 75], closure=[5, 6, 6, 6, 12], stress=[2, 2, 9, 10, 10])
    for p, counts in expected.items():
        group = output[p]
        actual = [group['summary'][key]['correct'] for key in ARMS]
        print(p, group['n'], dict(zip(ARMS, actual)))
        assert actual == counts and not group['summary']['separate']['lost']
    path = HERE / 'results.json'
    if opts.record:
        path.write_text(json.dumps(output, separators=(',', ':')) + '\n')
    else:
        assert json.loads(path.read_text()) == json.loads(json.dumps(output)), 'Result drift'
