"""Offline cases for which reply of a cart review counts as the heavy judge's.

A review of the cart that says "not right" and names a better listing is given two rights when the heavy model
gave it: the named listing, once it is alone in the cart, is kept without a second review, and the review is
shown once more when the same cart comes back. Both rights belong to a heavy verdict only.

The case this file adds: the light pre-check says "not right", the heavy judge is asked, and its reply cannot be
read. The light verdict is then the one in use, and it must not get the heavy verdict's two rights.

Cases:
  1. light "not right", heavy reply unread   -> no listing named for keeping, no review that stands
  2. light "not right", heavy reads the same -> the listing is named and the review stands once (the rule itself)
  3. light "not right", heavy call fails     -> as case 1 (the row of a failed call carries a status)

The models are replaced by scripted replies at the proxy client, so the agent's own `check_cart`, `judged_check`,
`ask_models`, `think` and `account` run and write the rows they write in a real episode. No network.

Not covered: a heavy reply that is an empty JSON object. It is read, so its row is not marked, and `judged_check`
drops it because it is empty. No such reply is among the recorded heavy calls.

Usage: python3 -I checks/review_unread.py AGENT_PATH [FINISH_PY]
FINISH_PY is the helper file `finish.py` of the fork's checks; left out, the file beside this one is used.
"""
import json
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LIB = runpy.run_path(sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).with_name('finish.py')), run_name='lib')
IN_CART, NAMED = 'p-c00001', 'p-c00002'
NOT_RIGHT = json.dumps({'ok': False, 'problems': [f'{IN_CART} is brown; the request asks for blue'], 'about': ['color: blue'], 'better': [NAMED]})
RIGHT = json.dumps({'ok': True, 'problems': [], 'about': [], 'better': []})
UNREADABLE = 'The cart looks wrong to me but I cannot give the answer in the form asked for.'
FAILS = None


def answer(text):
    return {'choices': [{'message': {'role': 'assistant', 'content': text}, 'finish_reason': 'stop'}],
            'usage': {'prompt_tokens': 1200, 'completion_tokens': 80, 'cost': 0.0004}}


def run(m, client, heavy_says):
    listings = [LIB['listing'](IN_CART, 'Cardigans', 1500, {'color': 'brown', 'material': 'wool'}),
                LIB['listing'](NAMED, 'Cardigans', 1600, {'color': 'blue', 'material': 'wool'})]
    ep, store = LIB['episode'](m, client, listings=listings, items=[('cardigan', 'Cardigans', 1, ['color: blue'])], budget=3000, cart=[(IN_CART, 1)])
    ep.no_credit = False
    script = {m.LIGHT: [NOT_RIGHT, RIGHT, RIGHT], m.HEAVY: [heavy_says]}
    sent = []

    def post(self, route, body):
        if route == '/environment/call':
            return LIB['Reply'](client.handler(body))
        model = body.get('model')
        sent.append(model)
        text = script[model].pop(0) if script.get(model) else FAILS
        if text is None:
            return LIB['Reply'](None, {'status': 503, 'body': 'offline case: the provider fails'})
        return LIB['Reply'](answer(text))
    client.post_verbose = post
    first = ep.check_cart()
    heavy_rows = [r for r in ep.model_rows if r.get('call') == 'check.judges' and r.get('model') == m.HEAVY]
    named, stands = set(ep.review_named[1]), bool(ep.review_stands)
    again = ep.check_cart()
    stood = sum(1 for e in ep.trace if e.get('kind') == 'review_stands')
    before = len(sent)
    cart = ep.roles['cart']
    for args in ep.cart_calls({NAMED: 1}, [IN_CART]):
        ep.note_cart(cart, args, ep.act(cart, args).get('observation'))
    alone = ep.cart_ids() == [NAMED]
    ep.check_cart()
    kept = any(e.get('kind') == 'named_cart_kept' for e in ep.trace)
    shown = [(r.get('call'), str(r.get('model')).split('/')[-1], 'unread' if r.get('unread') else f"status {r['status']}" if 'status' in r else 'read') for r in heavy_rows]
    return {'first': first, 'heavy_rows': heavy_rows, 'shown': shown, 'named': named, 'stands': stands, 'again': again, 'stood': stood, 'alone': alone,
            'kept': kept, 'judged_again': len(sent) > before, 'sent': [s.split('/')[-1] for s in sent]}


def main():
    m, client = LIB['load'](sys.argv[1])
    results = []

    got = run(m, client, UNREADABLE)
    reached = got['first'].startswith('A careful review') and len(got['heavy_rows']) == 1 and bool(got['heavy_rows'][0].get('unread')) and 'status' not in got['heavy_rows'][0]
    results.append(('unread heavy reply: the case is reached (light verdict in use, heavy row marked unread)', reached, (got['first'][:60], got['shown'])))
    results.append(('unread heavy reply: no listing is named for keeping and no review stands', not got['named'] and not got['stands'], (sorted(got['named']), got['stands'])))
    results.append(('unread heavy reply: the same cart is not answered with a standing review', got['stood'] == 0 and got['again'] == '', (got['stood'], got['again'][:60])))
    results.append(('unread heavy reply: the listing the light verdict named is judged when it is alone in the cart', got['alone'] and got['judged_again'] and not got['kept'], (got['alone'], got['kept'], got['sent'])))

    got = run(m, client, NOT_RIGHT)
    read = len(got['heavy_rows']) == 1 and 'unread' not in got['heavy_rows'][0] and 'status' not in got['heavy_rows'][0]
    results.append(('read heavy reply: the listing is named and the review stands', read and got['named'] == {NAMED} and got['stands'], (sorted(got['named']), got['stands'], got['shown'])))
    results.append(('read heavy reply: the same cart is answered once with the standing review', got['stood'] == 1 and got['again'].startswith('This cart was reviewed'), (got['stood'], got['again'][:60])))
    results.append(('read heavy reply: the named listing alone in the cart is kept without a second review', got['alone'] and got['kept'] and not got['judged_again'], (got['alone'], got['kept'], got['sent'])))

    got = run(m, client, FAILS)
    failed = bool(got['heavy_rows']) and all('status' in r for r in got['heavy_rows'])
    results.append(('failed heavy call: no listing is named for keeping and no review stands', failed and not got['named'] and not got['stands'] and not got['kept'],
                    (sorted(got['named']), got['stands'], got['kept'], len(got['heavy_rows']))))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:220])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
