"""Read-only import of the assessed current protocol; new source-only evidence.

The assessment's invalid string-strictness cases are expected to stop in this
repair, rather than buying either boundary product. All old bytes stay intact.
"""
import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('r4_multi_current',ROOT/'notes/wesley-six-candidate-r4-assessment/multi/assess_entrypoints.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
a.TARGETS=[x for x in a.TARGETS if x[0]=='source']
a.HERE=Path(__file__).resolve().parent
original_record=a.record
def repair_record(shape,engine,case,run,expected,**extra):
    if extra.get('schema_valid') is False:
        expected='none';extra['repair_expectation']='malformed strictness stops before tool actions'
    original_record(shape,engine,case,run,expected,**extra)
a.record=repair_record
a.main()
for row in a.RESULTS:
    assert row['error'] is None and not row['hung'],row
    purchases=row['purchases'];expected=row['expected']
    if row.get('schema_valid') is False:assert row['steps']==0,row
    if expected=='none':assert not purchases,row
    elif expected=='fresh-scope-plus-fresh-approval':
        assert purchases==[{'product_id':'a','quantity':1}] and len(row['messages'])==3,row
    else:
        assert purchases and purchases[0].get('sku',purchases[0].get('product_id'))==expected,row
    if row['case'].startswith('current-corpus-A-'):assert len(row['messages'])==1,row
    if row['case'].startswith('current-corpus-C-'):assert len(row['messages'])==2,row
summary={'episodes':len(a.RESULTS),'errors':0,'hangs':0,'all_expected_purchases_and_scopes':True,
    'invalid_decoder_expectation':'no tool actions; no purchase','targets':[str(x[2].relative_to(ROOT)) for x in a.TARGETS]}
(a.HERE/'current-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary),flush=True)
