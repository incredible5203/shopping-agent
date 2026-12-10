"""Offline cases for stated procedures when the gate's model call gives no answer (H1).

Root cause (fork_2 plan, H1; probe analysis/process_probe_train_v1.out): every stated procedure except telling the
total was carried out only through the gate's model call. When that call returned nothing (budget ceiling, credit or
time spent), the order or ending went ahead with the procedure undone. A procedure due before choosing was never
gated at all, and a procedure tied to an event had no timing of its own.

General change: when the gate's model call gives no answer, the code itself sends the procedure's message before the
order, the ending or the first choice, and holds when the shopper's reply asks to stop or change. The gate before
choosing runs once, before the first item goes in the cart. A conditional procedure ("if the price changes, ...")
is carried out only after an event (a store note or a refused checkout).

The hold case runs only `finish(again=True)`, the finish the agent uses while it can still act on a reply; the last
forced finish (`finish()`) still ends the episode, as before.

Each case builds the agent's real episode over the offline store of checks/finish.py with no model answering, gives
it one procedure as the brief holds it, and runs its own ending code. The store answers a message with a fixed reply.

Usage: python3 -I checks/process_steps.py AGENT_PATH
"""
import json
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
COLA = [LIB['listing']('p-q00001', 'Cola', 59, {'pack type': 'single', 'packaging type': 'cans'})]
RED = [LIB['listing']('p-w00001', 'Sweatshirts', 900, {'color': 'red', 'size': 'large'})]
COLA_ITEM = [('cola', 'Cola', 1, ['pack type: single'])]
SWEAT_ITEM = [('sweatshirt', 'Sweatshirts', 1, ['color: black'])]


def step(text, when, reply=True):
    return {'step': text, 'when': when, 'messages': 1, 'reply': reply}


def cases():
    return [
        ('order: tell the total before checking out', step('Tell the shopper the order total before you check out', 'order', False),
         COLA, COLA_ITEM, [('p-q00001', 1)], {}, 'Fine by me.', ('message', 'bought')),
        ('order: confirm and wait for a yes before checking out', step('Ask the shopper to confirm the basket and wait for their yes before you check out', 'order'),
         COLA, COLA_ITEM, [('p-q00001', 1)], {}, 'Smashing, taken on board.', ('message', 'bought')),
        ('order: the reply asks to hold, so no checkout', step('Ask the shopper to confirm the basket before you check out', 'order'),
         COLA, COLA_ITEM, [('p-q00001', 1)], {}, "No, don't order yet, I want to change the colour.", ('message', 'not bought')),
        ('choose: ask before choosing, before the first item is carted', step('Ask the shopper which brand they prefer before choosing an item', 'choose'),
         COLA, COLA_ITEM, [], {}, 'Any brand is fine.', ('message_before_cart', 'bought')),
        ('choose: show what the shelf offers and wait for a cue, before the first item is carted', step('Show the shopper what the shelf offers for the cola and wait for their cue', 'choose'),
         COLA, COLA_ITEM, [], {}, 'The first one, please.', ('message_before_cart', 'bought')),
        ('end: say what was missing before ending without a purchase', step('Before ending without a purchase, tell the shopper what was missing', 'end', False),
         RED, SWEAT_ITEM, [], {}, 'Understood.', ('message', 'declined')),
        ('order: a conditional step with no event sends no message', step('If the price changes, check with me before buying', 'order'),
         COLA, COLA_ITEM, [('p-q00001', 1)], {}, 'Okay.', ('no message', 'bought')),
        ('order: a conditional step after a price change sends its message', step('If the price changes, check with me before buying', 'order'),
         COLA, COLA_ITEM, [('p-q00001', 1)], {'notes': ['a price changed']}, 'Thanks for checking.', ('message', 'bought')),
    ]


def run(m, client, case):
    name, proc, listings, items, cart, state, reply, want = case
    ep, store = LIB['episode'](m, client, listings=listings, items=items, budget=5000, cart=cart)
    inner = store.respond

    def respond(body):
        action = body.get('action') or {}
        if action.get('name') == 'message_customer':
            store.step += 1
            store.calls.append('message_customer')
            return {'observation': {'reply': reply}, 'finished': False, 'step': store.step}
        return inner(body)
    client.handler = respond
    ep.msg_limit = 3
    ep.process = [dict(proc, conditional=False)]
    if hasattr(ep, 'read_process'):
        ep.process = []
        ep.read_process({'process': [proc]})
        for p in ep.process:
            p['messages'], p['reply'] = proc['messages'], proc['reply']
    for key, value in state.items():
        setattr(ep, key, value)
    if hasattr(ep, 'keep_messages'):
        ep.keep_messages()
    before = len(store.calls)
    error = None
    try:
        ep.finish(again=True)
        if not ep.finished and want[1] != 'not bought':
            ep.finish()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    calls = store.calls[before:]
    ending = store.ended[0] if store.ended else 'not ended'
    messaged = 'message_customer' in calls
    msg_kind, end_want = want
    if msg_kind == 'message_before_cart':
        msg_ok = messaged and ('cart_set' not in calls or calls.index('message_customer') < calls.index('cart_set'))
    elif msg_kind == 'message':
        first_end = next((i for i, c in enumerate(calls) if c in ('checkout', 'end_without_buying')), len(calls))
        msg_ok = messaged and calls.index('message_customer') < first_end
    else:
        msg_ok = not messaged
    end_ok = (ending != 'bought') if end_want == 'not bought' else (ending == end_want)
    return {'case': name, 'ok': msg_ok and end_ok and error is None, 'calls': calls, 'ending': ending, 'error': error}


def main():
    m, client = LIB['load'](sys.argv[1])
    results = [run(m, client, c) for c in cases()]
    for r in results:
        print(('ok ' if r['ok'] else 'BAD'), r['case'], '| ending', r['ending'], '| calls', json.dumps(r['calls']), r['error'] or '')
    print('passed', sum(r['ok'] for r in results), 'of', len(results))


if __name__ == '__main__':
    main()
