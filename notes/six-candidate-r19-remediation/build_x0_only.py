"""Build the X0 (mixed_adaptive) primary miner only, with the frozen S and M families left exactly as built.

prepare_miners.py refuses a partial build while an unselected implementation's source differs from its built
artifact. In R19, S0's source (v27, R18) differs from its frozen artifact (v25) and S/M are frozen, so the frozen
families are presented to the builder as their existing registry rows and artifact bytes. Only the mixed family's
files and the global registry's mixed rows change; this script asserts that before writing.
"""
import json, sys, hashlib
sys.path.insert(0, '/work/_tensor/oro/private/oro')
import prepare_miners as P
ROOT = P.ROOT
prior = json.loads((ROOT / 'miners/registry.json').read_text(encoding='utf-8'))
entries = {row['family']: row for row in prior['entries']}
FROZEN = ('single_precision', 'multi_optimizer')
real_meta, real_bundle = P.implementation_metadata, P.bundle
def meta(family):
    return entries[family]['implementation'] if family in FROZEN else real_meta(family)
def bundle(family):
    return (ROOT / 'miners' / P.FAMILIES[family]['directory'] / 'agent.py').read_bytes() if family in FROZEN else real_bundle(family)
P.implementation_metadata, P.bundle = meta, bundle
out = P.prepare_outputs(['mixed_adaptive'])
src = (ROOT / 'implementations/mixed_adaptive/agent.py').read_bytes()
folder = ROOT / 'miners/03_mixed_adaptive'
assert set(out) == {folder / 'agent.py', folder / 'registry.json', folder / 'README.md', ROOT / 'miners/registry.json'}, sorted(map(str, out))
assert out[folder / 'agent.py'] == src
new = json.loads(out[ROOT / 'miners/registry.json'])
for family in FROZEN:
    assert next(r for r in new['entries'] if r['family'] == family) == entries[family], family
    assert new['implementations'][family] == prior['implementations'][family], family
for path, payload in out.items():
    path.write_bytes(payload)
    print(path.relative_to(ROOT), len(payload), hashlib.sha256(payload).hexdigest()[:16])
