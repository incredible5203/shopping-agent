"""The builder's own cases for v19's two repairs, beyond the brief's two checks (offline, no model, no network).

Written by Anthony's builder session for its self-review of the v19 build. The brief's checks
(`checks/starved_loop.py`, `checks/review_unread.py`) hold the main path of each repair; these cases hold the edges
of the code as written, and the rules around it that must stay as v18 has them.

Repair F (`Runtime.think`, `Runtime.start_counts`, `Loom.turns`):
  F1  the light model refused by the guard, the spare one fits and answers -> the reply is returned; no state
  F2  every model of the loop's call refused -> None; the state is set; one `starved` entry with cost and steps left
  F3  the same again -> still one `starved` entry; the state stays set
  F4  after the state, a loop call that fits is sent and answered -> the state does not block a call
  F5  the call count spent (early return above the guard) -> None; no state
  F6  too little time left (early return above the guard) -> None; no state; `late_call_skipped`
  F7  another kind that asks the loop's two models (`note`), both refused -> None; no state
  F8  a one-model call as `ask_models` makes it (`check`, [LIGHT]), refused -> None; no state
  F9  the finish turned back by the store: the loop is entered once more, its call is refused once more and the loop
      leaves at once; the episode then orders; no wait of a second or more (the store's own pacing gap is not a
      wait of the loop); one `starved` entry
Repair E (`CartCheck.check_cart`):
  E1  a check of a lead (no light pre-check): heavy reply unread, then the light one read and "not right" with a
      better listing -> no listing named for keeping (v18 gives the same: the last answered row is the light one)
  E2  light pre-check unread, heavy reply read and "not right" -> the listing is named and the review stands (an
      unread light row must not take away the heavy verdict's rights)

After the cases it reports, without judging, how the brief's bar 8 (`scripts/run_lines.py`) reads case F9's trace.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v19-build/selfcheck_v19.py AGENT_PATH
"""
import ast
import json
import runpy
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
FORK = Path(__file__).resolve().parents[2]
LIB = runpy.run_path(str(FORK / 'checks' / 'finish.py'), run_name='lib')
NEED = 'pack type: single can or single bottle'
IN_CART, NAMED = 'p-c00001', 'p-c00002'
NOT_RIGHT = json.dumps({'ok': False, 'problems': [f'{IN_CART} is brown; the request asks for blue'], 'about': ['color: blue'], 'better': [NAMED]})
UNREADABLE = 'The cart looks wrong to me but I cannot give the answer in the form asked for.'
LOOP_SAYS = 'I will look at the next listing.'
LONG = 'the request and what the store showed first, at length. ' * 60
TRACES = {}


def answer(text):
    return {'choices': [{'message': {'role': 'assistant', 'content': text}, 'finish_reason': 'stop'}],
            'usage': {'prompt_tokens': 1200, 'completion_tokens': 80, 'cost': 0.0004}}


def scripted(m, client, script):
    sent = []

    def post(self, route, body):
        if route == '/environment/call':
            return LIB['Reply'](client.handler(body))
        model = body.get('model')
        sent.append(str(model).split('/')[-1])
        text = script[model].pop(0) if script.get(model) else None
        if text is None:
            return LIB['Reply'](None, {'status': 503, 'body': 'offline case: the provider fails'})
        return LIB['Reply'](answer(text))
    client.post_verbose = post
    return sent


def sleeps_of(m, ep):
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        ep.started -= seconds
    m.time.sleep = sleep
    return slept


def cola_episode(m, client, cart=(('p-q00001', 1),), items=None, refuse_first=False, extra=(), budget=5000):
    cola = LIB['listing']('p-q00001', 'Cola', 59, {'pack type': 'single can', 'packaging type': 'cans'})
    ep, store = LIB['episode'](m, client, listings=[cola, *extra], items=items or [('cola', 'Cola', 1, [NEED])], budget=budget,
                               cart=list(cart), refuse_first=refuse_first)
    ep.no_credit = False
    ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': 'the request and what the store showed first'}]
    return ep, store


def kinds(ep, kind):
    return [e for e in ep.trace if isinstance(e, dict) and e.get('kind') == kind]


def state(ep):
    return getattr(ep, 'starved', 'absent')


def f_cases(m, client):
    out = []
    huge = 1e-3

    ep, _ = cola_episode(m, client)
    sent = scripted(m, client, {m.SPARE: [LOOP_SAYS]})
    ep.in_rate[m.LIGHT] = huge
    got = ep.think('loop', ep.chat)
    out.append(('F1 light refused, spare answers: the reply is returned and no state is set',
                got is not None and state(ep) in (False, 'absent') and not kinds(ep, 'starved') and sent == [m.SPARE.split('/')[-1]],
                (got is not None, state(ep), len(kinds(ep, 'starved')), sent)))

    ep, _ = cola_episode(m, client)
    sent = scripted(m, client, {})
    ep.in_rate[m.LIGHT] = huge
    ep.in_rate[m.SPARE] = huge
    got = ep.think('loop', ep.chat)
    entries = kinds(ep, 'starved')
    good = got is None and state(ep) is True and len(entries) == 1 and entries[0].get('cost') == round(ep.cost, 4) and entries[0].get('left') == ep.left() and not sent
    out.append(('F2 every model refused: None, the state set, one entry with cost and steps left', good,
                (got, state(ep), [{k: e.get(k) for k in ('cost', 'left')} for e in entries], sent)))

    got = ep.think('loop', ep.chat)
    out.append(('F3 refused again: still one entry, the state stays set', got is None and state(ep) is True and len(kinds(ep, 'starved')) == 1,
                (got, state(ep), len(kinds(ep, 'starved')))))

    ep.in_rate.pop(m.LIGHT, None)
    ep.in_rate.pop(m.SPARE, None)
    sent = scripted(m, client, {m.LIGHT: [LOOP_SAYS]})
    got = ep.think('loop', ep.chat)
    out.append(('F4 after the state, a loop call that fits is sent and answered', got is not None and sent == [m.LIGHT.split('/')[-1]] and state(ep) is True,
                (got is not None, sent, state(ep))))

    ep, _ = cola_episode(m, client)
    sent = scripted(m, client, {})
    ep.in_rate[m.LIGHT] = huge
    ep.in_rate[m.SPARE] = huge
    ep.calls = ep.limits.all_calls
    got = ep.think('loop', ep.chat)
    out.append(('F5 call count spent: None, no state, the guard not asked', got is None and state(ep) in (False, 'absent') and not kinds(ep, 'spend_skip'),
                (got, state(ep), len(kinds(ep, 'spend_skip')))))

    ep, _ = cola_episode(m, client)
    sent = scripted(m, client, {})
    ep.in_rate[m.LIGHT] = huge
    ep.in_rate[m.SPARE] = huge
    ep.started = time.monotonic() - ep.limits.task_seconds
    got = ep.think('loop', ep.chat)
    out.append(('F6 too little time: None, no state, late_call_skipped', got is None and state(ep) in (False, 'absent') and bool(kinds(ep, 'late_call_skipped')),
                (got, state(ep), len(kinds(ep, 'late_call_skipped')))))

    ep, _ = cola_episode(m, client)
    sent = scripted(m, client, {})
    ep.in_rate[m.LIGHT] = huge
    ep.in_rate[m.SPARE] = huge
    got = ep.think('note', [{'role': 'user', 'content': LONG}])
    out.append(('F7 kind note, both models refused: None and no state', got is None and state(ep) in (False, 'absent') and len(kinds(ep, 'spend_skip')) == 2,
                (got, state(ep), len(kinds(ep, 'spend_skip')))))

    ep, _ = cola_episode(m, client)
    sent = scripted(m, client, {})
    ep.in_rate[m.LIGHT] = huge
    got = ep.think('check', [{'role': 'user', 'content': LONG}], [m.LIGHT])
    out.append(('F8 one-model call (as ask_models), refused: None and no state', got is None and state(ep) in (False, 'absent') and len(kinds(ep, 'spend_skip')) == 1,
                (got, state(ep), len(kinds(ep, 'spend_skip')))))

    sweat = LIB['listing']('p-w00001', 'Sweatshirts', 900, {'color': 'red', 'size': 'large'})
    ep, store = cola_episode(m, client, cart=(('p-q00001', 1), ('p-w00001', 1)), refuse_first=True, extra=[sweat], budget=None,
                             items=[('cola', 'Cola', 1, [NEED]), ('sweatshirt', 'Sweatshirts', 1, ['size: large'])])
    sent = scripted(m, client, {})
    slept = sleeps_of(m, ep)
    m.random.seed(1)
    asked = []
    guard = ep.fits

    def fits(model, messages, kind=''):
        ok = guard(model, messages, kind)
        asked.append((kind, model, ok))
        return ok
    ep.fits = fits
    ep.in_rate[m.LIGHT] = huge
    ep.cost = ep.limits.spend_hard - 0.006
    ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    loop_light = lambda: sum(1 for kind, model, ok in asked if kind == 'loop' and model == m.LIGHT and not ok)
    first = loop_light()
    ep.end_episode()
    total = loop_light()
    other = sorted({kind for kind, model, ok in asked if kind != 'loop' and not ok})
    checkouts = [c for c in store.calls if c == 'checkout']
    waits = [s for s in slept if s >= 1]
    good = (first == 1 and total == 2 and not waits and len(kinds(ep, 'starved')) == 1 and len(checkouts) == 2
            and bool(store.ended) and store.ended[0] == 'bought')
    out.append(('F9 finish turned back: the loop re-entered once, refused once more, left at once; the episode orders; no wait',
                good, {'loop refused in the first loop': first, 'loop refused in all': total, 'other kinds refused': other,
                       'waits of a second or more': len(waits), 'seconds waited': round(sum(waits)), 'starved entries': len(kinds(ep, 'starved')),
                       'checkouts': len(checkouts), 'ended': store.ended[0] if store.ended else None, 'models sent': len(sent)}))
    TRACES['F9'] = [e for e in ep.trace if isinstance(e, dict)]
    return out


def e_run(m, client, script, lead):
    listings = [LIB['listing'](IN_CART, 'Cardigans', 1500, {'color': 'brown', 'material': 'wool'}),
                LIB['listing'](NAMED, 'Cardigans', 1600, {'color': 'blue', 'material': 'wool'})]
    ep, _ = LIB['episode'](m, client, listings=listings, items=[('cardigan', 'Cardigans', 1, ['color: blue'])], budget=3000, cart=[(IN_CART, 1)])
    ep.no_credit = False
    sent = scripted(m, client, script)
    text = ep.check_cart([IN_CART]) if lead else ep.check_cart()
    rows = [(r.get('call'), str(r.get('model')).split('/')[-1], 'unread' if r.get('unread') else f"status {r['status']}" if 'status' in r else 'read')
            for r in ep.model_rows if r.get('call') in ('check', 'check.judges')]
    return text, set(ep.review_named[1]), bool(ep.review_stands), rows, sent


def e_cases(m, client):
    out = []
    text, named, stands, rows, sent = e_run(m, client, {m.HEAVY: [UNREADABLE], m.LIGHT: [NOT_RIGHT]}, lead=True)
    reached = rows == [('check.judges', m.HEAVY.split('/')[-1], 'unread'), ('check.judges', m.LIGHT.split('/')[-1], 'read')] and text.startswith('A careful review')
    out.append(('E1 lead check: heavy unread, light read "not right": no listing named, no review stands', reached and not named and not stands,
                (text[:40], sorted(named), stands, rows)))
    text, named, stands, rows, sent = e_run(m, client, {m.LIGHT: [UNREADABLE], m.HEAVY: [NOT_RIGHT]}, lead=False)
    reached = rows == [('check', m.LIGHT.split('/')[-1], 'unread'), ('check.judges', m.HEAVY.split('/')[-1], 'read')] and text.startswith('A careful review')
    out.append(('E2 light pre-check unread, heavy read "not right": the listing named and the review stands', reached and named == {NAMED} and stands,
                (text[:40], sorted(named), stands, rows)))
    return out


def bar8_reading(trace):
    """How the brief's bar 8 (`scripts/run_lines.py`, `refused_pairs` and its `again` count) reads a trace."""
    path = FORK.parents[1] / 'notes' / 'fork2-v19-wesley-2026-12-14' / 'scripts' / 'run_lines.py'
    tree = ast.parse(path.read_text())
    space = {}
    exec(compile(ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'refused_pairs'], []), str(path), 'exec'), space)
    pairs = space['refused_pairs'](trace)
    marks = [i for i, e in enumerate(trace) if e.get('kind') == 'starved']
    again = sum(1 for a, b in zip(pairs, pairs[1:]) if b == a + 2)
    return pairs, marks, again


def main():
    m, client = LIB['load'](sys.argv[1])
    results = f_cases(m, client) + e_cases(m, client)
    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:300])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))
    pairs, marks, again = bar8_reading(TRACES['F9'])
    print('\nreported, not judged: the brief\'s bar 8 read on case F9\'s trace')
    print('  trace kinds:', [e.get('kind') for e in TRACES['F9']])
    print(f'  refused pairs at {pairs}; starved entries at {marks}; pairs directly after another: {again} -> bar 8 would',
          'pass' if len(marks) == 1 and again == 0 else 'fail')


if __name__ == '__main__':
    main()
