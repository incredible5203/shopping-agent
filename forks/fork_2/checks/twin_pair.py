"""Decision replays for twin keys (agent_v9 plan I4, as narrowed by the agent_v10 plan F5).

Two listed keys are twins, named together with the categorical one first, only on the store's own evidence: one key
is measured (counts or sizes) and the other categorical, they share their words once generic words are removed, and
on the read listings carrying both the measured value predicts the categorical one (at least two repeated measured
values, at least two different kinds, 75% agreement). A twin already told, required, free or used is never added.

Cases:
- "pack size" with "pack type" on a cola shelf where 1 goes with single and 12 with multipack: paired, "pack type"
  first (the qualifying record reveals pack type 8 of 8 with "pack type" first, 52 of 82 with "pack size" first);
- the same keys on a shelf where only two listings carry both: not paired (no evidence);
- "sleeves" with "sleeve": not paired (the same word, found in run54 `t-e622afe641`);
- "table size" with "table features" (Wesley's v9 review, V4): not paired (sizes do not predict features);
- "pack type" already told by the shopper: not added in front of "pack size".

Usage: python3 -I checks/twin_pair.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
L = LIB['listing']
COLAS = [L('p-c1', 'Cola', 90, {'pack size': '1', 'pack type': 'single', 'colour': 'red'}),
         L('p-c2', 'Cola', 300, {'pack size': '12', 'pack type': 'multipack', 'colour': 'red'}),
         L('p-c3', 'Cola', 95, {'pack size': '1', 'pack type': 'single', 'colour': 'black'}),
         L('p-c4', 'Cola', 320, {'pack size': '12', 'pack type': 'multipack', 'colour': 'black'}),
         L('p-c5', 'Cola', 99, {'pack size': '1', 'pack type': 'multipack', 'colour': 'red'})]
SWEATERS = [L('p-a', 'Sweaters', 900, {'sleeves': 'long', 'sleeve': 'long', 'colour': 'red'}),
            L('p-b', 'Sweaters', 800, {'sleeves': 'short', 'sleeve': 'short', 'colour': 'blue'})]
TABLES = [L('p-t1', 'Dining Sets', 9000, {'table size': '120 x 60 cm', 'table features': 'bench seating', 'material': 'oak'}),
          L('p-t2', 'Dining Sets', 9500, {'table size': '120 x 60 cm', 'table features': 'extendable', 'material': 'pine'}),
          L('p-t3', 'Dining Sets', 8000, {'table size': '90 x 90 cm', 'table features': 'bench seating', 'material': 'oak'}),
          L('p-t4', 'Dining Sets', 8500, {'table size': '90 x 90 cm', 'table features': 'extendable', 'material': 'pine'})]


def episode(m, client, listings, item, musts=(), told=()):
    ep, _ = LIB['episode'](m, client, listings, [(item, listings[0]['category'], 1, list(musts))], budget=50000)
    ep.items[0].told = list(told)
    type(ep).list_now = lambda self: 3
    type(ep).listing = property(lambda self: True)
    return ep


def main():
    m, client = LIB['load'](sys.argv[1])
    cases = [
        ('pack size is asked with pack type, the categorical twin first', episode(m, client, COLAS, 'cola'), ['pack size', 'colour'], ['pack type', 'pack size', 'colour']),
        ('no evidence (two listings): not paired', episode(m, client, COLAS[:2], 'cola'), ['pack size', 'colour'], ['pack size', 'colour']),
        ('sleeves is not paired with its own singular', episode(m, client, SWEATERS, 'sweater'), ['sleeves', 'colour'], ['sleeves', 'colour']),
        ('table size is not paired with table features', episode(m, client, TABLES, 'dining set'), ['table size', 'material'], ['table size', 'material']),
        ('a told pack type is not added', episode(m, client, COLAS, 'cola', told=['pack type: multipack']), ['pack size', 'colour'], ['pack size', 'colour']),
    ]
    passed = 0
    for name, ep, labels, want in cases:
        got = ep.twin_pair(1, labels, set())
        ok = got == want
        passed += ok
        print('ok ' if ok else 'BAD', name, '| got', got, 'want', want)
    print('passed', passed, 'of', len(cases))


if __name__ == '__main__':
    main()
