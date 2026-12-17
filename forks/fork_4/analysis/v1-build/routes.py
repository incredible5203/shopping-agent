"""Seeded offline comparisons for early cart filling, checkout recovery and proof invalidation."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from offline import load, check
from basket import seeded, ALT, SKU, SET


class Shop:
    def __init__(self, initial, reject):
        self.lines = dict(initial)
        self.calls = []
        self.reject = reject
        self.orders = []

    def respond(self, path, body):
        if path == '/inference/chat/completions':
            assert 'THE NOTE:' in str(body['messages'])
            note = dict(kind='change', price_moved=True)
            data = dict(choices=[dict(message=dict(content=json.dumps(note)))], usage=dict(cost=0.0002))
            return SimpleNamespace(error=None, data=data)
        assert path == '/environment/call'
        call = body['action']
        name, args = call['name'], call['args']
        self.calls.append(call)
        if name == SET:
            sku, qty = args['sku'], args['qty']
            if self.reject and sku == ALT:
                obs = dict(ok=False)
            else:
                if qty:
                    self.lines[sku] = qty
                else:
                    self.lines.pop(sku)
                obs = dict(ok=True, cart=[dict(sku=i, qty=n) for i,n in self.lines.items()])
        elif name == 'ask':
            obs = dict(reply=check.YES)
        else:
            assert name == 'checkout' and args == {}
            self.orders.append(dict(self.lines))
            obs = dict(ok=True)
        return SimpleNamespace(error=None, data=dict(observation=obs, step=body['step'], finished=name=='checkout'))


def setup(agent, left=6, approval=False, reject=False):
    q, _ = seeded(agent, approval=approval)
    q.cart_at = q.env.step = q.max_steps - left
    for i in (SKU,ALT):
        q.full[i] = dict(q.rows[i], attributes=dict(color='blue',material='ceramic',style='round'))
    q.items[0].musts = ['color: blue']
    q.brief['pick'] = 'cheapest'
    shop = check.OfflineProxy.case = Shop(q.cart_lines, reject)
    return q,shop


def exercise(agent):
    result = {}
    for route in ('early', 'review'):
        q, shop = setup(agent)
        shop.lines.clear()
        q.cart_lines.clear()
        calls = [dict(sku=SKU, qty=1)]
        if route == 'early':
            q.cart_early_lines(calls, SET, [SKU], q.left())
            assert not shop.orders
        else:
            q.carry_plan({SKU:1}, calls, SET, 'checkout', [])
            assert shop.orders == [{SKU:1}]
        assert q.cart_lines == shop.lines == {SKU:1}
        assert sum(c['name']==SET for c in shop.calls)==1
        result[route] = shop.calls
    for route in ('sold', 'cheaper', 'late'):
        for reject in (False,True):
            q, shop = setup(agent, reject=reject)
            before = q.hr_snapshot()
            assert q.stated_fit(1,[SKU]) == ALT
            if route == 'sold':
                q.gone[SKU] = q.step
                q.rows[SKU]['stock'] = 0
                q.hr_sold_swap(before)
            elif route == 'cheaper':
                q.budget = 8
                q.hv_repick(before)
            else:
                q.verdicts[q.check_key([ALT])] = True
                q.late_swap([SKU], {SKU:ALT})
            assert not any('crash' in r['kind'] for r in q.trace), q.trace
            assert shop.calls and shop.calls[0] == dict(name=SET, args=dict(sku=ALT,qty=1)), (route,shop.calls,q.trace)
            if reject:
                assert len(shop.calls)==1 and not shop.orders and shop.lines=={SKU:1}, (route,shop.calls)
            else:
                assert shop.orders == [{ALT:1}] and len(shop.calls)==3, (route,shop.calls,q.trace)
            assert q.cart_lines == shop.lines
            result[route + ('_rejected' if reject else '_accepted')] = shop.calls
    q, shop = setup(agent, approval=True)
    q.held = 1
    assert q.late_question() == '' and q.msg_used == 0 and not shop.calls
    assert not q.approved_note() and q.hr_swap_ok(SKU, ALT, 1)
    q.act('ask', dict(message='May I place this order?'))
    assert q.approved_note() and not q.hr_swap_ok(SKU, ALT, 1)
    q.take_note(['The price of the mug just changed.'])
    assert not q.approved_note() and q.unclear
    q.act('checkout', {})
    assert not shop.orders and len(shop.calls) == 1
    result['notice_after_consent'] = shop.calls
    q.cost = q.limits.spend_hard
    assert q.judges() == []
    q.cost -= .000001
    assert q.judges() == [agent.LIGHT]
    result['budget_boundary'] = True
    return result


if __name__ == '__main__':
    a = load(sys.argv[1])
    rows = exercise(a)
    print(json.dumps(dict(sha256=a.source_digest, passed=len(rows), routes=rows), indent=2))
