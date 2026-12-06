"""Run NEW native acceptance contracts against immutable delivered modules.

This comparison is development evidence, not native strategy/race performance.
It never replaces a repository agent or modifies an old assertion.
"""
from pathlib import Path
import hashlib,importlib.util,json,os,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
os.environ.update(PYTHONDONTWRITEBYTECODE='1',ORO_PARITY_ARTIFACTS='0')
sys.path[:0]=[str(ROOT/'tests'),'/tmp/oro-private-test-deps']
import pytest
with tempfile.TemporaryDirectory(prefix='oro-r13-mixed-delivery-') as scratch:
    redirect={};objects={}
    for leaf in ['agent.py','alternate.py']:
        obj='598ed46:implementations/mixed_adaptive/'+leaf
        data=subprocess.check_output(['git','show',obj],cwd=ROOT)
        location=Path(scratch)/leaf;location.write_bytes(data)
        redirect[str(ROOT/'implementations/mixed_adaptive'/leaf)]=str(location)
        objects[obj]={'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
    original=importlib.util.spec_from_file_location
    def mapped(name,location,*args,**kwargs):return original(name,redirect.get(str(location),location),*args,**kwargs)
    importlib.util.spec_from_file_location=mapped
    print(json.dumps({'controls':objects,'mode':'actual native module execution redirected only; new static source-AST checks still inspect current source','tests':sys.argv[1:]}),flush=True)
    os.chdir(ROOT)
    sys.exit(pytest.main(['-q',*sys.argv[1:]]))
