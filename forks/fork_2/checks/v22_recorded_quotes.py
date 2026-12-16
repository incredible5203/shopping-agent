"""Exercise the candidate's checkout gate in separately reconstructed KE6 states.

Supply the paid KE6 seed-1 directory and an agent file. Each local run restores
the first refusal and follows the original store actions to a selected quote.
It then tries one purchase with no new model responses.
"""

import argparse
import copy
import hashlib
import json
import os
import runpy
import sys
from pathlib import Path


FORK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FORK / 'analysis/v22-plan'))
from p2_judge import ReplicaBasket

FIXTURE = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
PAID_SHA = '14a07e575903c29e8f2b8f59e20b1f986a8b35100e24b5bac437a5046339fdbf'
PRICE_POINTS = {'t-0040fbe66b': ((105, 7644), (165, 7242)), 't-56b3551396': ((59, 2365), (78, 2361))}


def probe(module, client, run, task, quote_step):
    saved = json.loads((run / 'worlds' / f'X0-{task}.json').read_text())
    trace = json.loads((run / 'events' / f'X0-{task}.json').read_text())
    brief = next(row['brief'] for row in trace if row['kind'] == 'brief')
    world = ReplicaBasket(task.split('+'), variants=saved['variants'])
    first_purchase = next(step for step, row in enumerate(saved['canonical_calls'], 1) if row['name'] == 'submit_purchase')
    for step, call in enumerate(saved['calls'][:first_purchase], 1):
        first_reply = world.respond({'step': step, 'action': call})
    FIXTURE['install'](client, world)
    ep = module.Loom(world.episode())
    ep.no_credit = True
    ep.request = world.query
    ep.ask_brief = lambda: copy.deepcopy(brief)
    ep.read_request()
    ep.price_key = 'price' if world.contract_style == 'A' else 'list_price'
    ep.stock_key = 'in_stock'
    for call, seen in zip(world.calls, world.observations, strict=True):
        if call['name'] not in (ep.roles.get('buy'), ep.roles.get('refuse'), ep.roles.get('ask')):
            ep.absorb(ep.unspelled(call['name'], seen))
    ep.cart_lines = {row['id']: row['qty'] for row in world.trolley if row['qty'] > 0}
    ep.cart_at = max(step for step, row in enumerate(saved['canonical_calls'][:first_purchase], 1)
                     if row['name'] == 'put_quantity')
    ep.env.step = first_purchase
    ep.checkout_refused(first_reply, dispatched=True)
    for call in saved['calls'][first_purchase:quote_step]:
        name, args = call['name'], call['args']
        reply = ep.act(name, args)
        assert reply is not None, (quote_step, ep.step, ep.checkout_blocked)
        seen = reply['observation']
        if name != ep.roles.get('ask'):
            ep.absorb(seen)
        if name == ep.roles['cart']:
            ep.note_cart(name, args, seen)
    assert world.calls == saved['calls'][:quote_step]
    assert world.canonical_calls == saved['canonical_calls'][:quote_step]
    assert world.canonical_observations == saved['canonical_observations'][:quote_step]
    assert not world.orders and not world.finished
    quotes = [row for row in ep.trace if row['kind'] == 'checkout_quote' and row.get('verified') is True]
    last_quote = quotes[-1] if quotes else {}
    pending = {ident: sorted(ep.checkout_pending.get(ident, ())) for ident in ep.cart_lines
               if ep.checkout_pending.get(ident)}
    expected_cart = {row['id']: row['qty'] for row in world.trolley if row['qty'] > 0}
    hold = ep.purchase_hold()
    if not hold:
        ep.act(ep.roles['buy'], ep.brief['buy_args'])
    return dict(task=task, seeded_state='recorded brief and exact first-refusal cart, then recorded store actions',
                price_event=world.checkout_event, quote_step=quote_step, accepted_step=last_quote.get('step'),
                accepted_total=last_quote.get('total'), exact_quote=last_quote.get('basket'),
                current_price_pending=pending, guard_hold=hold, orders=world.orders, expected_cart=expected_cart,
                score=(world.basket_verdict() if world.orders else None), charged_model_requests=len(ep.model_rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    os.environ['REPLICA_SHOPPER_SEED'] = '1'
    run = args.run.resolve()
    summary = json.loads((run / 'summary.json').read_text())
    assert summary['artifacts']['X0'] == ['forks/fork_2/agent.py', PAID_SHA]
    digest = hashlib.sha256(args.candidate.read_bytes()).hexdigest()
    module, client = FIXTURE['load'](str(args.candidate.resolve()))
    tasks = [row['task'] for row in map(json.loads, (run / 'episodes.jsonl').read_text().splitlines())]
    results = []
    for name, points in PRICE_POINTS.items():
        task = next(item for item in tasks if item.startswith(name))
        for quote_step, amount in points:
            report = probe(module, client, run, task, quote_step)
            report['candidate_sha'] = digest
            order = report['orders'][0] if len(report['orders']) == 1 else {}
            lines = order.get('lines', [])
            purchased = {row['id']: row['how_many'] for row in lines}
            ok = (report['accepted_step'] == quote_step and order.get('step') == quote_step + 1
                  and report['accepted_total'] == amount == order.get('charged')
                  and report['exact_quote'] == purchased == report['expected_cart']
                  and len(lines) == len(purchased) == 6 and report['charged_model_requests'] == 0
                  and not report['guard_hold'] and not report['current_price_pending']
                  and report['score']['checkout_event_fault'] is None)
            results.append(ok)
            print('ok' if ok else 'BAD', json.dumps(report, sort_keys=True), flush=True)
    assert hashlib.sha256(args.candidate.read_bytes()).hexdigest() == digest
    print(f'passed {sum(results)} of {len(results)}')
    return int(not all(results))


if __name__ == '__main__':
    raise SystemExit(main())
