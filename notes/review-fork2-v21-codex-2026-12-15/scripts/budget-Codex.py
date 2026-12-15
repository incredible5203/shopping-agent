"""Probe v21 B and G on the I9 scripted store. Run from private/oro.

python3 -I -B notes/review-fork2-v21-codex-2026-12-15/scripts/budget-Codex.py [--history]
The optional scan reads only JSON observations from the original feedback roots.
No historical code runs. Every price and cart in the history stress test is synthetic.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

FORK = Path('forks/fork_2')
I = FORK / 'analysis/v21-instruments'
FS = runpy.run_path(str(I / 'fixture_store.py'), run_name='library')
L = FS['LIB']
BLUE, CHEAP = FS['BLUE'], FS['CHEAP']
ITEM = [('cardigan', 'Cardigans', 1, ['color: blue'])]


def agent(version):
    path = FORK / f'agent_v{version}.py'
    assert sha256(path.read_bytes()).hexdigest() == json.loads(path.with_suffix('.json').read_text())['artifact']['sha256']
    return FS['load'](str(path))


def repeat_checkout(ep, client, store, request):
    """Use the agent's real turns loop. Only the model and store replies are scripted."""
    ep.request, ep.no_credit, ep.msg_limit = request, False, 0
    ep.chat = [dict(role='system', content='guide'), dict(role='user', content=request)]

    def post(self, route, body):
        if route == '/environment/call':
            return L['Reply'](store.respond(body))
        msg = dict(role='assistant', content='{}')
        if body.get('tools'):
            call = dict(id='step' + str(ep.loop_calls), type='function', function=dict(name='checkout', arguments='{}'))
            msg = dict(role='assistant', tool_calls=[call])
        reason = 'tool_calls' if 'tool_calls' in msg else 'stop'
        return L['Reply'](dict(choices=[dict(message=msg, finish_reason=reason)], usage=dict(cost=0.0004)))

    client.post_verbose = post
    ep.turns(8, ep.limits.spend_hard)


def case(m, client, *, limit=1200, price=1500, alternative=None, observation=None, retry_steps=None):
    rows = [dict(r, price=price) if r['item_id'] == BLUE else r for r in L['CARDS']]
    if alternative:
        rows.append(L['listing'](CHEAP, 'Cardigans', alternative, {'color': 'blue', 'material': 'cotton'}))
    store = FS['Store'](rows, events=[('budget', limit)], refusal_shape='race', budget_holds=False)
    if observation is not None:
        respond = store.respond

        def adapt(body):
            result = respond(body)
            if 'refusal' in result['observation']:
                result['observation'] = observation
            return result
        store.respond = adapt
    cap = max(2000, price + 500)
    ep = FS['episode'](m, client, store, ITEM, budget=cap, cart=[(BLUE, 1)], steps=(retry_steps or 35) + 1)
    request = f'Buy one blue cardigan for at most {cap} in total.'
    if retry_steps:
        repeat_checkout(ep, client, store, request)
    else:
        FS['force_end'](ep, m, request)
    got = FS['outcome'](ep, store)
    assert got['outcome'] in ('bought', 'declined') and not store.events
    paid = sum(store.listings[k]['price'] * q for k, q in got['bought'].items())
    return dict(ground=next((x['ground'] for x in ep.trace if x['kind'] == 'checkout_refused'), None),
                read=getattr(ep, 'stated_limit', None), holds=sum(x['kind'] == 'line_hold' for x in ep.trace),
                result=got['outcome'], paid=paid, over=paid > limit, calls=store.calls)


def controlled():
    for version in (20, 21):
        m, client = agent(version)
        print(f'v{version}')
        for scope, cap in [('each', 1200), ('total', 2400)]:
            control = FS['codex_case'](m, client, qty=2, held=2, cap=cap, scope=scope, limit=2400)
            print('two units', scope, cap, control['outcome'], control['bought'])
        for label, kwargs in [
            ('cheaper valid', dict(alternative=1000)), ('E5', dict(alternative=1300)),
            ('E6', {}), ('E7', dict(limit=1600, alternative=1000)),
            ('1200 boundary', dict(alternative=1200)), ('below 20% of order', dict(limit=299, alternative=1000)),
            ('loop 2 steps', dict(retry_steps=2)), ('loop 35 steps', dict(retry_steps=35))
        ]:
            print(label, json.dumps(case(m, client, **kwargs)))
    for text in ['My new budget is 1200 in total.', 'My budget is no more than 1200 in total.',
                 'I cannot spend more than 1200 in total.', 'I cannot afford the previous 1500. My new budget is 1200.']:
        obs = {'observation': {'went_through': True}, 'refusal': [text]}
        print(text, json.dumps(case(m, client, alternative=1300, observation=obs)))


# Tool contracts from engine51.py and the v21 role records. Refused declines are excluded.
def is_order(call):
    name, args = call.get('tool_name'), call.get('args') or {}
    return (name in ('OrderItem', 'buyItem', 'buy', 'order_item', 'buy_item', 'checkoutNow', 'CheckoutItem',
                     'buy_selection', 'orderBuy') or
            name == 'TaskWrapUp' and args.get('LookupUsing') == 'commit' or
            name == 'order_end' and args.get('lookup_using') == 'checkout' or
            name == 'WrapUpTask' and args.get('By') == 'order')


def observations(folder):
    counts = Counter()
    for path in sorted((Path('../..') / folder / 'feedback').glob('*/*.json.gz')):
        with gzip.open(path) as f:
            body = json.load(f).get('body') or {}
        for step in body.get('interaction') or []:
            for c in step.get('calls') or []:
                o = c.get('observation')
                if isinstance(o, dict) and 'refusal' in o and is_order(c):
                    counts[json.dumps(o)] += 1
    return counts


def history():
    m, client = agent(21)
    overall = Counter()
    print('Historical wording stress test on v21. Calls weighted by frequency. Synthetic held price 125%, alternative 110% of stated amount, rounded up.')
    print('Control uses a neutral success flag and only the budget sentence. Test uses the complete historical observation.')
    for race, folder, count, down in [
        (51, 'harvest/race51-2026-12-12/raw', 329, 20),
        (52, 'harvest/race52-2026-12-13/raw2', 541, 175),
        (53, 'local-runs/wesley-2026-12-14/race53/raw', 229, 100),
        (54, 'local-runs/wesley-2026-12-15/race54/raw', 359, 102),
    ]:
        texts = (I / f'out/r3_messages{race}.txt').read_text().splitlines()
        labels = {row.split('\t', 2)[2] for row in texts if row.startswith('budget down\t')}
        replies = observations(folder)
        assert sum(replies.values()) == count
        tally = Counter()
        for key, n in sorted(replies.items()):
            o = json.loads(key)
            parts = o['refusal']
            named = [part for part in parts if part in labels]
            if not named:
                continue
            assert len(named) == 1
            amount = int(re.search(r'\d{2,}', named[0]).group())
            prices = dict(limit=amount, price=(5 * amount + 3) // 4, alternative=(11 * amount + 9) // 10)
            control = case(m, client, observation=dict(observation={'went_through': True}, refusal=named), **prices)
            result = case(m, client, observation=o, **prices)
            kind = 'mixed' if len(parts) > 1 else 'single'
            tally['all'] += n
            tally['distinct observations'] += 1
            tally['distinct over'] += int(result['over'])
            tally[kind] += n
            tally['control over'] += n * control['over']
            tally[f"{kind} over"] += n * result['over']
            tally[result['ground']] += n
            if result['over']:
                print(race, n, 'calls', kind, result['ground'], 'amount', amount, 'paid', result['paid'])
        assert tally['all'] == down
        overall.update(tally)
        print(race, dict(sorted(tally.items())), flush=True)
    print('Total', dict(sorted(overall.items())))


def raised_price():
    print('E3 variants. Price rises from 1500 to 1800. Budget 1700. Store honors the new price on readback.')
    for version in (20, 21):
        m, client = agent(version)
        for price in (1000, 1500, 1600):
            rows = L['CARDS'] + [L['listing'](CHEAP, 'Cardigans', price, {'color': 'blue', 'material': 'cotton'})]
            store = FS['Store'](rows, events=[('price', BLUE, 1800)], refusal_shape='race')
            ep = FS['episode'](m, client, store, ITEM, budget=1700, cart=[(BLUE, 1)])
            FS['force_end'](ep, m, 'Buy one blue cardigan for at most 1700 in total.')
            got = FS['outcome'](ep, store)
            assert got['outcome'] == 'bought'
            paid = sum(store.listings[k]['price'] * q for k, q in got['bought'].items())
            print(f'v{version} alternative', price, 'refused_total', getattr(ep, 'refused_total', None),
                  'paid', paid, 'over', paid > 1700, 'calls', store.calls)


controlled()
if '--history' in sys.argv:
    history()
raised_price()
