"""H1 probe: what a Sasu-line agent's code does with stated procedures when no model answers.

Builds the agent's real episode over the offline store of checks/finish.py, gives it one stated procedure at a time
(as the brief would hold it in `process`), and runs its own ending code (`finish`, `sound_end`). No model is called
and no network is used, which is the state an episode reaches when its model budget, credit or time is spent. The
probe records the tool calls the store saw, in order, so that one can read whether the procedure was carried out
before the order or the ending. It is a record of behaviour, not a pass/fail check.

Usage: python3 -I process_probe.py AGENT_PATH
"""
import json
import runpy
import sys
from pathlib import Path

CHECKS = Path(__file__).resolve().parents[2] / 'checks'
LIB = runpy.run_path(str(CHECKS / 'finish.py'), run_name='lib')
COLA = [LIB['listing']('p-q00001', 'Cola', 59, {'pack type': 'single', 'packaging type': 'cans'})]
RED = [LIB['listing']('p-w00001', 'Sweatshirts', 900, {'color': 'red', 'size': 'large'})]

CASES = [
    ('order: tell the total before checking out (a total step)',
     {'step': 'Tell the shopper the order total before you check out', 'when': 'order', 'messages': 1, 'reply': False},
     COLA, [('cola', 'Cola', 1, ['pack type: single'])], [('p-q00001', 1)], 'finish'),
    ('order: confirm the basket and wait for a yes before checking out',
     {'step': 'Ask the shopper to confirm the basket and wait for their yes before you check out', 'when': 'order',
      'messages': 1, 'reply': True},
     COLA, [('cola', 'Cola', 1, ['pack type: single'])], [('p-q00001', 1)], 'finish'),
    ('choose: ask which brand the shopper prefers before choosing',
     {'step': 'Ask the shopper which brand they prefer before choosing an item', 'when': 'choose', 'messages': 1,
      'reply': True},
     COLA, [('cola', 'Cola', 1, ['pack type: single'])], [], 'finish'),
    ('end: tell the shopper what was missing before ending without a purchase',
     {'step': 'Before ending without a purchase, tell the shopper what was missing', 'when': 'end', 'messages': 1,
      'reply': False},
     RED, [('sweatshirt', 'Sweatshirts', 1, ['color: black'])], [], 'finish'),
]


def run(m, client, case):
    name, proc, listings, items, cart, act = case
    ep, store = LIB['episode'](m, client, listings=listings, items=items, budget=5000, cart=cart)
    ep.msg_limit = 3
    ep.process = [dict(proc)]
    if hasattr(ep, 'keep_messages'):
        ep.keep_messages()
    before = len(store.calls)
    error = None
    try:
        ep.finish(again=True)
        if not ep.finished:
            ep.finish()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    calls = store.calls[before:]
    messaged = 'message_customer' in calls
    ending = store.ended[0] if store.ended else 'not ended'
    first_end = next((i for i, c in enumerate(calls) if c in ('checkout', 'end_without_buying')), None)
    msg_before_end = messaged and first_end is not None and calls.index('message_customer') < first_end
    gates = [t for t in ep.trace if isinstance(t, dict) and t.get('kind') in ('gate', 'total_told', 'gate_unproven')]
    return {'case': name, 'when': proc['when'], 'ending': ending, 'calls': calls,
            'procedure_message_before_ending': msg_before_end, 'gate_trace': gates[:3], 'error': error}


def main():
    m, client = LIB['load'](sys.argv[1])
    out = [run(m, client, c) for c in CASES]
    ep, _ = LIB['episode'](m, client, listings=COLA, items=[('cola', 'Cola', 1, ['pack type: single'])], budget=5000)
    ep.process = []
    ep.read_process({'process': [{'step': 'If the price changes, check with me before buying', 'when': 'if the price changes',
                                  'messages': 1}]})
    out.append({'case': 'mapping of an event-conditional timing', 'mapped_to': [p['when'] for p in ep.process]})
    for row in out:
        print(json.dumps(row))


if __name__ == '__main__':
    main()
