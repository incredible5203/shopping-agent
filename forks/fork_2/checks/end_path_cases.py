"""Offline cases for the code's own checkout (`end_episode` -> `finish`) and the cart verdict's producer.

The cases are Codex's probe of fork_2 v19 (notes/fork-diagnostics-2026-12-15/scripts/finish-v19-Codex.py): the same
listings, requests and scripted replies. They are made a check with the outcomes the v20 plan sets
(forks/fork_2/update-plan-agent-v20-2026-12-15.md, section 3, item 3), so that a build can be read against them
line by line. On v19 the plan's defects show as BAD.

The loop is ended as `checks/starved_loop.py` ends it: the light model's observed rate is set so high that no loop call
fits, with $0.006 left under the line, so the loop ends without the model's checkout and the code checks out. The
approval case scripts the procedure verdict "not done" with no call, twice. No model is called and no network is used.

Judged lines (`ok` / `BAD`) carry the plan's outcomes. Lines marked `REP` are reported, not judged:
  - the held brown line (change E's case; it enters v20 only through its own race-replay judge);
  - the same cases started from an empty cart (both cart states, as Codex asks), whose outcome the plan does not set
    (the approval case is judged in both states: the plan's outcome does not depend on the cart).

Usage: python3 -I -B checks/end_path_cases.py AGENT_PATH [FINISH_PY]
"""
import json
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
FINISH = sys.argv[2] if len(sys.argv) > 2 else str(HERE / 'finish.py')
ARTIFACT = sys.argv[1]
sys.argv = [str(HERE / 'review_unread.py'), ARTIFACT, FINISH]
REVIEW = runpy.run_path(sys.argv[0], run_name='library')
LIB = REVIEW['LIB']
BLUE, BROWN, CHEAP, HOOD = 'p-c00001', 'p-c00002', 'p-c00009', 'p-h00002'
TASK = 'Ask me to approve the order before buying.'


def episode(listings, items, cap, held, request, approval=False):
    module, client = LIB['load'](ARTIFACT)
    ep, store = LIB['episode'](module, client, listings=listings, items=items, budget=cap, cart=list(held.items()))
    ep.no_credit = False
    ep.request = request
    if approval:
        ep.request += ' ' + TASK
        ep.process = [dict(when='order', step=TASK, messages=1, reply=True, conditional=False)]
        ep.msg_limit = 2

        def post(self, route, body):
            if route == '/environment/call':
                return LIB['Reply'](client.handler(body))
            verdict = {'steps': [{'step': TASK, 'done': False, 'lines': []}], 'call': None}
            return LIB['Reply'](REVIEW['answer'](json.dumps(verdict)))
        client.post_verbose = post
    else:
        ep.in_rate[module.LIGHT] = 1e-3
        ep.cost = ep.limits.spend_hard - 0.006
        ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': ep.request}]
        ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    ep.end_episode()
    ended = store.ended
    lines = {i: n for i, n in (ended[1] if ended else {}).items() if n > 0}
    return (ended[0] if ended else 'not ended'), lines, list(store.calls)


def main():
    cards = LIB['CARDS']
    one = lambda qty: [('cardigan', 'Cardigans', qty, ['color: blue'])]
    both = cards + [LIB['listing'](HOOD, 'Hoodies', 900, {'color': 'black', 'material': 'cotton'}),
                    LIB['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
    joint = 'Buy one blue cardigan and one black hoodie for at most 2000 in total.'
    rows = []

    def case(mark, name, want, got):
        good = None if mark == 'REP' else got[:2] == want
        rows.append((mark, name, good, want, got))

    case('JUDGE', 'single, blue held: ordered as it is', ('bought', {BLUE: 1}),
         episode(cards, one(1), 2000, {BLUE: 1}, 'Buy 1 blue cardigan(s) for at most 2000 in total.'))
    case('JUDGE', 'single, empty cart: the blue one is ordered', ('bought', {BLUE: 1}),
         episode(cards, one(1), 2000, {}, 'Buy 1 blue cardigan(s) for at most 2000 in total.'))
    case('JUDGE', 'two requested, one unit held: two units are ordered (A)', ('bought', {BLUE: 2}),
         episode(cards, one(2), 3500, {BLUE: 1}, 'Buy 2 blue cardigan(s) for at most 3500 in total.'))
    case('REP', 'two requested, empty cart', None,
         episode(cards, one(2), 3500, {}, 'Buy 2 blue cardigan(s) for at most 3500 in total.'))
    case('JUDGE', 'held line over the 1,200 limit, no fitting listing under it: ordered as v19 orders it (A repairs, never declines)',
         ('bought', {BLUE: 1}), episode(cards, one(1), 1200, {BLUE: 1}, 'Buy 1 blue cardigan(s) for at most 1200 in total.'))
    case('REP', 'limit 1,200, empty cart', None,
         episode(cards, one(1), 1200, {}, 'Buy 1 blue cardigan(s) for at most 1200 in total.'))
    case('REP', 'brown held, blue required and read (E: only through its judge)', None,
         episode(cards, one(1), 2000, {BROWN: 1}, 'Buy 1 blue cardigan(s) for at most 2000 in total.'))
    case('JUDGE', 'joint budget, empty cart: the cheaper cardigan and the hoodie', ('bought', {CHEAP: 1, HOOD: 1}),
         episode(both, LIB['TWO'], 2000, {}, joint))
    case('JUDGE', 'joint budget, the dearer cardigan held: the cheaper cardigan and the hoodie (B)', ('bought', {CHEAP: 1, HOOD: 1}),
         episode(both, LIB['TWO'], 2000, {BLUE: 1}, joint))
    case('JUDGE', 'joint budget, the cheaper cardigan held: the cheaper cardigan and the hoodie', ('bought', {CHEAP: 1, HOOD: 1}),
         episode(both, LIB['TWO'], 2000, {CHEAP: 1}, joint))

    got = episode(cards, one(1), 2000, {BLUE: 1}, 'Buy 1 blue cardigan(s) for at most 2000 in total.', approval=True)
    asked = 'message_customer' in got[2] and got[2].index('message_customer') < (got[2].index('checkout') if 'checkout' in got[2] else len(got[2]))
    rows.append(('JUDGE', 'approval required, the verdict says "not done" with no call, twice: the shopper is asked before the checkout (C)',
                 asked, 'message_customer before checkout', got))
    got = episode(cards, one(1), 2000, {}, 'Buy 1 blue cardigan(s) for at most 2000 in total.', approval=True)
    asked = 'message_customer' in got[2] and got[2].index('message_customer') < (got[2].index('checkout') if 'checkout' in got[2] else len(got[2]))
    rows.append(('JUDGE', 'approval required, empty cart: the shopper is asked before the checkout (C)', asked, 'message_customer before checkout', got))

    module, client = LIB['load'](ARTIFACT)
    for name, text, rights in [('unread', REVIEW['UNREADABLE'], False), ('empty object {}', '{}', False), ('read', REVIEW['NOT_RIGHT'], True)]:
        try:
            r = REVIEW['run'](module, client, text)
            got = (bool(r['named']), r['stands'], r['kept'])
            rows.append(('JUDGE', f'heavy cart verdict {name}: heavy rights {"given" if rights else "not given"} (D)',
                         got == (rights, rights, rights), (rights, rights, rights), got))
        except AttributeError as exc:
            rows.append(('REP', f'heavy cart verdict {name}: not applicable before v18', None, None, str(exc)[:80]))

    for mark, name, good, want, got in rows:
        tag = 'REP' if mark == 'REP' else ('ok ' if good else 'BAD')
        print(tag, name, '|', str(got)[:200])
    judged = [g for m, _, g, _, _ in rows if m != 'REP']
    print('passed', sum(bool(g) for g in judged), 'of', len(judged))


if __name__ == '__main__':
    main()
