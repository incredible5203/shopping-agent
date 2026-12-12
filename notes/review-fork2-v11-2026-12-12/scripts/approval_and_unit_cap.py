"""Probe two remaining v11 boundary failures with local synthetic stores."""

import argparse
import json
from pathlib import Path
import runpy


REPO = Path(__file__).resolve().parents[3]
SUPPORT = runpy.run_path(str(REPO / 'notes/review-fork2-v5-2026-12-11/scripts/code/common.py'))
LAMP = 'p-a101'


def episode(agent, client, quantity, price, **kwargs):
    row = SUPPORT['L'](LAMP, 'Lamps', price, {'color': 'ivory', 'material': 'steel'})
    ep, shop = SUPPORT['episode'](agent, client, [row], [('lamp', 'Lamps', quantity, ['color: ivory'])],
                                  budget=3000, steps=20, **kwargs)
    ep.brief['budget_unit'] = 'US cents'
    return ep, shop


def approvals(agent, client, args):
    ep, shop = episode(agent, client, 1, 1200, cart=[(LAMP, 1)], process=SUPPORT['APPROVAL'])
    ep.msg_limit = 3
    ep.request = 'Buy an ivory lamp. I need to approve the exact current order before you buy.'
    proposed = False

    def reader(kind, prompt, *unused, **kwargs):
        nonlocal proposed
        if kind != 'gate':
            return None
        if proposed:
            return {'call': None, 'steps': []}
        proposed = True
        return {'call': {'tool': 'message_customer', 'args': args}, 'steps': []}

    ep.ask = reader
    ep.finish()
    return {'case': 'approval', 'valid_args': bool(args), 'questions_delivered': shop.nmsg,
            'checkout_calls': shop.calls.count('checkout'), 'purchased': bool(SUPPORT['bought'](shop))}


def each_cap(agent, client, quantity):
    ep, shop = episode(agent, client, quantity, 2000, scope='each')
    ep.request = f'Buy {quantity} ivory lamps. Each lamp costs at most 3000 US cents.'
    candidates = ep.proven_candidates(1)
    faults = ep.basket_faults({LAMP: quantity})
    ep.order_proven('unit cap')
    return {'case': 'unit cap', 'requested_quantity': quantity, 'candidate_count': len(candidates),
            'hypothetical_cart_faults': len(faults), 'bought_quantity': (SUPPORT['bought'](shop) or {}).get(LAMP, 0)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path, help='Path to a frozen agent module')
    agent, client = SUPPORT['load'](str(parser.parse_args().agent.resolve()))
    for args in ({'text': 'May I place the order?'}, {}):
        print(json.dumps(approvals(agent, client, args), sort_keys=True))
    for quantity in (1, 2):
        print(json.dumps(each_cap(agent, client, quantity), sort_keys=True))


if __name__ == '__main__':
    main()
