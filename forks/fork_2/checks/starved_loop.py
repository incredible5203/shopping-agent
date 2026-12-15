"""Offline cases for what the episode does when the spend guard refuses the loop's call.

The guard refuses a call whose estimate does not fit under the episode's line. For the loop's call the estimate
is several times the call's cost, so the refusal comes with money still under the line. The cases here reach the
refusal through the loop itself: a basket of two items holds one line; the other item's fitting listing has been
shown in a result and not opened. The light model's observed rate is set so high that no call of it fits, so the
guard refuses the loop's call for every model and no model is called.

Asserted, with $0.006 left under the line:
  1. the loop's call is refused once and the loop leaves: no second attempt;
  2. the loop does not sleep;
  3. the refusal is recorded once in the trace (kind `starved`);
  4. the episode is then ended by the finish, and the pass by code does not run (more than `light_room` is left).
And of rules that must stay as they are:
  5. with $0.002 left the loop's call is refused once as well, and the pass by code runs on its own rule (less than
     `light_room` left): it opens the unread fitting listing and the finish orders the whole basket;
  6. a provider failure (no money refusal) is still handled as an outage: the loop waits, the state is not set.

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
WHOLE = {'p-q00001': 1, 'p-w00001': 1}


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

    def starve(left):
        ep, store, sleeps = setup()
        ep.in_rate[m.LIGHT] = 1e-3
        ep.cost = ep.limits.spend_hard - left
        ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
        attempts = sum(1 for e in ep.trace if e.get('kind') == 'spend_skip' and e.get('model') == m.LIGHT)
        slept = list(sleeps)
        ep.end_episode()
        kinds = [e.get('kind') for e in ep.trace]
        return attempts, slept, kinds, store.ended, 'p-w00001' in ep.full

    attempts, slept, kinds, ended, read = starve(0.006)
    results.append(('$0.006 left: the refused loop call is not sent again', attempts == 1, f'{attempts} refused attempts'))
    results.append(('$0.006 left: the loop does not sleep after a money refusal', not slept, f'{len(slept)} sleeps, {sum(slept):.0f} seconds'))
    results.append(('$0.006 left: the refusal is recorded once', kinds.count('starved') == 1, f"{kinds.count('starved')} entries of kind starved"))
    results.append(('$0.006 left: the finish ends the episode, and the pass by code does not run', bool(ended) and 'code_pass' not in kinds,
                    (ended[0] if ended else 'not ended', [k for k in kinds if k in ('starved', 'code_pass', 'near_open', 'filled_line', 'short_cart_refused')])))

    attempts, slept, kinds, ended, read = starve(0.002)
    whole = bool(ended) and ended[0] == 'bought' and {i: n for i, n in ended[1].items() if n > 0} == WHOLE
    results.append(('$0.002 left: one refused attempt, then the pass by code runs on its own rule and the whole basket is ordered',
                    attempts == 1 and not slept and 'code_pass' in kinds and read and whole,
                    (attempts, len(slept), [k for k in kinds if k in ('starved', 'code_pass', 'near_open', 'filled_line', 'short_cart_refused')], ended)))

    ep, store, sleeps = setup()
    ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
    refused = sum(1 for e in ep.trace if e.get('kind') == 'spend_skip' and e.get('model') == m.LIGHT)
    results.append(('a provider failure is still an outage: the loop waits, and the state is not set', bool(sleeps) and not refused and not getattr(ep, 'starved', False),
                    f'the loop waited: {bool(sleeps)}; money refusals of the light model: {refused}; state {getattr(ep, "starved", "absent")}'))

    for name, good, detail in results:
        print('ok ' if good else 'BAD', name, '|', str(detail)[:200])
    print('passed', sum(bool(g) for _, g, _ in results), 'of', len(results))


if __name__ == '__main__':
    main()
