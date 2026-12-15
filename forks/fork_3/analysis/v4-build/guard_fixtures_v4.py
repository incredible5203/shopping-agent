"""Offline fixtures for fork_3 v4 (make_v4.py) and its C arm (make_v4c.py): A1, A2, B and C, each run on the fork's
own code with a scripted proxy client, so that every change leaves an execution trace. No network and no model are
used. v3's 42 fixtures are run separately (guard_fixtures_v3.py with the v4 file as its argument).

The A fixtures are the two probes of Codex's v3 analysis (notes/fork-diagnostics-2026-12-15/scripts/finish-v3-Codex.py,
`controls`), with the outcomes the v4 plan requires: a refused cart write or a refused approval places no order; the
accepted branches still order.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v4-build/guard_fixtures_v4.py [AGENT_PATH] [--arm]
  --arm  also run the C fixtures, which expect the arm's behaviour (pass the arm file as AGENT_PATH)
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
args = [a for a in sys.argv[1:] if not a.startswith('--')]
ARM = '--arm' in sys.argv
AGENT = Path(args[0]).resolve() if args else ROOT / 'forks/fork_3/agent.py'
sys.argv = [sys.argv[0], str(AGENT)]
spec = importlib.util.spec_from_file_location('guard_fixtures_v3', ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
g3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g3)
m, proxy = g3.load()
results = []


class Clock:
    """Real monotonic time; sleeps (retry pauses, pacing) are skipped."""

    def __init__(self, real):
        self.real = real

    def __getattr__(self, name):
        return getattr(self.real, name)

    def sleep(self, seconds):
        return None


m.time = Clock(m.time)


def check(name, ok, detail=''):
    if callable(ok):
        try:
            ok = ok()
        except Exception as error:
            ok, detail = False, f'{type(error).__name__}: {error}'
    results.append((name, bool(ok)))
    print(f"{'ok ' if ok else 'BAD'} {name}" + (f' | {detail}' if detail else ''))


def tool(name, **props):
    schema = dict(type='object', properties=props, required=list(props), additionalProperties=False)
    return dict(type='function', function=dict(name=name, description=name, parameters=schema))


class Router:
    """Answers model calls from a list (then with an empty JSON object) and store calls by tool name."""

    def __init__(self, models=(), store=None):
        self.models = models if callable(models) else list(models)
        self.store = store or {}
        self.actions = []
        self.model_calls = 0

    def __call__(self, path, body):
        if path.startswith('/environment'):
            action = body['action']
            self.actions.append(action['name'])
            answer = self.store.get(action['name'])
            obs, finished = answer(action['args']) if callable(answer) else answer if answer is not None else ({}, False)
            return proxy.Result({'step': body['step'], 'observation': obs, 'finished': finished})
        self.model_calls += 1
        if callable(self.models):
            return g3.reply(proxy, self.models(body), 0.0005)
        return g3.reply(proxy, self.models.pop(0) if self.models else '{}', 0.0005)


def basket(process=()):
    tools = [tool('set_qty', sku=dict(type='string'), qty=dict(type='integer', minimum=0)), tool('order'),
             tool('ask', words=dict(type='string')), tool('decline')]
    view = dict(query='Buy a red bowl and a blue cup. If unavailable, end without buying.', tools=tools, max_steps=40)
    s = m.Cairn({'environment': {'binding': {}, 'policy_view': view}})
    s.items = [m.Item('bowl', 'bowl', 1, ['color: red']), m.Item('cup', 'cup', 1, ['color: blue'])]
    s.roles = dict(cart='set_qty', buy='order', refuse='decline', ask='ask')
    s.rows = {'B100': dict(sku='B100', category='bowl', price=10, stock=True, properties=dict(color='red', size='large')),
              'C200': dict(sku='C200', category='cup', price=11, stock=True, properties=dict(color='blue', size='medium'))}
    s.full = s.rows.copy()
    s.price_key, s.stock_key, s.id_key = 'price', 'stock', 'sku'
    s.step, s.cart_at, s.cart_lines, s.seen_order = 30, 29, {'B100': 1}, list(s.rows)
    s.env_gap, s.msg_limit = 0, 2
    for p in process:
        s.request += ' Ask for approval before ordering. Do not order if I refuse.'
        s.process = [dict(p)]
    return s


def lines_of(args, refused):
    held = [dict(sku='B100', qty=1)]
    if refused:
        return dict(lines=held, error='Cart write refused'), False
    return dict(lines=held + [dict(sku=args.get('sku'), qty=args.get('qty'))]), False


def main():
    print(f'agent: {AGENT.relative_to(ROOT) if AGENT.is_relative_to(ROOT) else AGENT}')

    for refused in (False, True):
        s = basket()
        r = Router(store={'set_qty': lambda a, refused=refused: lines_of(a, refused), 'order': ({}, True), 'decline': ({}, True)})
        proxy.ProxyClient.post_verbose = r
        s.finish(again=True)
        if refused:
            check('A2: fill_short_cart, a cart write the store refuses: no order, and the line is not recorded', 'order' not in r.actions
                  and 'C200' not in s.cart_lines, f'store calls {r.actions}, cart {s.cart_lines}')
        else:
            check('A2: fill_short_cart, an accepted cart write: ordered as in v3', r.actions[:2] == ['set_qty', 'order'] and s.cart_lines.get('C200') == 1,
                  f'store calls {r.actions}')

    for approved in (True, False):
        for again in (True, False):
            s = basket(process=[dict(when='order', step='Ask for approval before ordering', messages=1)])
            s.cart_lines['C200'] = 1
            first = dict(steps=[dict(done=False, lines=[])], call=dict(tool='ask', args=dict(words='May I order the bowl and cup?')))
            last = dict(steps=[dict(done=approved, lines=[1])], hold='' if approved else 'Shopper denied approval. Do not order.')
            def gate_model(body, seen=[], first=first, last=last):
                prompt = ' '.join(str(p.get('text', p)) if isinstance(p, dict) else str(p) for msg in body.get('messages') or []
                                  for p in (msg.get('content') if isinstance(msg.get('content'), list) else [msg.get('content')]))
                if 'STEPS DUE NOW' not in prompt:
                    return '{}'
                seen.append(1)
                return json.dumps(first if len(seen) == 1 else last)
            r = Router(models=gate_model,
                       store={'ask': (dict(reply='Yes, proceed.' if approved else 'No, do not place that order.'), False), 'order': ({}, True), 'decline': ({}, True)})
            proxy.ProxyClient.post_verbose = r
            out = s.finish(again=again)
            if approved:
                check(f'A1: approval given, again={again}: ordered as in v3', 'order' in r.actions, f'store calls {r.actions}')
            elif again:
                check('A1: approval refused, again=True: no order, the gate\'s text goes back to the loop', 'order' not in r.actions and 'changes the task' in out,
                      f'store calls {r.actions}; returned {out[:90]!r}')
            else:
                check('A1: approval refused, again=False: no order; the episode ends by the end path', 'order' not in r.actions,
                      f'store calls {r.actions}')

    for refused in (False, True):
        s = basket()
        r = Router(store={'set_qty': lambda a, refused=refused: lines_of(a, refused), 'order': ({}, True)})
        proxy.ProxyClient.post_verbose = r
        calls = s.cart_calls({'B100': 1, 'C200': 1}, [])
        out = s.place_lines({'B100': 1, 'C200': 1}, calls, 'B100, C200', 1)
        if refused:
            check('A2: place_lines, a refused cart write: no order, returns nothing', out == '' and 'order' not in r.actions and 'C200' not in s.cart_lines,
                  f'store calls {r.actions}')
        else:
            check('A2: place_lines, an accepted cart write: ordered as in v3', 'order' in r.actions and out.startswith('Not run (Cairn acted instead)'),
                  f'store calls {r.actions}')

    for refused in (False, True):
        s = basket()
        s.brief = {'pick': 'cheapest'}
        s.items = [m.Item('phone', 'phone', 1, []), m.Item('case', 'case', 1, [])]
        s.rows = {i: dict(sku=i, category=c, price=p, stock=True, properties={}) for i, c, p in
                  (('D1', 'phone', 100), ('D2', 'phone', 60), ('P1', 'case', 10), ('P2', 'case', 9))}
        s.full = s.rows.copy()
        s.cart_lines = {'D1': 1, 'P1': 1}
        s.bound = [(2, 1)]
        s.item_ids = lambda n: ['D1', 'D2'] if n == 1 else ['P1', 'P2']
        s.screened = lambda *a: True
        s.pair_fits = lambda *a: True
        s.fit_index = lambda: {}
        s.fill_facts = lambda *a: None
        s.rushed = lambda: False
        s.check_cart = lambda planned, others=True: s.verdicts.__setitem__(s.check_key(planned), True) or ''
        def swap_answer(a, refused=refused):
            if refused:
                return dict(lines=[dict(sku='D1', qty=1), dict(sku='P1', qty=1)], error='Out of stock'), False
            return dict(lines=[dict(sku=a['sku'], qty=a['qty'])]), False
        r = Router(store={'set_qty': swap_answer})
        proxy.ProxyClient.post_verbose = r
        out = s.cheaper_set()
        if refused:
            check('A2: cheaper_set, a refused cart write: stops, records nothing, and returns a "Not run yet" text for the loop',
                  out.startswith('Not run yet') and s.cart_lines == {'D1': 1, 'P1': 1}, f'store calls {r.actions}; {out[:80]!r}')
        else:
            check('A2: cheaper_set, accepted writes: the swap goes through as in v3', out.startswith('Cairn replaced') and s.cart_lines.get('D2') == 1,
                  f'store calls {r.actions}; cart {s.cart_lines}')

    s = basket()
    s.roles['cart'] = 'set_qty'
    check('A2: cart_took, a race-style "worked: true" is taken; "worked: false" is not', lambda: s.cart_took('set_qty', {'sku': 'C200', 'qty': 1}, {'worked': True})
          and not s.cart_took('set_qty', {'sku': 'C200', 'qty': 1}, {'worked': False}))
    check('A2: cart_took, a cart that lists other lines but not the one written is not taken (a race-style sold-out note)',
          lambda: not s.cart_took('set_qty', {'sku': 'C200', 'qty': 1}, {'note': ['no pieces are left on the shelf'], 'cart': {'lines': [{'sku': 'B100', 'count': 1}]}}))
    check('A2: cart_took, a removal is taken without the line in the answer', lambda: s.cart_took('set_qty', {'sku': 'B100', 'qty': 0}, {'lines': [{'sku': 'B100', 'qty': 1}]}))
    check('A2: cart_took, an answer that names no listing is taken ({"status": "added"})', lambda: s.cart_took('set_qty', {'sku': 'C200', 'qty': 1}, {'status': 'added'}))
    check('A2: cart_took, a wrapped error is not taken', lambda: not s.cart_took('set_qty', {'sku': 'C200', 'qty': 1}, {'pefe': {'tido': {'error': 'rejected'}}}))

    def shoe_episode(musts):
        tools = [tool('open', id=dict(type='string'))]
        s = m.Cairn({'environment': {'binding': {}, 'policy_view': dict(query='I want shoes.', tools=tools, max_steps=40)}})
        s.items = [m.Item('mary janes', '', 1, list(musts))]
        rows = {'p-knit': dict(color='brown', material='knits', material_filter='knits'),
                'p-pu': dict(color='brown', material='pu', material_filter='pu leather'),
                'p-none': dict(color='brown', size='5'),
                'p-black': dict(color='black', material='knits')}
        for ident, facts in rows.items():
            s.rows[ident] = {'id': ident, 'title': ident, 'price': 900}
            s.full[ident] = {'id': ident, 'title': ident, 'price': 900, 'details': dict(facts)}
        return s

    s = shoe_episode(['color: brown', 'material: not leather'])
    got = {i: s.states_needs(i, 1) for i in ('p-knit', 'p-pu', 'p-none')}
    check('B: states_needs, a listing that states another material meets "material: not leather"', got['p-knit'] is True, str(got))
    check('B: states_needs, the excluded word in a field named for the property (material_filter "pu leather") does not', got['p-pu'] is False, str(got))
    check('B: states_needs, a listing that does not state the property does not', got['p-none'] is False, str(got))
    fit = {i: m._v16_fit(s, i, 1) for i in ('p-knit', 'p-pu', 'p-none')}
    check('B: _v16_fit, the same three: the knit listing fits, the PU and the silent ones do not', fit == {'p-knit': 2, 'p-pu': None, 'p-none': None}, str(fit))
    s = shoe_episode(['color: brown'])
    pos = {i: (s.states_needs(i, 1), m._v16_fit(s, i, 1)) for i in ('p-knit', 'p-black')}
    check('B: a positive must keeps its test (brown meets "color: brown", black does not), in both paths',
          pos == {'p-knit': (True, 1), 'p-black': (False, None)}, str(pos))
    s = shoe_episode(['plug type: not 2 pin'])
    s.full['p-3'] = {'id': 'p-3', 'price': 5, 'details': {'plug type': '3 pin', 'voltage': '220'}}
    s.full['p-2'] = {'id': 'p-2', 'price': 5, 'details': {'plug type': '2 pin', 'voltage': '220'}}
    check('B: every word of the excluded value counts ("not 2 pin": 3 pin meets it, 2 pin does not)',
          s.states_needs('p-3', 1) is True and s.states_needs('p-2', 1) is False)
    check('B: "non-stick" is not read as an exclusion', lambda: m._shuns_ok({'coating': 'teflon'}, 'coating: non-stick') is None
          and m._shuns_ok({'coating': 'teflon'}, 'coating: not stick') is True)
    s = shoe_episode(['length: no more than 200 cm'])
    s.full['p-long'] = {'id': 'p-long', 'price': 5, 'details': {'length': '250 cm', 'color': 'brown'}}
    s.full['p-short'] = {'id': 'p-short', 'price': 5, 'details': {'length': '150 cm', 'color': 'brown'}}
    lim = {i: (s.states_needs(i, 1), m._v16_fit(s, i, 1)) for i in ('p-long', 'p-short')}
    check('B: a limit worded with "no" is not an exclusion: 250 cm never meets "length: no more than 200 cm", in either path; '
          '150 cm keeps v3\'s verdicts', lim['p-long'][0] is False and lim['p-long'][1] is None
          and lim['p-short'][0] is False and lim['p-short'][1] is not None, str(lim))
    check('B: limit words and a broken numeric test give None ("not longer than", "no less than")',
          lambda: m._shuns_ok({'length': '250 cm'}, 'length: not longer than 200 cm') is None
          and m._shuns_ok({'width': '10 cm'}, 'width: no less than 20 cm') is None)

    if ARM:
        def interviewer(limit, items=1, listing=True):
            tools = [tool('ask', words=dict(type='string')), tool('order'), tool('decline')]
            s = m.Cairn({'environment': {'binding': {}, 'policy_view': dict(query='I want a lamp.', tools=tools, max_steps=60)}})
            s.items = [m.Item(f'lamp {n}', '', 1, []) for n in range(1, items + 1)]
            s.roles = dict(ask='ask', buy='order', refuse='decline')
            s.msg_limit, s.msg_used = limit, 0
            km = s.km_engine()
            km.listing = listing
            km.lanes = {n: ['material', 'colour', 'shade shape', 'height'] for n in range(1, items + 1)}
            km.lane_used = {}
            km.plan_order = [1]
            km.__dict__['hint_labels'] = {1: ['material']}
            km.__dict__['v16_clue'] = True
            sent = []
            km.send = lambda batch, *a: sent.append(batch[0][2]) or []
            km.ask_hinted([])
            return km, sent

        km, sent = interviewer(3)
        check('C: budget three, a hinted property: the first message carries it with one partner', len(sent) == 1 and 'material' in sent[0] and 'colour' in sent[0],
              str(sent))
        km, sent = interviewer(2)
        check('C: budget two: as v4 (scarce_partners: the hint with one partner)', len(sent) == 1 and 'material' in sent[0] and 'colour' in sent[0], str(sent))
        km, sent = interviewer(3, items=2)
        check('C: budget three, two items: the hint alone, as v4', len(sent) == 1 and 'colour' not in sent[0], str(sent))
        km, sent = interviewer(3, listing=False)
        check('C: budget three after a reply that asked for one thing at a time (lists off): the hint alone, as v4', len(sent) == 1 and 'colour' not in sent[0], str(sent))
        km, _ = interviewer(3)
        km.msg_used = 2
        check('C: budget three, the last message: no partner', km.scarce_partner(1, 'material') == [])

    print(f'passed {sum(ok for _, ok in results)} of {len(results)}')


if __name__ == '__main__':
    main()
