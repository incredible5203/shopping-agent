"""Read-only state trace of the current SINGLE alternate; no source mutation."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import pytest
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests'))
import test_single_r2_remediation as t
source=ROOT/'implementations/single_precision/alternate.py'
before=hashlib.sha256(source.read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('single_alternate_urgent_audit',source)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
rows=[]
def snapshot(state):
 return {'step':state.step,'pending':copy.deepcopy(state.pending),'items':copy.deepcopy(state.items)}
for method in ('transaction','omitted_conditions','scalar_confirmation_edge','recover','ask'):
 original=getattr(m.PrecisionProofs,method)
 def wrapped(self,*args,_original=original,_method=method,**kwargs):
  row={'method':_method,'args':repr(args),'kwargs':repr(kwargs),'before':snapshot(self)}
  result=_original(self,*args,**kwargs)
  row.update(result=result,after=snapshot(self));rows.append(row)
  return result
 setattr(m.PrecisionProofs,method,wrapped)
worlds=[];original_world=t.World
with pytest.MonkeyPatch.context() as mp:
 def world(*args,**kwargs):
  result=original_world(*args,**kwargs);worlds.append(result);return result
 mp.setattr(t,'World',world)
 t.test_negative_tuple_cannot_own_an_actual_positive_clause(m,mp,'approval',False)
after=hashlib.sha256(source.read_bytes()).hexdigest()
assert before==after,'source changed while tracing'
result={'source':str(source.relative_to(ROOT)),'source_sha256_before':before,'source_sha256_after':after,
 'test':'test_negative_tuple_cannot_own_an_actual_positive_clause[alternate-False-approval]',
 'test_passed':True,'purchases':worlds[0].purchases,'calls':worlds[0].calls,'trace':rows}
(Path(__file__).parent/'trace.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
print(json.dumps({'source_sha256':before,'test_passed':True,'purchases':worlds[0].purchases,'trace_rows':len(rows)}))
