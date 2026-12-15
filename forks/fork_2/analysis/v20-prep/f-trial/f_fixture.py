"""Offline cases for change F's estimate of the light model's loop call (README.md beside this file).

An episode is given the usage of one earlier light call that wrote the cache (its prompt cost per character sets
v19's rate) and of one light loop call (prompt $0.0010, completion $0.0005, 8,000 prompt tokens), as the provider
reports them. Then the guard (`fits`) is asked about the next loop call, the same prompt grown a little:
  1. $0.006 left under the line: v19 refuses (its estimate is several times the call); F lets it through;
  2. $0.003 left: F refuses too (twice its cache-aware estimate does not fit);
  3. no earlier loop call in the episode: F estimates as v19 and refuses at $0.006;
  4. calls of other kinds and of other models are estimated as in v19.
No model is called and no network is used.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-prep/f-trial/f_fixture.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
LIB = runpy.run_path(str(ROOT / 'forks/fork_2/checks/finish.py'), run_name='lib')


class Ticket:
    def __init__(self, kind):
        self.kind = kind


def episode(m, client, history=True):
    cola = LIB['listing']('p-q00001', 'Cola', 59, {'pack type': 'single can'})
    ep, _ = LIB['episode'](m, client, listings=[cola], items=[('cola', 'Cola', 1, ['pack type: single can'])], budget=5000)
    ep.no_credit = False
    long = [{'role': 'user', 'content': 'x' * 24000}]
    wrote = {'usage': {'cost': 0.0035, 'cost_details': {'upstream_inference_prompt_cost': 0.0030, 'upstream_inference_completions_cost': 0.0005}}}
    ep.note_usage(wrote, m.LIGHT, Ticket('hear'), {'in': 6000}, [{'role': 'user', 'content': 'y' * 8000}])
    if history:
        loop = {'usage': {'cost': 0.0015, 'cost_details': {'upstream_inference_prompt_cost': 0.0010, 'upstream_inference_completions_cost': 0.0005}}}
        ep.note_usage(loop, m.LIGHT, Ticket('loop'), {'in': 8000}, long)
    ep.cost = 0.0
    return ep, long + [{'role': 'user', 'content': 'z' * 600}]


def main():
    m, client = LIB['load'](sys.argv[1])
    line = None
    out = []
    for left, history, name in ((0.006, True, '$0.006 left, an earlier loop call'), (0.003, True, '$0.003 left, an earlier loop call'),
                                (0.006, False, '$0.006 left, no earlier loop call')):
        ep, nxt = episode(m, client, history)
        line = ep.limits.spend_hard
        ep.cost = line - left
        guess = ep.call_guess(m.LIGHT, nxt, 'loop')
        ok = ep.fits(m.LIGHT, nxt, 'loop')
        out.append((name, ok, round(guess, 5)))
    ep, nxt = episode(m, client, True)
    other = (round(ep.call_guess(m.LIGHT, nxt, 'note'), 5), round(ep.call_guess(m.HEAVY, nxt, 'check.judges'), 5))
    for name, ok, guess in out:
        print(f'{name}: light loop call fits = {ok} (estimate ${guess})')
    print(f'other kinds and models (light note, heavy check): estimates {other}')


if __name__ == '__main__':
    main()
