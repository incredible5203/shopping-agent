"""Reproduce X0's helper-only minimal pairs without executing historical writers."""
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r6_mixed_entrypoint_library',HERE/'assess_entrypoints.py')
A=importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
destination=HERE/'helper-pairs.json'
assert not destination.exists(),'Refusing to overwrite an existing report'
rows=[]
for kind in ['source','artifact']:
    module=A.P.C.load(A.P.TARGETS[kind]['X0'])
    for act,base,variant in A.PAIRS:
        for side,text in [('base',base),('variant',variant)]:
            value=module._property_disposition(text,'bulb type') if act=='nopref' else module._bound_speech_act(text)
            accepted=bool(value) if act=='nopref' else value==('yes' if act=='approve' else 'no')
            rows.append({'target':kind,'act':act,'side':side,'text':text,'helper_value':value,'recognized':accepted})
summary=[{'target':kind,'side':side,'cases':13,'recognized':sum(row['recognized'] for row in rows if row['target']==kind and row['side']==side)} for kind in ['source','artifact'] for side in ['base','variant']]
assert [row['recognized'] for row in summary]==[13,1,13,1]
report={'scope':'Direct helper calls only, not entrypoint or live-model success rates',
    'pairs_input_sha256':A.sha(A.PAIR_FILE),'cases':len(rows),'summary':summary,'results':rows}
destination.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'scope':report['scope'],'cases':len(rows),'summary':summary},indent=2))
