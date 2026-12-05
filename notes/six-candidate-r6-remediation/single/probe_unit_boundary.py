"""Offline source-entrypoint probe: exact literal money-unit revisions."""
import importlib.util
import json
from pathlib import Path
import sys
import pytest
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'tests'))
from test_independent_family_contracts import World, TraceProxy, product
from test_single_six_remediation import run
records = []
for family, filename in [('S0', 'agent.py'), ('S1', 'alternate.py')]:
    path = ROOT/'implementations/single_precision'/filename
    spec = importlib.util.spec_from_file_location('unit_r6_'+family, path)
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    for unit in ('credits', 'CREDITS'):
        text = 'No. At most 35 '+unit+'.'
        world = World(products=[product('a', price=40), product('b', price=30)], approval=True)
        world.shopper = lambda message: text if world.reply_count == 0 else 'Yes.'
        world.reply_changes[text] = [{'target': 'budget', 'action': 'replace', 'value': 35, 'unit': 'credits', 'quote': 'At most 35 '+unit}]
        with pytest.MonkeyPatch.context() as monkeypatch:
            client, events = run(module, monkeypatch, world, proxy=TraceProxy, limit=38)
        records.append({'candidate': family, 'source_unit': unit, 'purchases': world.purchases, 'questions': world.reply_count, 'actions': world.calls, 'events': events})
output = Path(__file__).parent/(sys.argv[1]+'.json')
assert not output.exists()
output.write_text(json.dumps(records, indent=2)+'\n')
for row in records:
    print(row['candidate'], row['source_unit'], 'purchase', bool(row['purchases']), 'q', row['questions'])
