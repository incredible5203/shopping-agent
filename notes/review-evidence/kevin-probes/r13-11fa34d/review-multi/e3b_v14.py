"""E3: fresh message-tool description paraphrases (not in r12 tests), approval task end to end."""
from common import *
Q = 'Buy one widget within 100 credits. Ask for my approval before buying.'
DESCS = ['This tool sends a message to the shopper.', 'Communicate with the shopper and get a reply.', 'Allows the agent to message the shopper.',
         'Contact the buyer with a question.', 'Talk to the customer.', 'Reach out to the shopper for clarification.',
         'Ask the user a clarifying question; returns their answer.', 'Message tool: send text to the shopper.',
         'You can use this to send the shopper a message.', 'Chat with the shopper.', 'Sends text to the user and returns the reply.',
         'Shopper messaging: deliver a short note and receive a reply.', 'Send a note to the buyer.', 'Write to the shopper.',
         'Query the shopper (costs one step).', 'Use this to ask the shopper something.']
def c():
    return h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': 'within 100 credits'}, duties=[h.approval_duty('Ask for my approval before buying')])
tally = {}
for desc in DESCS:
    for name, target in [('M0v14', OLD/'m0v14/agent.py')]:
        tools = h.plain_tools(); tools[2]['function']['description'] = desc
        w = h.World([h.product('a', 'Widget A', 30)], Q, tools=tools)
        r = run(target, w, c())
        ok = bool(w.purchases)
        tally.setdefault(name, []).append(ok)
        print(f'{name:6s} buy={ok!s:5s} env={len(w.calls)} msgs={len(w.messages)} stop={stops(r)[-1:]} | {desc}', flush=True)
for k, v in tally.items(): print('TALLY', k, sum(v), '/', len(v))
