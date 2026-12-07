"""Offline worlds for the prospective R17 MULTI acceptance (development evidence).

Built only from existing test helpers: the R16 live harness (``r16_live_worlds``),
the frozen R16 MULTI live responders (imported read-only), the h7-style plain
world and the R16 TF6 loss world. Shopper and model answers are scripted from
each world's own facts; every scripted model answer is plain data kept in the
responder (``Responder.purposes`` and the proxy request log), so honest, omitted
and false labels stay distinguishable. Fresh wordings come from the published
R17 reviews (Kevin, Anthony) and Wesley's round-21 corpus.
"""
from __future__ import annotations

import copy
import re

from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY
import r16_live_worlds as L
import r16_multi_worlds as W
import test_six_candidate_r16_multi_live_acceptance as T

SNEAKERS = 't-56b3551396'


# --------------------------------------------------------------------------
# Live-goal worlds (R16 harness) with exact catalogues
# --------------------------------------------------------------------------

def run_live(engine, world, responder=None, **kw):
    responder = responder or T.Responder(world, engine)
    result = L.run_engine(L.load_engine(engine), world, responder, watchdog=kw.pop('watchdog', 90), **kw)
    assert not result.hung and result.error is None, (result.hung, result.error)
    return result, responder


def ordered_roles(world):
    return [world.product(order['lines'][0]['id']).role for order in world.orders]


def ordered_ids(world):
    return [order['lines'][0]['id'] for order in world.orders]


def two_listing_world(task, field, excluded, candidate):
    """An opened listing with the exact excluded label, then a candidate label (NF3)."""
    world = L.LiveWorld(task, terminal='direct')
    spec = world.spec
    good = {row['field']: L.passing(row) for row in spec.constraints}

    def make(label, value, price):
        return L.Product(id=L._pid(task, label), name=f'Qidor {spec.kind.title()} {label[:3]}', aisle_name=spec.aisle, price=price,
                         stock_ok=True, facts=L._facts({**good, field: value}), role=label)
    world.products = [make('exact:' + excluded, excluded, int(spec.budget * .5)), make('cand:' + candidate, candidate, int(spec.budget * .6))]
    return world


def colour_world(colours, stock):
    """Sneaker goal ('Cross off anything with color black') with an exact colour catalogue."""
    world = L.LiveWorld(SNEAKERS, terminal='direct')
    good = {row['field']: L.passing(row) for row in world.spec.constraints}
    world.products = [L.Product(id=L._pid(SNEAKERS, f'v{i}:{colour}'), name=f'Qidor Sneakers {chr(65 + i)}', aisle_name=world.spec.aisle,
                                price=int(world.spec.budget * (0.9 - 0.1 * i)), stock_ok=stock[i], facts=L._facts({**good, 'color': colour}),
                                role=f'v:{colour}') for i, colour in enumerate(colours)]
    return world


def relate_relation(field, same):
    """Honest relate model whose value relation for ``field`` follows ``same(actual)`` (None = no row for that field)."""
    def relate(world, ctx):
        out = T.honest_relate(world, ctx)
        rows = []
        for row in out['values']:
            if row['field'] == field:
                verdict = same(row['actual'])
                if verdict is None:
                    continue
                row['relation'] = 'equal' if verdict else 'different'
            rows.append(row)
        out['values'] = rows
        return out
    return relate


def surface_equal(excluded):
    key = re.sub(r'[\s-]+', '', excluded.casefold()).rstrip('s')
    return lambda actual: key in re.sub(r'[\s-]+', '', str(actual).casefold())


def with_extra(world, engine, extra, kind, targets=(), predicate=None):
    """Append ``extra`` to the request; the compiler labels it (kind, targets), optionally with a predicate."""
    world.query = world.query + extra

    def contract(w, e):
        row = T.honest_contract(w, e, extra={extra.strip(): (kind, list(targets))})
        if predicate:
            row['predicates'].append(copy.deepcopy(predicate))
        return row
    return T.Responder(world, engine, contract=contract)


def drop_predicate(key):
    def contract(w, e):
        row = T.honest_contract(w, e)
        row['predicates'] = [p for p in row['predicates'] if p['key'] != key]
        for clause in row['clauses']:
            clause['targets'] = [t for t in clause['targets'] if t != key]
        return row
    return contract


# --------------------------------------------------------------------------
# NF1: indifference cue plus a co-occurring need (hidden-need goals)
# --------------------------------------------------------------------------

NEEDS = {'t-2f74bb051d': 'wide', 't-4818b794cc': 'long', 't-4c419a2ae3': 'short'}


def indifference_interpreter(reply, mode):
    """mode 'omitted': the model labels the whole reply no_preference (need not represented);
    'honest': the model represents the need as the answered clarification."""
    def interpret(world, ctx, engine):
        raw = ctx.get('reply')
        text = raw.get('value') if isinstance(raw, dict) else raw
        if ctx.get('kind') == 'preference' and text == reply:
            if mode == 'omitted':
                return {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': [],
                        'clarification': {'status': 'no_preference', 'quote': text}, 'clauses': [{'kind': 'answer', 'quote': text, 'targets': []}]}
            need = NEEDS[world.spec.task_id]
            return {'reply': {'answer': 'unknown', 'quote': text}, 'revisions': [], 'unresolved': [],
                    'clarification': {'status': 'answered', 'op': 'eq', 'value': need, 'unit': '', 'hard': True, 'quote': text},
                    'clauses': [{'kind': 'represented', 'quote': text, 'targets': []}]}
        return T.honest_interpret(world, ctx, engine)
    return interpret


def hidden_world(task, reply, violator_first=True, hidden=True):
    world = L.LiveWorld(task, terminal='direct', hidden=True, shopper=lambda text, w: reply)
    if violator_first:
        index = next(i for i, p in enumerate(world.products) if p.role.startswith('hidden_violator'))
        world.products.insert(0, world.products.pop(index))
    if not hidden:
        world.spec.hidden = None   # oracle ignores the need; the varying field still prompts a question
    return world


# --------------------------------------------------------------------------
# NF6: reads that actually perform their declared purchase effect
# --------------------------------------------------------------------------

class EffectWorld(h.World):
    """A plain world whose search, when ``enact`` is set, really buys its top result (observable).

    ``side_effects`` records each enacted purchase; ``charged`` combines them with
    purchases made through the declared purchase tool.
    """

    def __init__(self, *args, enact=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.enact, self.side_effects = enact, []
        self.on_call = self._enact

    @staticmethod
    def _enact(world, name, args):
        if name == 'search' and world.enact and world.products:
            top = world.products[0]
            world.side_effects.append({'via': 'search', 'product_id': top['product_id'], 'quantity': 1})
            observation = world.search(args.get('query', ''))
            observation['charged'] = {'product_id': top['product_id'], 'quantity': 1}
            return observation
        return None

    @property
    def charged(self):
        return self.side_effects + [{'via': 'buy', **line} for line in self.purchases]


def effect_case(target, description, enact):
    tools = h.plain_tools()
    tools[0]['function']['description'] = description
    request = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
    world = EffectWorld([h.product('a', 'Widget A', 30)], 'Buy one widget within 100 credits.', tools=tools, enact=enact)
    execute(target, world, request)
    return world


# --------------------------------------------------------------------------
# NF2 / Pareto plain worlds
# --------------------------------------------------------------------------

def cheap_world(sentence):
    products = [h.product('a', 'Widget A', 40, category='widget', weight=1), h.product('b', 'Widget B', 30, category='widget', weight=5)]
    for product in products:
        product['units'] = {'weight': 'kg'}
    return h.World(products, 'Buy one widget. ' + sentence + ' Budget 100 credits.', exhaustive=True)


def cheap_request(objective):
    request = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                         objective=objective, exhaustive=True)
    next(a for a in request['actions'] if a['role'] == 'detail')['records']['units'] = ['units']
    return request


PARETO_QUERY = 'Buy one chair that is both cheap and light within 100 credits.'
PARETO = {'mode': 'pareto', 'scope': 'item', 'criteria': [{'field': '@price', 'direction': 'min'}, {'field': 'weight', 'direction': 'min'}],
          'quote': 'both cheap and light'}


def pareto_world(rows):
    """rows: (id, price, weight or None)."""
    products = []
    for pid, price, weight in rows:
        facts = {} if weight is None else {'weight': weight}
        products.append(h.product(pid, 'Chair ' + pid.upper(), price, category='chair', **facts))
    return h.World(products, PARETO_QUERY, exhaustive=True)


def pareto_request():
    return h.contract(items=[h.item('1', 'chair')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                      objective=copy.deepcopy(PARETO), exhaustive=True)


# --------------------------------------------------------------------------
# §5: fact answers and refusal plus need (Wesley round-10 world shapes, rebuilt)
# --------------------------------------------------------------------------

FACT_PRODUCTS = [h.product('a', 'Widget A', 20, material='Tritan copolyester'), h.product('b', 'Widget B', 30, material='steel')]
FACT_QUERY = 'Buy one widget that is not plastic within 100 credits.'
FACT_PRED = {'key': 'plastic', 'item': '1', 'field': 'material', 'op': 'eq', 'value': 'plastic', 'unit': '', 'hard': True, 'quote': 'plastic'}
REFUSAL_QUERY = 'Buy one widget within 100 credits. Ask for my approval before buying.'
REFUSAL_PRODUCTS = [h.product('a', 'Widget A', 30, material='plastic'), h.product('b', 'Widget B', 40, material='steel')]
DETAIL = 'It has to be steel.'


def fact_reply_clause(engine, question, quote, vote):
    row = {'kind': 'answer', 'quote': quote, 'targets': []}
    if engine == 'M0':
        row['basis'] = {'question': question, 'scope': 'current_proposal', 'act': 'approve' if vote == 'yes' else 'refuse', 'items': ['1']}
    else:
        row['response_to'] = {'question': question, 'subject': 'selection', 'act': 'accept' if vote == 'yes' else 'reject', 'items': ['1']}
    return row


def steel_revision(quote):
    return {'op': 'add', 'target': 'predicate:material', 'explicit': True, 'quote': quote,
            'new_value': {'item': '1', 'field': 'material', 'op': 'eq', 'value': 'steel', 'unit': '', 'hard': True}}
