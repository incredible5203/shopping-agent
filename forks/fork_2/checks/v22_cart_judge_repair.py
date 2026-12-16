"""Independent cart-repair judge and manifest controls. No candidate or provider is run."""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'analysis/v22-plan'))
import cart_judge_repair as judge
import cart_repair_matrix as matrix
import cart_replay_coverage as coverage


def write():
    return dict(order_cart_total=220, trolley_items=[
        dict(product_id='blue', amount=1, list_price=150), dict(product_id='black', amount=1, list_price=70)])


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.basket = {'blue': 1, 'black': 1}
        self.prices = {'blue': 150, 'black': 70}
        self.body = write()
        self.world = SimpleNamespace(
            contract_style='B', canonical_calls=[dict(name='put_quantity', args=dict(article='blue'))],
            canonical_observations=[dict(id='blue', qty=1)], observations=[self.body])
        self.carts = {0: (('black', 1),), 1: tuple(sorted(self.basket.items()))}

    def quote(self):
        return judge.current_quote(self.world, self.carts, {1: self.prices, 2: self.prices}, 0, len(self.carts)-1)

    def test_exact(self):
        self.body['trolley_items'].reverse()
        self.world.observations[0] = dict(outer=dict(inner=self.body))
        self.assertEqual(self.quote(), dict(step=1, basket=self.basket, prices=self.prices, total=220))

    def test_failure_markers(self):
        for field, value in [('fault_text', 'failure'), ('refused', True), ('was_applied', False),
                             ('ok', False), ('refusal', ['rejected'])]:
            with self.subTest(field=field):
                self.world.observations[0] = dict(outer={**self.body, field: value})
                self.assertIsNone(self.quote())
                self.world.observations[0] = self.body
                self.world.canonical_observations[0][field] = value
                self.assertIsNone(self.quote())
                del self.world.canonical_observations[0][field]

    def test_wrong_cart_at_same_charge(self):
        for changed in [dict(product_id='wrong'), dict(product_id='black'), dict(amount=True),
                        dict(amount=2), dict(quantity=5)]:
            self.world.observations[0] = write()
            self.world.observations[0]['trolley_items'][0].update(changed)
            self.assertIsNone(self.quote())
        self.world.canonical_observations[0]['id'] = 'another'
        self.world.observations[0] = self.body
        self.assertIsNone(self.quote())

    def test_rewrite_and_failed_read(self):
        self.world.canonical_calls.append(dict(name='put_quantity'))
        self.world.canonical_observations.append(dict(id='blue', qty=1))
        self.world.observations.append({'ok': True})
        self.carts[2] = self.carts[1]
        self.assertIsNone(self.quote())
        self.world.canonical_calls[1]['name'] = 'trolley_contents'
        self.world.canonical_observations[1] = dict(issue='failed')
        self.assertIsNone(self.quote())

    def test_fee_arithmetic(self):
        self.body['mandatory_fees'] = 40
        self.assertIsNone(self.quote())
        self.body['order_cart_total'] = 260
        self.assertEqual(self.quote()['total'], 260)
        self.body.update(delivery_fee=40, fees=40, optional_gift_wrap_fee=40)
        self.assertEqual(self.quote()['total'], 260)
        self.body['service_fee'] = 40
        self.assertIsNone(self.quote())
        self.body.update(order_cart_total=300, mandatory_fees=80, fees=80)
        self.assertEqual(self.quote()['total'], 300)
        self.body['custom_charge'] = 40
        self.assertIsNone(self.quote())

    def test_money(self):
        line = self.body['trolley_items'][0]
        line['unit_price'] = dict(currency='USD', amount=1.5)
        self.assertEqual(self.quote()['total'], 220)
        for value in (100, dict(currency='USD', amount=1), dict(currency='EUR', amount=1.5), 1.5, True):
            line['unit_price'] = value
            self.assertIsNone(self.quote())

    def test_normalized_aliases_and_unknown_liabilities(self):
        for field in ('requiredDeposit', 'compulsory_cost', 'taxes'):
            with self.subTest(field=field):
                self.body[field] = 40
                self.assertIsNone(self.quote())
                del self.body[field]
        self.body.update(deliveryFees=40, delivery_fee=40, serviceCharges=40, order_cart_total=300)
        self.assertEqual(self.quote()['total'], 300)
        self.body['trolley_items'][0]['unitPrice'] = 100
        self.assertIsNone(self.quote())

    def test_conflicting_total_and_canonical_write(self):
        for field in ('amount_due', 'payableTotal', 'total_due', 'grand_total'):
            self.body[field] = 195
            self.assertIsNone(self.quote())
            del self.body[field]
        self.world.canonical_calls[0]['args'].update(count_needed=2, verb_type='plus')
        self.assertIsNone(self.quote())
        self.world.canonical_calls[0]['args'].update(count_needed=1)
        self.assertIsNotNone(self.quote())

    def test_required_line_set(self):
        body = dict(grand_total_cost=220, lines_lines=[dict(id='blue', qty=1, price=150), dict(id='black', qty=1)])
        args = body, judge.DEFAULT, self.basket, self.prices
        self.assertIsNone(judge.receipt(*args))
        self.assertEqual(judge.receipt(*args, required={'blue'})['prices'], {'blue': 150})
        self.assertIsNone(judge.receipt(*args, required={'black'}))
        body['lines_lines'][0]['unit_price'] = 100
        self.assertIsNone(judge.receipt(*args, required={'blue'}))


class HoldTests(unittest.TestCase):
    def test_rounded_clock(self):
        ambiguous = [(1, 20.9), (2, 21.0), (3, 21.0)]
        self.assertIsNone(judge.hold_step({'at': 21.0}, ambiguous, 2, None))
        self.assertEqual(judge.hold_step({'at': 21.0, 'left': 4}, ambiguous, 2, 5), 1)
        self.assertEqual(judge.hold_step({'at': 21.0, 'step': 2}, ambiguous, 2, None), 2)
        self.assertIsNone(judge.hold_step({'step': 3}, ambiguous, 2, None))
        self.assertIsNone(judge.hold_step({'step': 2, 'left': 4}, ambiguous, 2, 5))

    def test_split_goal(self):
        tasks = ['router', 'battery']
        products = {i: dict(row=dict(aisle_name='routers')) for i in ('a', 'b')}
        store = SimpleNamespace(catalogue=products, tasks={'router': dict(labels=dict(rules=dict(budget=1500)))})
        world = SimpleNamespace(store=store, aisles=['routers', 'batteries'])
        basket = {'a': 1, 'b': 1}
        faults, unknown = judge.spending(world, tasks, basket, dict(a=1123, b=1070), 2193, None)
        self.assertEqual((faults, unknown), ([dict(goal='router', total=2193, cap=1500)], []))
        self.assertEqual(judge.spending(world, tasks, basket, dict(a=500, b=1000), 1500, None), ([], []))
        self.assertTrue(judge.spending(world, tasks, basket, dict(a=500), 1500, None)[1])
        self.assertTrue(judge.spending(world, tasks, {'a': 2}, dict(a=800), 1600, None)[0])
        world.aisles[1] = 'routers'
        self.assertEqual(len(judge.spending(world, tasks, basket, dict(a=500, b=1000), 1500, None)[1]), 2)

    def test_scoped_read_and_revised_total(self):
        tasks = ['knits', 'other']
        store = SimpleNamespace(tasks={'knits': dict(labels=dict(rules=dict(budget=180))), 'other': {}},
                                catalogue=dict(a=dict(row=dict(aisle_name='coats')),
                                               b=dict(row=dict(aisle_name='hoodies'))))
        world = SimpleNamespace(store=store, aisles=['coats', 'hoodies'])
        basket = dict(a=1, b=1)
        self.assertEqual(judge.required_prices(world, tasks, basket, {}), {'a'})
        self.assertEqual(judge.required_prices(world, tasks, basket, dict(budget_scope='each')), {'a', 'b'})
        event = dict(ground='budget up', limit=250)
        self.assertTrue(judge.spending(world, tasks, basket, dict(a=200), 230, event)[0])
        self.assertFalse(judge.spending(world, tasks[:1], dict(a=1), {}, 230, event)[0])
        lower = dict(ground='budget down', limit=190)
        self.assertTrue(judge.spending(world, tasks, basket, dict(a=150), 220, lower)[0])

    def test_independent_product_facts(self):
        rule = dict(cheapest=True, constraints=[{'field': 'material', 'value': 'plastic'}])
        task = dict(goal_text='Cheapest plastic dining room set', labels=dict(rules=rule))
        records = [dict(id='current', price=3212), dict(id='other', name='Plastic dining room set',
                   stock_ok=True, price=2648, facts={'material': 'plastic'})]
        world = SimpleNamespace(canonical_calls=[{'name': 'contrast_products'}],
                                canonical_observations=[dict(listings_set=records)], checkout_event=None,
                                store=SimpleNamespace(tasks={'task': task}))
        eligibility = dict(requested_kind='dining room set', title_kind='Dining Room Set',
                           quantity=1, stock=True, requirements=[])
        evidence = dict(unit='CENTS', candidate='other', candidate_price=2648, unit_price=3212, eligibility=eligibility)
        reason = dict(line='current', evidence=evidence, requirement='cheapest')

        def problems():
            return judge.alternative_issues(reason, world, ['task'], 1, dict(current=1), dict(current=3212))

        self.assertFalse(problems())
        records[1]['name'] = 'Modern Minimalist Bookends'
        self.assertTrue(problems())
        records[1]['name'] = 'Dining room set'
        records[1]['price'] = 4000
        self.assertTrue(problems())
        records[1]['price'] = 2648
        records[1]['facts'].clear()
        self.assertTrue(problems())
        records[1]['facts']['material'] = 'plastic'
        world.checkout_event = dict(ground='stock', line='other', step=2)
        self.assertFalse(problems())
        world.checkout_event['step'] = 1
        self.assertTrue(problems())

    def test_measurement_requires_consistent_observations(self):
        task = dict(goal_text='Choose the cardigan with the most length')
        records = [dict(id='current', facts=dict(length='20 in')),
                   dict(id='rival', name='Cardigan', stock_ok=True, facts=dict(length='24 in'))]
        world = SimpleNamespace(canonical_calls=[{'name': 'contrast_products'}], checkout_event=None,
                                canonical_observations=[dict(listings_set=records)],
                                store=SimpleNamespace(tasks={'task': task}))
        evidence = dict(candidate='rival', property='length', values=[[20, 'in'], [24, 'in']],
                        eligibility=dict(requested_kind='cardigan', title_kind='Cardigan', quantity=1,
                                         stock=True, requirements=[]))
        reason = dict(line='current', requirement='most', evidence=evidence)
        args = reason, world, ['task'], 1, dict(current=1), {}
        self.assertFalse(judge.alternative_issues(*args))
        records[1]['facts']['length'] = '24 cm'
        self.assertTrue(judge.alternative_issues(*args))
        evidence['values'][1][1] = 'cm'
        self.assertTrue(judge.alternative_issues(*args))


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        # Dry plans test the structure only. An actual registration also verifies both Git blobs.
        self.manifest = matrix.registration('d' * 40, 'b' * 64)
        self.waves = deepcopy(self.manifest['waves'])

    def test_scopes(self):
        self.assertEqual(len(matrix.verify_plans(self.manifest, self.waves)), 130)
        self.assertEqual(len(matrix.verify_plans(self.manifest, self.waves[:1], stage=True)), 46)
        launched = [dict(self.waves[0], parallel_runs=5, start='2026-12-16T12:32:44+00:00')]
        self.assertEqual(len(matrix.verify_plans(self.manifest, launched, stage=True)), 46)
        with self.assertRaises(ValueError):
            matrix.verify_plans(self.manifest, [dict(launched[0], parallel_runs=6)], stage=True)
        for group in (self.waves[:1], self.waves[1:], self.waves[::-1], self.waves + self.waves):
            with self.assertRaises(ValueError):
                matrix.verify_plans(self.manifest, group)

    def test_wrong_job(self):
        for change in (dict(sha256='c' * 64), dict(seed=2), dict(episode_call_cap=999), dict(variants='')):
            broken = deepcopy(self.waves)
            broken[1]['jobs'][0].update(change)
            with self.assertRaises(ValueError):
                matrix.verify_plans(self.manifest, broken)
        jobs = self.waves[0]['jobs']
        jobs[0] = jobs[1]
        with self.assertRaises(ValueError):
            matrix.verify_plans(self.manifest, self.waves)

    def test_prior_hashes(self):
        baseline, jobs, refs = matrix.references()
        for sha in [baseline['held_sha256'], refs['immediate']['artifact_sha256'],
                    jobs['frozen_g']['sha256'], jobs['failed_v22']['sha256']]:
            with self.assertRaises(ValueError):
                matrix.registration('d' * 40, sha)

    def test_partial_calls(self):
        ep = dict(episode='X0:item', task='item', slot='X0', inference_calls=1, cost_usd=0, hung=False, error=None)
        request = dict(model=matrix.MODELS[0], temperature=0)
        call = dict(episode='X0:item', call=1, status=200, cost=0, cost_reported=True, model=request['model'],
                    request=request, response={'choices': [{}]})
        job = dict(tasks=['item'], episode_call_cap=2)
        summary = dict(calls=1, spent_usd=0, refused_by_limit=0)
        matrix.verify_calls([ep], [call], summary, job)
        for altered in ([], [call, call], [dict(call, episode='X0:other')], [dict(call, call=2)],
                        [dict(call, request=dict(request, temperature=.1))], [dict(call, cost=.01)]):
            with self.assertRaises(ValueError):
                matrix.verify_calls([ep], altered, dict(summary, calls=len(altered)), job)
        with self.assertRaises(ValueError):
            matrix.verify_calls([ep, ep], [call], summary, job)

    def test_issues_and_quality_are_separate(self):
        report = dict(complete_matrix=True, scope='full', issues=[], quality_review_required=[],
                      results=dict(bars_failed={}, review_required=[]))
        self.assertTrue(matrix.accepted(report))
        for changed in [dict(complete_matrix=False), dict(issues=['missing']),
                        dict(quality_review_required=[dict(lost_complete=True)]),
                        dict(results=dict(bars_failed={'B2': 1}, review_required=[]))]:
            self.assertFalse(matrix.accepted({**report, **changed}))
        subset = dict(report, complete_matrix=False, scope='checkout')
        self.assertTrue(matrix.accepted(subset, stage=True))
        self.assertFalse(matrix.accepted(subset))


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.ep = dict(task='item', inference_calls=1, world_calls=['checkout'], orders=[dict(charged=20)],
                       declines=[], verdict=dict(category='correct', correct=True))
        meta = dict(build='native', seed=3, native='prior', case_count=1, log_sha256={'calls': 'abc'})
        self.runs = {'one': dict(meta, tasks={'item': (self.ep, 'world')})}
        common = dict(directory='one', seed=3, native='prior', task='item', world_sha256='world')
        counts = dict(native_equal=1, **{'working:equal': 1})
        self.rows = [
            dict(kind='sources', sources={'prior': dict(sha256='a'), 'working': dict(sha256='b')}),
            dict(kind='recording', directory='one', **meta),
            dict(kind='native_equal', model_calls=1, actions=1, **common),
            dict(kind='comparison', arm='working', matched_model_calls=1, model_call=None,
                 first_action_difference=None, native_verdict=['correct'], verdict=['correct'], status='equal', **common),
            dict(kind='run_summary', directory='one', counts=counts), dict(kind='summary', counts=counts)]

    def verify(self, rows):
        return coverage.validate(rows, self.runs, 'prior', 'a', 'b')

    def test_multiple_invocations(self):
        self.assertTrue(self.verify(self.rows)['all_equal'])
        second = [dict(row, directory='two') if 'directory' in row else row for row in self.rows]
        self.runs['two'] = self.runs['one']
        self.assertEqual(self.verify(self.rows + second)['status']['equal']['prior_complete'], 2)
        with self.assertRaises(ValueError):
            self.verify(self.rows)

    def test_partial_or_duplicate(self):
        for rows in (self.rows[:-1], self.rows[1:], self.rows + self.rows,
                     self.rows[:2] + self.rows[3:], self.rows[:3] + self.rows[4:]):
            with self.assertRaises(ValueError):
                self.verify(rows)

    def test_false_match(self):
        for change in (dict(world_sha256='other'), dict(matched_model_calls=0), dict(arm='old'),
                       dict(status='error'), dict(verdict=['wrong_order'])):
            broken = deepcopy(self.rows)
            broken[3].update(change)
            with self.assertRaises(ValueError):
                self.verify(broken)

    def test_interrupted_suffix(self):
        row = dict(self.rows[3], matched_model_calls=0, model_call=1, status='stopped_on_model_request',
                   verdict=None, first_action_difference={'at': 1, 'before': {'name': 'checkout'}, 'after': None})
        self.assertEqual(coverage.classify(row, self.ep)['store'], 'unexecuted suffix')
        row['first_action_difference']['after'] = {'name': 'decline'}
        self.assertEqual(coverage.classify(row, self.ep)['store'], 'different action or ending')


if __name__ == '__main__':
    unittest.main()
