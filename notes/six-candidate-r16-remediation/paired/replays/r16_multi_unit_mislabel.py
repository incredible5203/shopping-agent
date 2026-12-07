"""Negative control for false USD compilation of an actual US-cents source.

Run with a NEW output path; immutable Git artifacts, scripted adapters only.
This has no real SDK transport and no paid/model/environment network call.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType

sys.dont_write_bytecode = True
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
for name in ['src','src.agent']:
    sys.modules[name] = ModuleType(name)
sdk = ModuleType('src.agent.proxy_client'); sdk.ProxyClient = object
sys.modules[sdk.__name__] = sdk
root = Path(os.environ['ORO_PAIRED_ROOT'])
sys.path.insert(0,str(root/'notes/review-evidence/anthony-probes/r16-497a90f0/multi'))
import lw

def change(value):
    if isinstance(value,dict): return {k:change(v) for k,v in value.items()}
    if isinstance(value,list): return [change(v) for v in value]
    if value == 'US cents': return 'USD'
    if isinstance(value,str) and 'Prices are in US cents.' in value:
        return value.replace('Prices are in US cents.','Prices are in USD.')
    return value

rows = []
with tempfile.TemporaryDirectory(prefix='r16-multi-unit-') as td:
    for name,file in [('M0','agent.py'),('M1','agent_v1.py')]:
        path = Path(td)/file
        path.write_bytes((root/'miners/02_multi_optimizer'/file).read_bytes())  # paired: the current slot is this tree's candidate
        goal = 'dining_solid_live'; tools = lw.make_tools(search='cents')
        contract = lw.contract(goal,tools,unit_cents=True)
        for tool in tools:
            tool['function']['description'] = tool['function']['description'].replace('US cents','USD')
        contract = change(contract)
        world = lw.LiveWorld(lw.q(lw.GOALS[goal]['task']),lw.catalogue(goal),tools=tools)
        result = lw.run(path,world,lw.compiler(contract))
        rows.append({'engine':name,'actual_budget_source':lw.GOALS[goal]['bq'],
                     'false_compiled_unit':contract['budget']['unit'],'outcome':lw.outcome(world),
                     'calls':world.calls,'repairs':lw.repairs(result),'stops':lw.stops(result),'error':result.error})
with Path(sys.argv[1]).open('x') as out:
    json.dump(rows,out,indent=2)
print(json.dumps(rows,indent=2))
