"""Offline worlds for the prospective R16 MULTI acceptance (development evidence).

Built only from tests/ helpers: the h7-style plain world (via
test_multi_r4_remediation), the R15 TF6-shaped variant world and honest
scripted roles. No reviewer probe is imported. Every shopper answers from the
world's own facts; product identities and facts exist only in fixtures.
"""
from __future__ import annotations

import copy
import json
import re

from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY
import r15_multi_worlds as V

PREFER = 'I strongly prefer the red BL22B'
BUDGET459 = {'value': 459, 'unit': 'PHP', 'quote': 'at or below 459 PHP'}
TF6_HEAD = 'I need headphones at or below 459 PHP, in stock. '


# --------------------------------------------------------------------------
# TF6-shaped headphone worlds with exact target/SKU loss events
# --------------------------------------------------------------------------

class LossWorld(V.VariantWorld):
    """`lose` goes out of stock when it is added.

    event: 'exact' reports a store stockout for the lost SKU; 'wrong' makes
    `wrong` (another SKU) sell out instead and truthfully reports that; 'none'
    reports a targetless stockout; 'silent'
    reports nothing. `restore_after` puts the lost SKU back in stock after that
    many further environment calls (a later read can observe it).
    """

    def __init__(self, query, products, lose=None, event='exact', wrong=None, restore_after=None, **kw):
        super().__init__(query, products, **kw)
        self.lose, self.event, self.wrong, self.restore_after = lose, event, wrong, restore_after
        self.lost_at = None

    def handle(self, name, args):
        if self.lost_at is not None and self.restore_after is not None and len(self.calls) - self.lost_at > self.restore_after:
            for product in self.products:
                for v in product['variants']:
                    if v['sku'] == self.lost_at_sku:
                        v['in_stock'] = True
            self.restore_after = None
        result = super().handle(name, args)
        if name == 'add_to_cart' and self.lose and args.get('sku') == self.lose and isinstance(result, dict) and 'added' in result:
            product, v = self.find(args['product_id'], args['sku'])
            if self.event == 'wrong':
                # A truthful event about another SKU: that SKU, not the added one, sells out.
                product, v = self.find(*self.wrong)
            v['in_stock'] = False
            if self.event != 'wrong':
                result['added']['in_stock'] = False
            result['cart'] = self.cart_rows(current=True)
            target = {'product_id': product['product_id'], 'sku': v['sku']}
            if self.event in ('exact', 'wrong'):
                result['market_event'] = {'kind': 'stockout', 'target': target, 'in_stock_before': True, 'in_stock_after': False}
            elif self.event == 'none':
                result['market_event'] = {'kind': 'stockout', 'in_stock_before': True, 'in_stock_after': False}
            self.lost_at, self.lost_at_sku, self.lose = len(self.calls), v['sku'], None
        return result


def headphone(pid, sku, price, color, model, title=None, stock=True):
    return V.prod(pid, title or ('%s headphones %s' % (model, color)), [V.variant(sku, price, stock=stock, options=color)],
                  category='headphones', facts={'condition': 'new', 'color': color, 'model': model})


def small_catalog(red_stock=True):
    return [headphone('h3', 'h3-r', 399, 'red', 'QX9'), headphone('h1', 'h1-r', 459, 'red', 'BL22B', stock=red_stock),
            headphone('h2', 'h2-b', 459, 'beige', 'BL22B')]


def recorded_like_catalog():
    """A cheaper other-model red is listed first; the preferred red is one of six same-model listings."""
    rows = [headphone('k2', 'k2-red', 292, 'red', 'K2pro', title='V2S K2pro foldable headphones red'),
            headphone('f15', 'f15-k', 300, 'black', 'F15', title='LED F15 wired headphones')]
    for index, colour in enumerate(['beige', 'pink', 'kuromi', 'hangyodon', 'blue', 'red']):
        rows.append(headphone('bl%d' % index, 'bl22b-%s' % colour, 459, colour, 'BL22B', title='Disney BL22B headphones %s' % colour))
    return rows


def tf6_request(world, *, hard=False, model_quote=PREFER, fallback=None, extra=None):
    predicates = [{'key': 'red', 'item': '1', 'field': 'color', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': hard, 'quote': PREFER},
                  {'key': 'model', 'item': '1', 'field': 'model', 'op': 'eq', 'value': 'BL22B', 'unit': '', 'hard': hard, 'quote': model_quote}]
    request = V.contract(world, [V.item('1', 'headphones')], budget=BUDGET459, predicates=predicates)
    add = next(a for a in request['actions'] if a['role'] == 'cart_add')
    add['records'] = {'events': {'path': ['market_event'], 'kind': 'store'}}
    if fallback is not None:
        request['fallbacks'] = [fallback]
    if extra:
        request.update(extra)
    return request


def fallback_for(quote, tiers, trigger=None):
    row = {'item': '1', 'quote': quote, 'tiers': [{'conditions': list(t)} for t in tiers]}
    if trigger:
        row['trigger'] = {'kind': 'selected_offer_loss', 'quote': trigger, 'from_tier': 0, 'to_tier': 1}
    return row


def run_tf6(target, query, request_for, products=None, exhaustive=False, **world):
    built = LossWorld(query, products or small_catalog(), shopper=lambda text, w: ('Yes.', {'kind': 'yes'}), exhaustive=exhaustive, **world)
    V.run(target, built, request_for(built))
    return built


# --------------------------------------------------------------------------
# Plain-world value arguments (meaning-only Yes versus actual withdrawal)
# --------------------------------------------------------------------------

def run_value(target, first, *, label='whole', withdraw=False):
    """Meaning questions get Yes; an exact withdrawal question gets Yes only if `withdraw`."""
    def shopper(question, world):
        if len(world.messages) == 1:
            return first
        low = question.casefold()
        if 'withdraw' in low or re.search(r'\bdrop\b', low):
            return 'Yes.' if withdraw else 'No.'
        return 'Yes.'
    world = h.World([h.product('a', 'Widget A', 30)], QUERY, shopper=shopper)

    def interpretation(question, kind, value):
        text = h.reply_text(value)
        out = interpreted(target, question, value, 'no' if text == 'No.' else 'yes')
        if text == first and label == 'split':
            chunks = [p.strip(' ,.!;:()—–-') for p in re.split(r'[,.;:()—–]|\bbut\b', first) if p.strip(' ,.!;:()—–-')]
            out = interpreted(target, question, value, pieces=[(p, 'answer') for p in chunks])
        if text == first and label == 'omitted':
            out['clauses'] = []
        return out
    execute(target, world, compiled(), interpret=interpretation)
    return world


# --------------------------------------------------------------------------
# Joint basket worlds with an honest relation-answering shopper
# --------------------------------------------------------------------------

def honest_relation_shopper(question, world):
    """Answer only from the actual facts named in an atomic relation question."""
    pair = re.findall(r'=([^\s,?]+)', question)
    if 'relation' in question.casefold() and len(pair) == 2:
        return 'Yes.' if pair[0].casefold() == pair[1].casefold() else 'No.'
    if 'preference' in question.casefold():
        return 'No preference.'
    return 'Yes.'


def relation_interpreter(table):
    def interpret(question, kind, reply):
        text = h.reply_text(reply)
        row = table.get(text, ('yes' if text.startswith('Yes') else 'no' if text.startswith('No.') else 'unknown', []))
        out = {'reply': {'answer': row[0], 'quote': text}, 'revisions': [], 'unresolved': []}
        if kind == 'preference':
            out['clarification'] = {'status': 'no_preference', 'quote': text}
        return out
    return interpret


def plain_product(pid, title, price, category, stock=True, **facts):
    return h.product(pid, title, price, category=category, stock=stock, **facts)
