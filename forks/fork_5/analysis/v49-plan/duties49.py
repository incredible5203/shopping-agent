"""Check status carriers, cancellation, renewal and a valid later confirmation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shop49 import *
def verify(a):
    mod=rel.ex.load(trial(a))
    with patch.object(procedure,'REQUIRE',DUTY),patch.object(procedure,'STOP',STOP),patch.object(procedure,'NEAR',NEAR):
        states=procedure.run(mod)
        grants=procedure.interactions(mod)
    print(a,len(states),Counter((v['group'],v['paid']) for v in grants),flush=True)
    return dict(states=states,grants=grants)
if __name__=='__main__':
    write('duties.json.xz',{a:verify(a) for a in dict.fromkeys(('B','A','C','AC','ACS','ACR','ACSR','Z'))})
