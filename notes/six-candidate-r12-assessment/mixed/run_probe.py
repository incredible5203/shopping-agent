"""Run an inspected published script with exact Git controls in this NEW tree.

Only legacy local-file locations are redirected. Original probe bytes are
preserved. All imports and environment responses remain offline stubs.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
relative=sys.argv[1];script=ROOT/relative;args=sys.argv[2:]
sys.path.insert(0,str(script.parent));sys.path.insert(0,str(ROOT/'tests'))
os.environ['PYTHONDONTWRITEBYTECODE']='1';os.environ['ORO_PARITY_ARTIFACTS']='0'
sys.argv=[str(script)]+args
old=str(ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/old')
text=script.read_text();adapted=text.replace(old,str(HERE/'controls'))
if script.parent.name=='x1new':
    import h
    h.VERSIONS.update(v12=HERE/'controls/x1_v12.py',v13pre492=HERE/'controls/x1_v13_pre492.py')
print(json.dumps({'script':relative,'original_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),
                 'path_redirect_only':adapted!=text,'argv':args}),flush=True)
exec(compile(adapted,str(script),'exec'),{'__file__':str(script),'__name__':'__main__'})
