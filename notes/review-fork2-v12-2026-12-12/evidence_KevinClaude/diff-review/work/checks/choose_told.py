"""Offline case for a requirement the shopper states in reply to the choose-stage procedure (package 2 follow-up).

Root cause (paid run25, R20 replica, cola task `t-6fd2a792df`, `train` v1 passed it in run22): the choose gate sent
the procedure's message ("Tell the shopper what cola the shelf offers") and the reply stated a requirement the
interview had not drawn out ("pack type: single"). Three things then went wrong:
- the reply to the model's cart call said "Fix the cart for it, then check out again", order-stage wording for a
  cart call that had not run, and the model set the requirement aside as a note "that didn't come from you";
- the search for listings stating the new value ran only at the order stage, so the four listings read so far,
  none of which states a pack type, were all the code knew, and the checkout gate could not rule out the single can
  `p-49ac068a9d5b` that states no pack type (the empirical label of that order: needs_not_found);
- the choose gate stayed due, so it ran its model call again and could have spent another of the three messages.

General change: a requirement stated in reply to a gate's message, at the choose or the order stage, is followed by
the search for listings that state it; the reply at the choose stage asks for a choice before anything goes in the
cart; and the choose procedure counts as done once its message has gone out.

The case builds the agent's real episode on the replica's real cola shelf with the four listings run25 read, stubs
the gate's model with run25's two answers (send the message; then the stated requirement), passes the model's cart
call to the agent's own `call_reply`, and then reads a cart holding `p-49ac068a9d5b` with the checkout gate's
reading.

Usage: python3 -I checks/choose_told.py AGENT_PATH CATALOGUE_JSONL_GZ
"""
import gzip
import json
import re
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
READ = ['p-a87949d87c76', 'p-1f717736631e', 'p-137822d008c1', 'p-49ac068a9d5b']
BOUGHT = 'p-49ac068a9d5b'
STEP = {'step': 'Tell the shopper what cola the shelf offers, in all forms', 'when': 'choose', 'messages': 1, 'reply': True}
REPLY = "Please keep pack type locked to single, because that part isn't up for debate."
ROW_KEYS = ('id', 'name', 'aisle_name', 'price', 'stock_ok')


def words(text):
    return {w[:-1] if w.endswith('s') and len(w) > 3 else w for w in re.findall('[a-z0-9]+', str(text).lower())}


class ShelfStore:
    def __init__(self, records):
        self.records = records
        self.cart = {}
        self.step = 0
        self.calls = []
        self.ended = None

    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        self.step += 1
        self.calls.append((name, args))
        done = False
        if name == 'search_items':
            asked = words(args.get('query'))
            hits = [r for r in self.records.values() if asked and asked <= words(json.dumps(r))]
            hits.sort(key=lambda r: r.get('price') or 0)
            seen = {'results': [{k: r.get(k) for k in ROW_KEYS} for r in hits[:10]], 'count': len(hits)}
        elif name == 'open_item':
            seen = self.records.get(args.get('item_id'), {'error': 'no such item'})
        elif name == 'message_customer':
            seen = {'reply': REPLY}
        elif name == 'cart_set':
            self.cart[args['item_id']] = int(args.get('quantity', 1))
            seen = self.cart_state()
        elif name == 'cart_show':
            seen = self.cart_state()
        elif name == 'checkout':
            seen, done, self.ended = {'status': 'ordered', 'order': self.cart_state()}, True, 'bought'
        elif name == 'end_without_buying':
            seen, done, self.ended = {'status': 'ended'}, True, 'declined'
        else:
            seen = {'results': []}
        return {'observation': seen, 'finished': done, 'step': self.step}

    def cart_state(self):
        lines = [{'item_id': i, 'quantity': n, 'price': self.records[i]['price']} for i, n in self.cart.items() if n > 0]
        return {'lines': lines, 'total': sum(l['price'] * l['quantity'] for l in lines)}


def build(m, client, catalogue):
    entries = [json.loads(line) for line in gzip.open(catalogue)]
    records = {e['detail']['id']: e['detail'] for e in entries if e.get('detail') and e['detail'].get('aisle_name') == 'Cola' and e['detail'].get('id')}
    store = ShelfStore(records)
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                               'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing fits.'}, 'pick': 'any',
                'budget_scope': 'total', 'process': []}
    ep.budget = 310
    ep.items = [m.Item('cola', 'Cola', 1, ['dietary: sugar free'])]
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': [{k: records[i].get(k) for k in ROW_KEYS} for i in READ]})
    for i in READ:
        ep.absorb(dict(records[i]))
    ep.msg_limit = 3
    ep.process = [dict(STEP, conditional=False)]
    if hasattr(ep, 'read_process'):
        ep.process = []
        ep.read_process({'process': [STEP]})
        for p in ep.process:
            p['messages'], p['reply'] = STEP['messages'], STEP['reply']
    if hasattr(ep, 'keep_messages'):
        ep.keep_messages()
    answers = {'gate': 0}

    def ask(kind, prompt, models=None, max_tokens=None, started=None):
        if kind != 'gate':
            return None
        answers['gate'] += 1
        if answers['gate'] == 1:
            return {'call': {'tool': 'message_customer', 'args': {'text': 'The shelf currently has 192 cola listings across a range of sizes and pack types.'}},
                    'steps': [{'step': STEP['step'], 'done': False}]}
        if answers['gate'] == 2:
            return {'needs': [{'item': 1, 'need': 'pack type: single'}], 'hold': 'Keep pack type locked to single', 'call': None,
                    'steps': [{'step': STEP['step'], 'done': True}]}
        return {'call': None, 'steps': [{'step': STEP['step'], 'done': True}]}
    ep.ask = ask
    return ep, store, records, answers


def main():
    m, client = LIB['load'](sys.argv[1])
    ep, store, records, answers = build(m, client, sys.argv[2])
    cart_call = {'id': 'c-cart', 'type': 'function', 'function': {'name': 'cart_set', 'arguments': json.dumps({'item_id': BOUGHT, 'quantity': 1})}}
    error, reply = None, ''
    try:
        reply = ep.call_reply([cart_call], 0, cart_call, {})
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    names = [n for n, _ in store.calls]
    after = names[names.index('message_customer') + 1:] if 'message_customer' in names else []
    gate_runs = answers['gate']
    stated = sorted(i for i, r in getattr(ep, 'full', {}).items() if str((r.get('facts') or {}).get('pack type') or r.get('pack type') or '').lower() == 'single') if hasattr(ep, 'full') else []
    second, messages_before = None, names.count('message_customer')
    try:
        if not store.cart:
            ep.set_cart({BOUGHT: 1}, 0)
        second = answers['gate'] > gate_runs or names.count('message_customer') != messages_before
        ruled = ep.ruled_lines(read=True)
    except Exception as exc:
        ruled, error = [], error or f'{type(exc).__name__}: {exc}'[:200]
    results = [
        ('the cart call is held and the reply names the stated requirement', str(reply).startswith('Not run yet') and 'pack type: single' in str(reply), str(reply)[:140]),
        ('the reply asks for a choice, not for a second checkout', 'check out again' not in str(reply), str(reply)[-160:]),
        ('a search for listings stating the requirement follows the message', 'search_items' in after, json.dumps(after)),
        ('listings that state "pack type: single" are read', bool(stated), json.dumps(stated[:6])),
        ('the choose procedure is done: no second gate run, no second message', second is False and not ep.gate_due('choose'), f'gate model calls {answers["gate"]}, messages {names.count("message_customer")}'),
        ('the checkout reading rules out the single can that states no pack type', any(line[0] == BOUGHT and 'pack type' in str(line[-1]) for line in ruled), json.dumps(ruled)),
    ]
    for name, ok, got in results:
        print(('ok ' if ok and error is None else 'BAD'), name, '|', got, error or '')
    print('passed', sum(ok and error is None for _, ok, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
