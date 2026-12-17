"""Re-run the unchanged and extended public panels on the registered artifact."""
from pathlib import Path
import runpy
import sys
import subprocess
import json

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/'v11-build'
eligible = runpy.run_path(str(ROOT/'history.py'))['eligible']


def verify(tenth, parent, neutral, path):
    pin = eligible(path)
    dest = path.parent
    def execute(label,script,*args):
        with (dest/label).open('xb') as f:
            result = subprocess.run([sys.executable,'-IB',script,*args],stdout=f,timeout=1600)
        print(label,result.returncode,flush=True)
        assert result.returncode==0 or label=='public.log' and result.returncode==1
    execute('public.log',OLD/'public_checks.py',path,dest/'public','--jobs','3')
    for name in ('checks','bill_cases','limits_checks','consent_checks'):
        execute(name+'.json',ROOT/(name+'.py'),path,pin)
    execute('independent.json',ROOT/'independent/review.py','--detail',path)
    execute('shared.json',OLD/'shared_checks.py',tenth,parent,path)
    execute('entries.json',ROOT/'entries.py',neutral,path)
    execute('inventory.json',OLD/'inventory.py',parent,neutral,path)
    assert eligible(path)==pin
    assert json.loads((dest/'public/public.json').read_bytes())['sha256']==pin


if __name__=='__main__':
    assert __debug__
    verify(*[Path(p).resolve() for p in sys.argv[1:]])
