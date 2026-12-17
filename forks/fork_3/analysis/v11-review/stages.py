"""Measure changes in the public paired panels on the existing v11 builder's snapshots."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
assert __debug__
PINS = {
    'charges/check.py': '5f9f7c3e9b2c645478edfa4f2fabf2573cda497febe33cbea232be6c9fe28ac6',
    'endings/read.py': '7bab3c8adac7351a00f73cf57d0d29372762f1509151e8b6644968ea48c5e3fa',
    'limits/check.py': 'bbff5597b6b453c9c06b27e5586d2edebe984ebb421d6d341cb56d4b40d2b065',
}
for path, pin in PINS.items():
    assert sha256((ROOT / path).read_bytes()).hexdigest() == pin
money, end, limits = [runpy.run_path(str(ROOT / p)) for p in PINS]
assert sha256(end['BASE'].read_bytes()).hexdigest() == end['PINS']['base']
for path, pin in limits['INPUTS'].items():
    assert sha256((ROOT.parent / path).read_bytes()).hexdigest() == pin
api = runpy.run_path(str(end['BASE']))
budget = runpy.run_path(str(ROOT.parent / 'v10-review/limits.py'))


def run(path, pin):
    assert sha256(path.read_bytes()).hexdigest() == pin
    # Load the historical guard mock first. The other mock installs a separate proxy.
    for module in ('src.agent.proxy_client', 'src.agent', 'src'):
        sys.modules.pop(module, None)
    f = budget['load'](path, pin)
    spending = {}
    for case in limits['cases']():
        actions = limits['measure'](budget, f, case)['wire']
        orders = {'order' in wire.split(',') for wire in actions.values()}
        assert len(orders) == 1
        spending[case['case']] = orders.pop() == case['buy']
    m, got = money['load'](path)
    assert got == pin
    bills = {}
    for valid in (True, False):
        for entry in money['contracts'](valid):
            runs = [money['trial'](m, entry, route, False) for route in ('finish', 'direct')]
            calls = [r['wire'][-1][0] == money['BUY'] for r in runs]
            assert calls[0] == calls[1] and runs[0]['due'] == runs[1]['due']
            bills[entry[0] + ('+' if valid else '-')] = (
                all(calls) and runs[0]['due'] == entry[-1] if valid else not any(calls))
    endings = {name: end['measure'](api, m, name, expected, config)['pass_control']
               for name, expected, config in end['cases']()}
    assert (len(bills), len(spending), len(endings)) == (38, 40, 36)
    return dict(charges=bills, limits=spending, endings=endings)


def main(parent, tree):
    pins = {k: v for k, _, v in (line.split() for line in
            (ROOT.parent / 'v11-build/out/build.txt').read_text().splitlines())}
    hashes = {k: pins[v] for k, v in zip(
        ['v10','neutral','A','B','C','core','evidence','checkout'],
        ['v10','cleanup','bill','limits','consent','terminal','recovery','shared'])}
    hashes['T'] = 'c9db892aff6033dbe12d81a5d0d53a957075e2d6f5496f2ab595a822fe5f9f03'
    hashes['schedule'] = '044f55f0e4adcdb94516d59f9b654970008db54a2830bfb9447fb246bb800940'
    assert hashes['checkout'] == money['PINS']['v11'] and hashes['v10'] == money['PINS']['v10']
    data = {n: run(parent if n == 'v10' else tree / n / 'agent.py', pin) for n, pin in hashes.items()}
    bills, spending, endings = [json.loads((ROOT / p).read_text()) for p in
                               ('charges/evidence.json','limits/results.json','endings/observations.json')]
    for label, key in [('v10','v10'), ('v11','checkout')]:
        errors = set().union(*bills['summary'][label].values())
        assert data[key]['charges'] == {n:n not in errors for n in bills['cases']}
        assert data[key]['limits'] == {r['case']: ('order' in r['observations'][label]['wire']['act'].split(',')) == r['buy']
                                       for r in spending['rows']}
        assert data[key]['endings'] == {r['case']:r[label]['pass_control'] for r in endings['cases']}
    edges = {}
    for seq in ('v10 neutral A B C core evidence checkout', 'neutral T core', 'core schedule checkout', 'v10 checkout'):
        parts = seq.split()
        for a,b in zip(parts,parts[1:]):
            row = edges[a + '_to_' + b] = {}
            for group, panel in data[a].items():
                other = data[b][group]
                assert panel.keys() == other.keys()
                if panel != other:
                    row[group] = dict(gained=[k for k in panel if other[k] and not panel[k]],
                                      lost=[k for k in panel if panel[k] and not other[k]])
    report = dict(pins=hashes, passed={n:{k:sum(v.values()) for k,v in x.items()} for n,x in data.items()},
                  paired_changes=edges)
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as working:
        tempfile.tempdir = working
        main(*map(Path,sys.argv[1:]))
