"""Decision replays for I4 of the agent_v9 plan: twin keys named together, the categorical twin first.

Cases, on a shelf whose listings carry "pack size" (counts), "pack type" (kinds), "sleeves" and "sleeve":
- "pack size" is asked with its twin "pack type", and "pack type" (whose values are kinds) comes first;
- "sleeves" is not paired with "sleeve": the two keys are the same word, singular and plural, so naming both spends a
  slot on nothing (found in run54, `t-e622afe641`: "What sleeves or sleeve would you like ...?").

Usage: python3 -I checks/twin_pair.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
L = LIB['listing']


def main():
    m, client = LIB['load'](sys.argv[1])
    ep, _ = LIB['episode'](m, client, [
        L('p-a', 'Sweaters', 900, {'sleeves': 'long', 'sleeve': 'long', 'pack size': '1', 'pack type': 'single', 'colour': 'red'}),
        L('p-b', 'Sweaters', 800, {'sleeves': 'short', 'sleeve': 'short', 'pack size': '2', 'pack type': 'multipack', 'colour': 'blue'})],
        [('sweater', 'Sweaters', 1, [])], budget=5000)
    type(ep).list_now = lambda self: 3
    type(ep).listing = property(lambda self: True)
    cases = [
        ('pack size is asked with pack type, the categorical twin first', ep.twin_pair(1, ['pack size', 'colour'], set()), ['pack type', 'pack size', 'colour']),
        ('sleeves is not paired with its own singular', ep.twin_pair(1, ['sleeves', 'colour'], set()), ['sleeves', 'colour']),
    ]
    passed = 0
    for name, got, want in cases:
        ok = got == want
        passed += ok
        print('ok ' if ok else 'BAD', name, '| got', got, 'want', want)
    print('passed', passed, 'of', len(cases))


if __name__ == '__main__':
    main()
