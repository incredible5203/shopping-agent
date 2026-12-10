"""Offline cases for a Sasu-line agent's call caps: they grow with the requested items, and loop calls past the base cap
run only while the episode's spend is under the soft cap (below the rule-3 ceiling); spends are set at 0.8 and 1.2 times
the agent's own soft cap.
Usage: python3 -I checks/caps.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    ok = total = 0
    for count, want_all, want_loop in ((1, 60, 42), (3, 92, 66), (4, 108, 78)):
        items = [(f'thing{n}', f'Shelf{n}', 1, []) for n in range(count)]
        ep, _ = lib['episode'](m, client, listings=[], items=items)
        if hasattr(ep, 'scale_calls'):
            ep.scale_calls()
        loop = ep.limits.loop_calls + getattr(ep, 'loop_more', 0)
        good = ep.limits.all_calls == want_all and loop == want_loop
        ok += good
        total += 1
        print('ok ' if good else 'BAD', f'{count} items: all calls {ep.limits.all_calls} (want {want_all}), loop calls {loop} (want {want_loop})')
    for share, want_runs in ((0.8, True), (1.2, False)):
        ep, _ = lib['episode'](m, client, listings=[], items=[('a', 'A', 1, []), ('b', 'B', 1, []), ('c', 'C', 1, [])])
        if hasattr(ep, 'scale_calls'):
            ep.scale_calls()
        ep.loop_calls = ep.limits.loop_calls + 1
        cost = round(ep.limits.spend_soft * share, 4)
        ep.cost = cost
        ran = []

        def think(*args, ep=ep, ran=ran, **kwargs):
            ran.append(1)
            ep.env.finished = True
            return None
        ep.think = think
        ep.ready_to_ask = lambda: False
        ep.turns(ep.limits.loop_calls + getattr(ep, 'loop_more', 0), ep.limits.spend_hard)
        good = bool(ran) == want_runs
        ok += good
        total += 1
        print('ok ' if good else 'BAD', f'past the base loop cap at spend {cost}: loop runs {bool(ran)} (want {want_runs})')
    print('passed', ok, 'of', total)


if __name__ == '__main__':
    main()
