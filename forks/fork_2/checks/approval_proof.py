"""Decision replays for the gate's proof check (agent_v9 plan, P3; Codex C2's proof matcher).

At the order stage the gate model reports each due step as done or not and cites the record's line numbers as proof.
`unproven_steps` accepts a claim only when a cited line was made after the cart last changed. Codex reported that it
accepts any such line, so a step that must message the shopper (the approval) can be "proved" by a line that is
another step's tool call. Then the gate does not ask again, and the order goes out without the approval.

Cases (one order-stage approval step with one message, one tool step with none):
- the approval claimed with the tool step's line after the cart changed: unproven (v8 accepts it);
- control: the approval claimed with the message line after the cart changed: proven;
- control: the tool step claimed with its own line: proven;
- control: the approval claimed with a message line made before the cart changed: unproven (as in v8).

Usage: python3 -I checks/approval_proof.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
L = LIB['listing']
APPROVE = 'Ask the shopper to approve the basket before placing the order'
SLOT = 'Check the delivery slot with the slot tool before placing the order'


def episode(m, client):
    ep, _ = LIB['episode'](m, client, [L('p-k1', 'Kettles', 2500, {'capacity': '1.7 l'})], [('kettle', 'Kettles', 1, [])], budget=4000)
    steps = [{'step': APPROVE, 'when': 'order', 'messages': 1}, {'step': SLOT, 'when': 'order', 'messages': 0}]
    ep.done_log = ["step 4: message to the shopper 'Shall I order this kettle?' -> reply 'Yes, go ahead.' (cart then: p-k1x1)",
                   "step 9: check_slot {} -> {'slot': 'tomorrow'} (cart then: p-k1x1)",
                   "step 11: message to the shopper 'Shall I order the kettle now?' -> reply 'Yes.' (cart then: p-k1x1)"]
    ep.done_steps = [4, 9, 11]
    ep.cart_at = 6
    return ep, steps


def main():
    m, client = LIB['load'](sys.argv[1])
    cases = [
        ('the approval claimed with the tool step\'s line is unproven', [{'step': APPROVE, 'done': True, 'lines': [2]}], 1),
        ('control: the approval claimed with the later message line is proven', [{'step': APPROVE, 'done': True, 'lines': [3]}], 0),
        ('control: the tool step claimed with its own line is proven', [{'step': SLOT, 'done': True, 'lines': [2]}], 0),
        ('control: the approval claimed with a message made before the cart changed is unproven', [{'step': APPROVE, 'done': True, 'lines': [1]}], 1),
    ]
    passed = 0
    for name, shown, want in cases:
        ep, steps = episode(m, client)
        got = len(ep.unproven_steps({'steps': shown}, 'order', steps))
        ok = got == want
        passed += ok
        print('ok ' if ok else 'BAD', name, '| unproven', got, 'want', want)
    print('passed', passed, 'of', len(cases))


if __name__ == '__main__':
    main()
