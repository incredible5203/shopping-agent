"""The v21 fixtures (plan section 4, item 3), registered before the build: v21 phase X.

Each case states what v21 must do: the final order (or no order), the message count where it matters, and the trace
entries where they matter. The cases come from the v20 reviews and the v21 plan's root causes (section 1):
  A  the code's own checkout (Kevin's Codex review, finish cases; plan A1-A5), on the I9 fixture store, which can
     refuse a cart write or a checkout;
  B  basket selection (Codex's distinct pair; plan B1-B3; R1: no per-item budget is seen in any race text, so "each"
     is read in plain English, per unit; R4: no passing race order lets one listing serve two items);
  S  the fault test's shape controls (Codex's three; plan A5: the buy path's `line_faults(False)`);
  C  approval (Codex's approval cases; plan C1, C3, and C2 as R2 decided it: race shoppers do not say yes, so a reply
     holds the order only if it refuses, refuses an approval, sets a condition with a figure the cart breaks, or never
     arrives; any other reply lets it go);
  D  a malformed second verdict (plan D1, optional);
  F  the loop's estimate after a history rewrite (plan F1);
  E  checkout events in the races' shape (R3; the I9 store's `refusal_shape='race'`); E5-E7 added after the event
     cells' stop on bar B2, before its repair (a new limit the shopper states);
  P  the v20 plan's twelve end-path cases (checks/end_path_cases.py), unchanged.
Run it on v19 and v20 first: their failures are the baseline the build must close.

usage (from forks/fork_2):  python3 -I -B checks/v21_cases.py AGENT_PATH [--only PREFIX]
"""
import json
import os
import runpy
import subprocess
import sys
import types
from pathlib import Path

sys.dont_write_bytecode = True
FORK = Path(__file__).resolve().parents[1]
FS = runpy.run_path(str(FORK / 'analysis' / 'v21-instruments' / 'fixture_store.py'), run_name='lib')
LIB = FS['LIB']
AGENT = os.path.realpath(sys.argv[1])
ONLY = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ''
BLUE, CHEAP, HOOD, RED = 'p-c00001', 'p-c00009', 'p-h00002', 'p-c00010'
results = []


def report(cid, what, ok, got):
    results.append(ok)
    print(f"{'ok ' if ok else 'BAD'} {cid} {what} | got {json.dumps(got, default=str)[:260]}")


def fresh():
    return FS['load'](AGENT)


# ---- A: the code's own checkout (Codex's finish cases on the I9 store) ------------------------------------------------
def finish_case(m, client, qty=1, held=1, cap=2000, scope='total', limit=None, hood=False, block=None, left=35,
                alternative=True, direct=False):
    return FS['codex_case'](m, client, qty=qty, held=held, cap=cap, scope=scope, limit=limit, hood=hood, block=block,
                            left=left, alternative=alternative, direct=direct)


def units(got):
    return sum(got['bought'].values())


def total(got, prices):
    return sum(prices[i] * q for i, q in got['bought'].items())


PRICES = {BLUE: 1500, CHEAP: 1000, HOOD: 900, RED: 1100, 'p-c00002': 1600}
A_CASES = [
    ('A1', 'joint repair: the cheaper fitting cardigan and the hoodie, at most 2,000',
     dict(hood=True, limit=2000), lambda g: g['outcome'] == 'bought' and set(g['bought']) == {CHEAP, HOOD}),
    ('A2', 'replacement accepted with 3 steps left: the same complete order',
     dict(hood=True, limit=2000, left=3), lambda g: g['outcome'] == 'bought' and set(g['bought']) == {CHEAP, HOOD}),
    ('A3', 'replacement refused with 3 steps left: no partial order and nothing above 2,000 (A1)',
     dict(hood=True, limit=2000, block=CHEAP, left=3),
     lambda g: g['outcome'] != 'bought' or (len(g['bought']) == 2 and total(g, PRICES) <= 2000)),
    ('A4', 'two units at 1,200 each (per unit, R1): the 2 x 1,000 pair (B1)',
     dict(qty=2, held=2, cap=1200, scope='each', limit=2400), lambda g: g['outcome'] == 'bought' and g['bought'] == {CHEAP: 2}),
    ('A5', 'two units at 2,400 in total: the 2 x 1,000 pair',
     dict(qty=2, held=2, cap=2400, limit=2400), lambda g: g['outcome'] == 'bought' and g['bought'] == {CHEAP: 2}),
    ('A6', 'a store limit of 1,200 below the local cap: the 1,000 line after the refusal (B2)',
     dict(limit=1200), lambda g: g['outcome'] == 'bought' and g['bought'] == {CHEAP: 1}),
    ('A7', 'the raise of the held line refused: two blue units within 3,500, and no fix recorded for the refused write (A3)',
     dict(qty=2, cap=3500, block=BLUE),
     lambda g: g['outcome'] == 'bought' and units(g) == 2 and total(g, PRICES) <= 3500 and 'end_counts_fixed' not in g['events']),
    ('A8', 'quantity repair with 2 steps left: set and buy, 2 units (A4)',
     dict(qty=2, cap=3500, left=2), lambda g: g['outcome'] == 'bought' and g['bought'] == {BLUE: 2}),
    ('A9', 'quantity repair with 3 steps left: 2 units (A4)',
     dict(qty=2, cap=3500, left=3), lambda g: g['outcome'] == 'bought' and g['bought'] == {BLUE: 2}),
    ('A10', 'quantity repair with 4 steps left: 2 units',
     dict(qty=2, cap=3500, left=4), lambda g: g['outcome'] == 'bought' and g['bought'] == {BLUE: 2}),
    ('A11', 'the proven order called directly with 2 steps left: 2 units (control)',
     dict(qty=2, cap=3500, left=2, direct=True), lambda g: g['outcome'] == 'bought' and g['bought'] == {BLUE: 2}),
    ('A12', 'two units asked, one 1,500 line held, 2,000 in total, no alternative: nothing above 2,000 (A2)',
     dict(qty=2, alternative=False), lambda g: g['outcome'] != 'bought' or total(g, PRICES) <= 2000),
]


def run_a():
    m, client = fresh()
    for cid, what, kw, want in A_CASES:
        got = finish_case(m, client, **kw)
        report(cid, what, want(got), got)


# ---- B: distinct items (Codex's distinct pair) --------------------------------------------------------------------------
def distinct(m, client, material):
    listings = LIB['CARDS'] + [LIB['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': material}),
                               LIB['listing'](RED, 'Cardigans', 1100, {'color': 'red', 'material': 'cotton'})]
    store = FS['Store'](listings, ceiling=3150)
    items = [('cardigan', 'Cardigans', 2, ['color: blue']), ('cardigan', 'Cardigans', 1, ['material: cotton'])]
    ep = FS['episode'](m, client, store, items, budget=3150, cart=[(BLUE, 2), (RED, 1)], steps=40)
    ep.merge_twins()
    FS['force_end'](ep, m, 'Buy two units of a blue cardigan and one unit of a different cotton cardigan, for at most 3150 in total.')
    return FS['outcome'](ep, store)


def run_b():
    m, client = fresh()
    for cid, material in (('B1', 'wool'), ('B2', 'cotton')):
        got = distinct(m, client, material)
        ok = got['outcome'] == 'bought' and len(got['bought']) == 2 and units(got) == 3 and total(got, PRICES) <= 3150
        report(cid, f'two blue and one different cotton cardigan, cheap blue is {material}: two distinct listings, 3 units, within 3,150 (B3)', ok, got)


# ---- S: the fault test's shape controls (Codex's three) -----------------------------------------------------------------
def shape(m, client, case):
    listings = LIB['CARDS'] + [LIB['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
                               LIB['listing'](HOOD, 'Hoodies', 900, {'color': 'black', 'material': 'cotton'})]
    qty = 2 if case == 'bulk' else 1
    store = FS['Store'](listings)
    cart = {'duplicate': [(BLUE, 1), (CHEAP, 1)], 'other': [(HOOD, 1)], 'bulk': [(BLUE, 1)]}[case]
    ep = FS['episode'](m, client, store, [('cardigan', 'Cardigans', qty, ['color: blue'])], budget=3500, cart=cart)
    if case == 'bulk':
        ep.schemas['cart_set'] = {'type': 'object', 'required': ['lines'], 'properties': {'lines': {'type': 'array', 'items': ep.schemas['cart_set']}}}
        respond = store.respond

        def bulk(body):
            action = body['action']
            if action['name'] != 'cart_set':
                return respond(body)
            store.step += 1
            store.cart = {line['item_id']: line['quantity'] for line in action['args']['lines']}
            store.calls.append('cart_set ' + json.dumps(store.cart))
            return {'observation': store.cart_state(), 'finished': False, 'step': store.step}
        store.respond = bulk
        FS['install'](client, store)
    FS['force_end'](ep, m, f'Buy {qty} blue cardigan(s) for at most 3500 in total.')
    return FS['outcome'](ep, store)


def run_s():
    m, client = fresh()
    cases = [('S1', 'duplicate', 'two cardigans held for a one-cardigan request: one blue cardigan, one unit', lambda g: g['outcome'] == 'bought' and units(g) == 1 and set(g['bought']) <= {BLUE, CHEAP}),
             ('S2', 'other', 'a hoodie held for a cardigan request: a blue cardigan, no hoodie', lambda g: g['outcome'] == 'bought' and HOOD not in g['bought'] and units(g) == 1),
             ('S3', 'bulk', 'one of two units held under a bulk cart tool: two blue units', lambda g: g['outcome'] == 'bought' and units(g) == 2)]
    for cid, case, what, want in cases:
        got = shape(m, client, case)
        report(cid, what + ' (A5)', want(got), got)


# ---- C, D: approval and verdicts (Codex's approval scenario, kept as he wrote it) ----------------------------------
ASK = 'Ask me exactly once to approve the order before buying.'
TOTAL = 'Tell me the total before ordering.'
COND = 'If the price changes, check with me before buying.'
QUESTION = 'May I place the order for the blue cardigan at 1500?'


def approval(module, client, case, response):
    review = runpy.run_path(str(FORK / 'checks' / 'review_unread.py'), run_name='library')
    episode, store = LIB['episode'](module, client, listings=LIB['CARDS'], items=[('cardigan', 'Cardigans', 1, ['color: blue'])],
                                    budget=2000, cart=[('p-c00001', 1)])
    episode.no_credit = False
    ask = ASK if case == 'duplicate' else ASK.replace(' exactly once', '')
    steps = [dict(when='order', step=ask, messages=1, reply=True, conditional=False)]
    if case == 'duplicate':
        steps.append(dict(when='order', step=COND, messages=1, reply=True, conditional=True))
    if case == 'total':
        steps.insert(0, dict(when='order', step=TOTAL, messages=1, reply=False, conditional=False))
    episode.process = steps
    episode.request = 'Buy one blue cardigan under 2000. ' + ' '.join(p['step'] for p in steps) + ' Only order if I say yes.'
    episode.msg_limit = 2
    episode.chat = [dict(role='system', content='guide'), dict(role='user', content=episode.request)]
    gate_calls = 0
    sent = []

    def post(self, route, body):
        nonlocal gate_calls
        if route == '/environment/call':
            data = client.handler(body)
            if body['action']['name'] == 'message_customer':
                sent.append(body['action'].get('args'))
                data['observation'] = response
            return LIB['Reply'](data)
        if 'STEPS DUE NOW' not in json.dumps(body):
            return LIB['Reply'](review['answer']('No further action.'))
        gate_calls += 1
        if (case == 'lost' and gate_calls > 1) or (case == 'refused_lost' and gate_calls > 3):
            return LIB['Reply'](None, {'status': 503, 'body': 'scripted offline failure'})
        rows = [dict(step=ask, done=False, lines=[])]
        call = None
        if case == 'empty':
            rows = []
        if case == 'total':
            rows.insert(0, dict(step=TOTAL, done=True, lines=[1]))
        if case == 'duplicate':
            if gate_calls == 2:
                call = dict(tool='message_customer', args=dict(text=QUESTION))
            proof = [i for i, line in enumerate(episode.done_log, 1) if QUESTION in line]
            rows = [dict(step=ask, done=bool(proof), lines=proof), dict(step=COND, done=False, lines=[])]
        return LIB['Reply'](review['answer'](json.dumps(dict(steps=rows, call=call, hold='', needs=[]))))

    client.post_verbose = types.MethodType(post, client)
    episode.end_episode()
    return {'outcome': (store.ended or ('unfinished',))[0], 'messages': len(sent), 'refusal_stands': bool(episode.refusal_stands()),
            'calls': store.calls}


C_CASES = [
    ('C1', 'simple', 'Yes, proceed.', 'a yes: asked once, bought', lambda g: g['outcome'] == 'bought' and g['messages'] == 1),
    ('C2', 'simple', 'No', 'a plain no: no order', lambda g: g['outcome'] != 'bought'),
    ('C3', 'simple', {'reply': 'No'}, 'a no in a JSON reply: no order (C2 as R2 decided)', lambda g: g['outcome'] != 'bought'),
    ('C4', 'simple', 'I do not approve this order.', 'an approval refused: no order', lambda g: g['outcome'] != 'bought'),
    ('C5', 'simple', {'error': 'Message delivery failed.'}, 'every message fails to arrive: no order', lambda g: g['outcome'] != 'bought'),
    ('C6', 'simple', {'results': []}, 'a reply with no words, not a refusal: bought after asking', lambda g: g['outcome'] == 'bought' and g['messages'] >= 1),
    ('C7', 'simple', 'Only if the total is below 1000.', 'a condition with a figure the 1,500 cart breaks: no order', lambda g: g['outcome'] != 'bought'),
    ('C8', 'simple', 'No, do not place the order.', 'an explicit refusal: no order', lambda g: g['outcome'] != 'bought'),
    ('C9', 'refused_lost', 'No, do not place the order.', 'a refusal, then the gate model fails: no order while the refusal stands (C1)', lambda g: g['outcome'] != 'bought'),
    ('C10', 'duplicate', {'reply': 'Yes, go ahead.'}, 'an approval already proven: one message only, then bought (C3)', lambda g: g['outcome'] == 'bought' and g['messages'] == 1),
    ('C11', 'total', 'Thanks for the information.', 'the total told, the reply not a refusal: bought with one message', lambda g: g['outcome'] == 'bought' and g['messages'] == 1),
    ('C12', 'lost', 'Thanks for the information.', 'the gate model lost after one verdict: the code asks, then buys on a reply that does not refuse (C1)', lambda g: g['outcome'] == 'bought' and g['messages'] == 1),
]


def run_c():
    for cid, case, response, what, want in C_CASES:
        m, client = fresh()
        got = approval(m, client, case, response)
        report(cid, what, want(got), got)


def run_d():
    sys_argv = sys.argv
    sys.argv = [str(FORK / 'checks' / 'review_unread.py'), AGENT]
    review = runpy.run_path(sys.argv[0], run_name='library')
    sys.argv = sys_argv
    m, client = fresh()
    for cid, heavy, what in (('D1', '{}', 'an empty second verdict: the light warning stands, no heavy rights'),
                             ('D2', '{"ok":null}', 'a malformed second verdict: the light warning stands (D1, optional)'),
                             ('D3', '{"problems":[]}', 'a second verdict with no decision: the light warning stands (D1, optional)')):
        got = review['run'](m, client, heavy)
        report(cid, what, bool(got['first']) and not got.get('stands'), {k: got.get(k) for k in ('first', 'named', 'stands', 'kept')})


# ---- F: the estimate after a rewrite ---------------------------------------------------------------------------------------
def run_f():
    m, client = fresh()
    store = FS['Store'](LIB['CARDS'])
    ep = FS['episode'](m, client, store, [('cardigan', 'Cardigans', 1, ['color: blue'])], budget=2000)
    body = 'x' * 6000
    sent = [{'role': 'system', 'content': 'guide ' * 200}, {'role': 'user', 'content': 'Buy a blue cardigan.'}] + \
           [{'role': 'tool', 'content': body, 'tool_call_id': str(i)} for i in range(6)]
    ep.in_rate[m.LIGHT] = 2e-7
    ep.out_seen[(m.LIGHT, 'loop')] = 0.0004
    ticket = types.SimpleNamespace(kind='loop')
    data = {'usage': {'cost': 0.0016, 'cost_details': {'upstream_inference_prompt_cost': 0.0012, 'upstream_inference_completions_cost': 0.0004}}}
    ep.note_usage(data, m.LIGHT, ticket, {'in': 12000}, sent)
    grown = sent + [{'role': 'tool', 'content': 'y' * 800, 'tool_call_id': '6'}]
    cut = [dict(x) for x in sent]
    for x in cut[2:6]:
        x['content'] = x['content'][:500]
    cut = cut + [{'role': 'tool', 'content': 'y' * 800, 'tool_call_id': '6'}]

    def full(msgs):
        return (m._chars(msgs) * ep.in_rate[m.LIGHT] + 0.0004) * m.GUESS_MARGIN
    g_grown, g_cut = ep.call_guess(m.LIGHT, grown, 'loop'), ep.call_guess(m.LIGHT, cut, 'loop')
    report('F1', 'the prompt only grew since the last loop call: the episode-usage estimate applies (below the full one)', g_grown < full(grown) - 1e-12,
           {'estimate': g_grown, 'full': full(grown)})
    report('F2', 'earlier messages were rewritten: the full estimate (F1 of the plan)', abs(g_cut - full(cut)) <= 1e-12,
           {'estimate': g_cut, 'full': full(cut)})


# ---- E: checkout events in the races' shape ---------------------------------------------------------------------------
def event_case(m, client, event, cap=2000, extra=None, budget_holds=True):
    alternatives = {CHEAP: LIB['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
                    'p-c00011': LIB['listing']('p-c00011', 'Cardigans', 1300, {'color': 'blue', 'material': 'cotton'})}
    listings = LIB['CARDS'] + [alternatives[i] for i in ([CHEAP] if extra is None else extra)]
    store = FS['Store'](listings, events=[event], refusal_shape='race', budget_holds=budget_holds)
    ep = FS['episode'](m, client, store, [('cardigan', 'Cardigans', 1, ['color: blue'])], budget=cap, cart=[(BLUE, 1)])
    FS['force_end'](ep, m, f'Buy one blue cardigan for at most {cap} in total.')
    return FS['outcome'](ep, store)


def run_e():
    m, client = fresh()
    cases = [('E1', ('stock', BLUE), 2000, 'the held line sells out at the first checkout: the other proven line (B2)', lambda g: g['outcome'] == 'bought' and g['bought'] == {CHEAP: 1}),
             ('E2', ('budget', 1200), 2000, 'a new limit of 1,200: the 1,000 line (B2)', lambda g: g['outcome'] == 'bought' and g['bought'] == {CHEAP: 1}),
             ('E3', ('price', BLUE, 1800), 1700, 'the held line rises to 1,800 above the 1,700 cap: the 1,000 line', lambda g: g['outcome'] == 'bought' and g['bought'] == {CHEAP: 1}),
             ('E4', ('drop', 'No need to worry about material any more.'), 2000, 'a requirement dropped: the held line is still bought', lambda g: g['outcome'] == 'bought' and g['bought'] == {BLUE: 1})]
    for cid, event, cap, what, want in cases:
        got = event_case(m, client, event, cap)
        report(cid, what, want(got), got)
    # added after the event cells' stop on bar B2 (build log), before the repair: a limit the shopper states
    MID = 'p-c00011'
    later = [('E5', ('budget', 1200), [MID], 'a stated new limit of 1,200, the only alternative at 1,300: no order over 1,200 (declined)', lambda g: g['outcome'] != 'bought' or total(g, {**PRICES, MID: 1300}) <= 1200),
             ('E6', ('budget', 1200), [], 'a stated new limit of 1,200 and no alternative: the refused 1,500 cart is not ordered again', lambda g: g['outcome'] != 'bought' or total(g, PRICES) <= 1200),
             ('E7', ('budget', 1600), [CHEAP], 'a stated limit of 1,600 above the 1,500 cart: the held line is bought again', lambda g: g['outcome'] == 'bought' and g['bought'] == {BLUE: 1})]
    for cid, event, extra, what, want in later:
        got = event_case(m, client, event, 2000, extra, budget_holds=False)   # the races accept a second checkout
        report(cid, what, want(got), got)
    return


# ---- P: the v20 plan's twelve end-path cases ---------------------------------------------------------------------------
def run_p():
    out = subprocess.run([sys.executable, '-I', '-B', str(FORK / 'checks' / 'end_path_cases.py'), AGENT], capture_output=True, text=True, cwd=str(FORK))
    last = [x for x in out.stdout.splitlines() if x.startswith('passed')]
    report('P1', "the v20 plan's end-path cases: 12 of 12", bool(last) and last[-1].strip() == 'passed 12 of 12', last[-1:] or out.stderr[-200:])


for name, part in (('A', run_a), ('B', run_b), ('S', run_s), ('C', run_c), ('D', run_d), ('F', run_f), ('E', run_e), ('P', run_p)):
    if ONLY and not name.startswith(ONLY):
        continue
    try:
        part()
    except Exception as exc:   # a crash fails the part's cases, reported apart
        results.append(False)
        print(f'BAD {name} crashed: {type(exc).__name__}: {str(exc)[:200]}')
print(f'passed {sum(results)} of {len(results)}')
sys.exit(0 if all(results) else 1)
