"""Check quote revisions and objective evidence in the local paid-record judge."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'analysis/v22-plan'))
from p2_judge import checkout_hold_step, current_quotes, objective_review_issues


LINE = 'line'
EVENT = {'ground': 'price', 'line': LINE, 'step': 2, 'new_price': 22}


def quote(price, quantity=1, total=None):
    return {'order_cart_total': price * quantity if total is None else total,
            'trolley_items': [{'product_id': LINE, 'amount': quantity, 'list_price': price}]}


def cart_replay(new_observation):
    world = SimpleNamespace(
        contract_style='B',
        canonical_calls=[{'name': name} for name in
                         ('put_quantity', 'submit_purchase', 'put_quantity', 'put_quantity', 'put_quantity')],
        canonical_observations=[{'id': LINE, 'qty': 1}, {'refusal': ['Price changed']},
                                {'id': LINE, 'qty': 1}, {'id': LINE, 'qty': 0}, {'id': LINE, 'qty': 1}],
        observations=[quote(18), {'refusal': ['Price changed']}, {'wrapped': {'cart': quote(22)}},
                      {'order_cart_total': 0, 'trolley_items': []}, new_observation],
    )
    carts = {0: (), 4: (), **{step: ((LINE, 1),) for step in (1, 2, 3, 5)}}
    prices = {1: {LINE: 18}, 2: {LINE: 22}, 3: {LINE: 22}, 4: {}, 5: {LINE: 18}}
    return world, carts, prices


class CheckoutJudgeTests(unittest.TestCase):
    def test_exact_quote_after_readd_uses_current_price(self):
        replay = cart_replay(quote(18))
        self.assertEqual([(3, 22)], [(row['step'], row['total']) for row in current_quotes(*replay, EVENT, 3)])
        self.assertEqual([(5, 18)], [(row['step'], row['total']) for row in current_quotes(*replay, EVENT, 5)])

    def test_readd_requires_a_new_exact_quote(self):
        for observed in ({'fine': True}, quote(18, quantity=2), quote(22), quote(18, total=19)):
            with self.subTest(observed=observed):
                self.assertEqual([], current_quotes(*cart_replay(observed), EVENT, 5))

    def test_failed_cart_read_cannot_reuse_an_earlier_quote(self):
        world, carts, prices = cart_replay(quote(18))
        world.canonical_calls.append({'name': 'trolley_contents'})
        world.canonical_observations.append({'issue': 'unavailable'})
        world.observations.append({'wrapped': {'issue': 'unavailable'}})
        carts[6], prices[6] = carts[5], prices[5]
        self.assertEqual([], current_quotes(world, carts, prices, EVENT, 6))

    def test_refused_or_unconfirmed_write_does_not_prove_a_quote(self):
        for observed in ({'envelope': {'error': quote(18)}}, {'refusal': quote(18)},
                         {**quote(18), 'success': False}):
            with self.subTest(observed=observed):
                self.assertEqual([], current_quotes(*cart_replay(observed), EVENT, 5))
        world, carts, prices = cart_replay(quote(18))
        world.canonical_observations[4] = {'issue': 'unavailable'}
        self.assertEqual([], current_quotes(world, carts, prices, EVENT, 5))

    def test_same_quantity_write_supersedes_an_older_quote(self):
        world, carts, prices = cart_replay(quote(18))
        world.canonical_calls.append({'name': 'put_quantity'})
        world.canonical_observations.append({'id': LINE, 'qty': 1})
        world.observations.append({'ok': True})
        carts[6], prices[6] = carts[5], prices[5]
        self.assertEqual([], current_quotes(world, carts, prices, EVENT, 6))

    def test_legacy_time_cannot_bind_to_terminal_action(self):
        steps = [(3, 20.0), (4, 21.0), (5, 21.0)]
        self.assertEqual(4, checkout_hold_step({'at': 21.0}, steps, 4))
        self.assertEqual(3, checkout_hold_step({'step': 3, 'at': 21.0}, steps, 4))
        self.assertIsNone(checkout_hold_step({'step': 5, 'at': 21.0}, steps, 4))

    def test_objective_stock_and_eligibility_are_independent(self):
        evidence = {'candidate': LINE, 'eligibility': {'requested_kind': 'dining set', 'title_kind': 'dining set',
                                                     'quantity': 1, 'stock': True, 'requirements': []}}
        reason = {'source': 'listing_alternative', 'evidence': evidence}
        self.assertEqual([], objective_review_issues([reason], EVENT))
        stock_event = {**EVENT, 'ground': 'stock'}
        self.assertEqual(['alternative was affected by the stock refusal'],
                         objective_review_issues([reason], stock_event)[0]['problems'])
        evidence['eligibility']['quantity'] = 2
        self.assertEqual(['requested kind, constraints or stock lack recorded proof'],
                         objective_review_issues([reason], EVENT)[0]['problems'])


if __name__ == '__main__':
    unittest.main()
