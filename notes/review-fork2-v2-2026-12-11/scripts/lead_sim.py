"""Throwaway simulation of the interview's question order (next_ask / lead_first / settle) with scripted replies.
Usage: python3 -I lead_sim.py AGENT_PATH FINISH_PY
"""
import runpy
import sys

LIB = runpy.run_path(sys.argv[2], run_name='lib')
m, client = LIB['load'](sys.argv[1])
listing = LIB['listing']
PROPS = ['color', 'material', 'fit', 'pattern', 'closure', 'length', 'style', 'season']
PROPS2 = ['gender', 'size', 'sole', 'width', 'lining', 'heel', 'toe', 'brand']


def build(items, msgs, wide=False):
    listings = []
    for s, (shelf, props) in enumerate(items):
        for n in range(3):
            listings.append(listing(f'p-{s}{n}0000', shelf, 900 + n, {p: f'v{n}' for p in props}))
    its = [(shelf.lower().rstrip('s'), shelf, 1, []) for shelf, _ in items]
    ep, store = LIB['episode'](m, client, listings, its, budget=100000, steps=80)
    ep.msg_limit, ep.msg_used, ep.reserve, ep.held = msgs, 0, 0, 0
    ep.set_lanes({i: list(props) for i, (_, props) in enumerate(items, 1)})
    ep.plan_order = list(range(1, len(items) + 1))
    ep.wide_ok = wide
    asked = []
    original = store.respond

    def respond(body):
        action = body.get('action') or {}
        if action.get('name') == 'message_customer':
            store.step += 1
            return {'observation': {'value': 'reply'}, 'finished': False, 'step': store.step}
        return original(body)
    client.handler = respond
    return ep, asked


def simulate(name, items, msgs, script, wide=False, late=False):
    ep, asked = build(items, msgs, wide)
    turn = [0]

    def hear(batch, models=None, sizes=None):
        q = batch[0][1]
        asked.append(q)
        rule = script(turn[0], q, ep)
        turn[0] += 1
        return rule
    ep.hear = hear
    told = []
    while ep.msgs_free() > 0:
        free = ep.msgs_free()
        got = ep.ask_next(told)
        if not got:
            break
    print(name)
    for q in asked:
        print('    ', q)
    return ep


def none(i, q, ep):
    return {'needs': [], 'free': []}


def answer_lead(i, q, ep):
    # the shopper answers the first property in the question
    head = q.split('What ', 1)[-1].split(' would')[0].split(' or ')[0].split(',')[0].strip()
    head = head.split(' for the ')[0]
    for p in PROPS + PROPS2:
        if head.lower().startswith(p):
            return {'needs': [{'item': 1, 'need': f'{p}: x'}], 'free': []}
    return {'needs': [], 'free': []}


def answer_two(i, q, ep):
    # the shopper answers the first two properties (this turns wide mode on in v1/v2)
    body = q.split('What ', 1)[-1].split(' would')[0]
    parts = [p.strip() for p in body.replace(' or ', ',').split(',') if p.strip()]
    needs = [{'item': 1, 'need': f'{p}: x'} for p in parts[:2]]
    return {'needs': needs, 'free': []}


def pacing_first(i, q, ep):
    return {'crowded': [1], 'needs': [], 'free': []} if i == 0 else {'needs': [], 'free': []}


one = [('Cardigans', PROPS)]
two = [('Cardigans', PROPS), ('Sneakers', PROPS2)]
simulate('A one item, 3 messages, no answers', one, 3, none)
simulate('B one item, 3 messages, lead answered each time', one, 3, answer_lead)
simulate('C one item, 3 messages, wide mode on, no answers', one, 3, none, wide=True)
simulate('D one item, 3 messages, wide mode on, lead answered each time', one, 3, answer_lead, wide=True)
simulate('E one item, 4 messages, first two answered in Q1 (wide turns on)', one, 4, answer_two)
simulate('F two items, 4 messages, no answers', two, 4, none)
simulate('G two items, 6 messages, no answers', two, 6, none)
simulate('H one item, 3 messages, pacing reply to the first', one, 3, pacing_first)
simulate('I one item, 2 messages, no answers', one, 2, none)
simulate('J one item, 1 message, no answers', one, 1, none)
simulate('K one item, 5 messages, only 4 properties', [('Cardigans', PROPS[:4])], 5, none)
