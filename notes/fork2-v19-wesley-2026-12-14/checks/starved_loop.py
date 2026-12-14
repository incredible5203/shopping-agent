"""Offline cases for what the episode does when the spend guard refuses the loop's call.

The guard refuses a call whose estimate does not fit under the episode's line. For the loop's call the estimate
is several times the call's cost, so the refusal comes with more left than the pass by code used to wait for
($0.004). The case here reaches the refusal through the loop itself: a basket of two items holds one line; the
other item's fitting listing has been shown in a result and not opened. The spend is set $0.006 under the line
and the light model's observed rate so high that no call of it fits, so the guard refuses the loop's call for
every model and no model is called.

Asserted:
  1. the loop's call is refused once and the loop leaves: no second attempt;
  2. the loop does not sleep;
  3. the pass by code runs, though more than $0.004 is left;
  4. the pass opens the unread fitting listing and the finish orders the whole basket;
  5. a provider failure (no money refusal) is still handled as an outage: the loop waits, the state is not set.

No model is called and no network is used.

Usage: python3 -I checks/starved_loop.py AGENT_PATH [FINISH_PY]
FINISH_PY is the helper file `finish.py` of the fork's checks; left out, the file beside this one is used.
"""
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
NEED = 'pack type: single can or single bottle'
ITEMS = [('cola', 'Cola', 1, [NEED]), ('sweatshirt', 'Sweatshirts', 1, ['size: large'])]


def main():
    lib = runpy.run_path(sys.argv[2] if len(sys.argv) > 2 else str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    results = []

    def setup():
        cola = lib['listing']('p-q00001', 'Cola', 59, {'pack type': 'single can', 'packaging type': 'cans'})
        sweat = lib['listing']('p-w00001', 'Sweatshirts', 900, {'color': 'red', 'size': 'large'})
        ep, store = lib['episode'](m, client, listings=[cola], items=ITEMS, budget=5000, cart=[('p-q00001', 1)])
        store.listings['p-w00001'] = sweat
        ep.absorb({'results': [{k: v for k, v in sweat.items() if k != 'attributes'}]})
        ep.no_credit = False
        ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': 'the request and what the store showed first'}]
        sleeps = []
        m.random.seed(1)

        def sleep(seconds):
            sleeps.append(seconds)
            ep.started -= seconds
        m.time.sleep = sleep
        return ep, store, sleeps

    ep, store, sleeps = setup()
    ep.in_rate[m.LIGHT] = 1e-3
    ep.cost = ep.limits.spend_hard - 0.006
    ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    attempts = sum(1 for e in ep.trace if e.get('kind') == 'spend_skip' and e.get('model') == m.LIGHT)
    slept = list(sleeps)
    ep.end_episode()
    ran = any(e.get('kind') == 'code_pass' for e in ep.trace)
    read = 'p-w00001' in ep.full
    whole = bool(store.ended) and store.ended[0] == 'bought' and store.ended[1].get('p-q00001') == 1 and store.ended[1].get('p-w00001') == 1
    results.append(('the refused loop call is not sent again', attempts == 1, f'{attempts} refused attempts'))
    results.append(('the loop does not sleep after a money refusal', not slept, f'{len(slept)} sleeps, {sum(slept):.0f} seconds'))
    results.append(('the pass by code runs with $0.006 left under the line', ran, [e.get('kind') for e in ep.trace if e.get('kind') in ('starved', 'code_pass', 'near_open', 'filled_line', 'short_cart_refused')]))
    results.append(('the pass opens the unread fitting listing and the finish orders the whole basket', read and whole, (read, store.ended)))

    ep, store, sleeps = setup()
    ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    refused = sum(1 for e in ep.trace if e.get('kind') == 'spend_skip' and e.get('model') == m.LIGHT)
    results.append(('a provider failure is still an outage: the loop waits, and the state is not set', bool(sleeps) and not refused and not getattr(ep, 'starved', False),
                    f'{len(sleeps)} sleeps, {refused} money refusals of the light model, state {getattr(ep, "starved", "absent")}'))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:200])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
