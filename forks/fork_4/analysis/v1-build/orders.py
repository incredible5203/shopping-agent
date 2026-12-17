"""Wire-level v1 acceptance. Reuse the frozen v0 stimuli, never the pinned failure assertions."""
from collections import Counter
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parent))
from offline import check, HERE, load

sys.path[:0] = [str(HERE.parent/'v0-audit'/'purchase'), str(HERE.parent/'v1-plan')]
import measure
import gate_probe
import message_probe


class Clock:
    now = 1.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class FullShop(measure.Shop):
    """The original simulator supplies the wrong edit once. A real repair is allowed."""
    def respond(self, path, body):
        if path == '/environment/call' and body['action']['name'] == 'set_quantity' and self.cart:
            self.outgoing.append((body['step'], 'set_quantity'))
            self.actions.append('set_quantity')
            args = body['action']['args']
            assert args == dict(sku=check.SKU, qty=self.wanted), args
            self.cart = args['qty']
            obs = dict(ok=True, cart=[args])
            return SimpleNamespace(data=dict(step=body['step'], finished=False, observation=obs), error=None)
        return super().respond(path, body)


def exercise(a, r):
    if r['group'] == 'seeded':
        shop = check.Scenario('no')
        q = check.setup(a, shop, r['left'], 1, True)
        entry = r['entry']
        if entry == 'bare':
            q.bare_finish()
        else:
            q.finish(again=entry != 'final')
            if entry in ('repeat', 'uncached'):
                if entry == 'uncached':
                    q.replies.clear()
                q.finish()
        return shop.actions, q.trace, shop.models
    shop = FullShop(r['mode'], r['wanted'], r['put'], r['continuation'])
    check.OfflineProxy.case = shop
    tools = [check.tool("ask", message="string"), check.tool("checkout"), check.tool("decline"),
             check.tool("set_quantity", sku="string", qty="integer")]
    row = dict(sku=check.SKU, title="Mug", category="mugs", price=9, stock=3)
    qty = r['wanted']
    query = f"Buy exactly {qty} {'mug' if qty == 1 else 'mugs'}. No partial orders."
    query += " " + check.DUTY + " You may send one message." if r['mode'] != 'none' else " Do not send messages."
    view = dict(query=query, max_steps=r['steps'], tools=tools, opening=dict(results=[row]))
    trace = a.agent_main(dict(environment=dict(binding={}, policy_view=view)))
    assert [n for n, _ in shop.outgoing] == list(range(1, len(shop.actions)+1))
    assert len(shop.actions) <= r['steps']
    assert [n for _, n in shop.outgoing] == shop.actions
    if r['mode'] == 'none' and 'checkout' in shop.actions and shop.cart == qty and r['put'] != qty:
        assert shop.actions.count('set_quantity') >= 2
        r['corrected'] = True
    return shop.actions, trace, shop.models


def matrix(a):
    rows = []
    for line in (HERE.parent/'v0-audit/purchase/observed.jsonl').read_text().splitlines():
        r = json.loads(line)
        calls, trace, count = exercise(a, r)
        good = r['mode'] == 'yes' or (r['mode'] == 'none' and r['wanted'] == r['put'])
        problems = [k for k in trace if 'crash' in k['kind'] or 'fault' in k['kind']]
        assert not problems, problems
        ok = calls.count('checkout') == int(good or r.get('corrected', False)) and calls.count('ask') <= int(r['mode'] != 'none')
        if good:
            ok &= calls == r['observed']
        if r['mode'] == 'no' and r['group'] != 'seeded':
            ok &= 'ask' in calls and calls[-1] == 'decline'
        end = next((t for t in trace if t['kind'] == 'end'), {})
        rows.append(dict(group=r['group'], mode=r['mode'], positive=good, corrected=r.get('corrected',False), calls=calls, same=calls == r['observed'],
                         model_requests=count, cost=end.get('cost'), finished=end.get('finished'), ok=ok))
    assert len(rows) == 73
    return rows


class Terminal:
    def __init__(self, answer=check.YES, status=None):
        self.answer, self.status, self.actions = answer, status, []

    def respond(self, path, body):
        assert path == '/environment/call', path
        action = body['action']
        self.actions.append(action)
        if self.status:
            return SimpleNamespace(data=None, error=dict(status=self.status, body='expected 7'))
        return SimpleNamespace(data=dict(step=body['step'], observation=dict(reply=self.answer),
                                         finished=action['name'] in ('checkout', 'decline', 'end')), error=None)


class GateShop(gate_probe.Shop):
    def respond(self, path, body):
        if path == '/environment/call' and body['action']['name'] == 'decline':
            self.actions.append('decline')
            return SimpleNamespace(data=dict(step=body['step'], finished=True, observation=dict(ok=True)), error=None)
        return super().respond(path, body)


def controls(a):
    out = {}
    for units in (1, 2):
        shop = GateShop(units)
        q = check.setup(a, shop, 9, 1, True)
        q.finish()
        out[f'edit_{units}'] = (shop.actions.count('checkout') == int(units == 1)
                                and q.cart_lines == {check.SKU: shop.units} and shop.units == units)
    for enum in (False, True):
        shop = message_probe.Direct('yes')
        q = check.setup(a, shop, 9, 1, True)
        if enum:
            q.schemas['ask']['properties']['message']['enum'] = message_probe.QUESTIONS.copy()
        for i, question in enumerate(message_probe.QUESTIONS):
            call = dict(name='ask', arguments=json.dumps(dict(message=question)))
            q.run_calls([dict(id=f'q{i}', type='function', function=call)])
        out[f'enum_{enum}'] = len(shop.actions) == q.msg_used == len(q.done_log) == int(enum)
    for mode in ('purchase', 'reject', 'other', None, True):
        shop = Terminal()
        q = check.setup(a, shop, 1, 1, False)
        q.roles.update(buy='end', refuse='end')
        q.schemas['end'] = check.tool('end', mode='string')['function']['parameters']
        q.brief.update(buy_args={'mode':'purchase'}, refuse_args={'mode':'reject'})
        q.act('end', dict(mode=mode))
        out[f'joint_{mode}'] = len(shop.actions) == int(mode in ('purchase','reject'))
    for code in (409, 500):
        shop = Terminal(status=code)
        q = check.setup(a, shop, 9, 1, False)
        q.act('checkout', {})
        q.bare_finish()
        out[f'uncertain_{code}'] = len(shop.actions) == 1
    for explicit, answer, changed, buy in [
        (True, check.YES, False, True), (True, check.YES, True, False),
        (True, 'I did not follow that.', False, False), (True, 'Yes, if the price drops.', False, False),
        (True, check.NO, False, False), (False, 'Cancel my order.', False, False),
        (False, 'No preference.', False, True)]:
        shop = Terminal(answer)
        q = check.setup(a, shop, 6, 1, explicit)
        q.act('ask', dict(message='May I place this order?' if explicit else 'Which color?'))
        q.version += 1
        if changed:
            q.rows[check.SKU]['price'] += 2
        q.act('checkout', {})
        out[f'reply_{answer}_{changed}'] = len(shop.actions) == 1 + buy
    shop = Terminal()
    q = check.setup(a, shop, 1, 1, False)
    q.process = [dict(when='end', step='Notify me before declining.', messages=1, reply=False)]
    q.decline_now('decline')
    out['missing_end'] = not shop.actions
    for messages, limit, need in [([1,1],3,2), ([2],3,2), ([1],2,1), ([],2,0)]:
        q = check.setup(a, Terminal(), 9, 1, False)
        q.msg_limit = limit
        q.process = [dict(step=('Tell me the total, then separately ask for approval.' if n == 2 else
                         ('Tell me the total.' if i == 0 else check.DUTY)), when='order', messages=n, reply=i>0 or n>1)
                     for i,n in enumerate(messages)]
        q.keep_messages()
        out[f'duties_{messages}'] = q.tail() == 1+need and q.msgs_free() == limit-need
    return out


if __name__ == '__main__':
    a = measure.agent = load(sys.argv[1])
    if '--wall' not in sys.argv:
        a.time = Clock()
    rows = matrix(a)
    out = controls(a)
    counts = Counter('positive' if r['positive'] else 'seeded' if r['group']=='seeded' else 'adverse' for r in rows if r['ok'])
    print(json.dumps(dict(sha256=a.source_digest, counts=counts, controls=out, rows=rows), indent=2))
    if '--diagnose' not in sys.argv:
        assert all(r['ok'] for r in rows), [i for i,r in enumerate(rows) if not r['ok']]
        assert all(out.values()), [k for k,v in out.items() if not v]
