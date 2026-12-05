"""Run an inspected Kevin probe against an exact ephemeral Git source control."""
import hashlib,json,runpy,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE='91307180f1887677429de67a94ae1bb53b814b59'
family,script=sys.argv[1:]
folder=ROOT/'notes/review-evidence/kevin-probes/r11-7a65782'/family
sys.path.insert(0,str(folder))
import common
source='implementations/mixed_adaptive/'+('agent.py' if family=='X0' else 'alternate.py')
content=subprocess.check_output(['git','show',BASE+':'+source],cwd=ROOT)
with tempfile.TemporaryDirectory(prefix='oro-r11-inheritance-') as tmp:
 path=Path(tmp)/'control.py';path.write_bytes(content)
 common.AGENT=str(path) if family=='X0' else path
 print(json.dumps({'control':BASE,'git_path':source,'sha256':hashlib.sha256(content).hexdigest(),'probe':str(folder/script)}),flush=True)
 runpy.run_path(str(folder/script),run_name='__main__')
