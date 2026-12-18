"""Compare every earlier panel field against v8 on a disposable experiment."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import *
import trial9 as t

def run(arm=t.FINAL):
    code=t.trial(arm)
    sha=o.sha(code.encode())
    with patch.object(x,'source',lambda _:code),patch.object(x,'SHA',sha):
        data=x.panel(o.FORK/'agent_v8.py')
    old=o.read('../v8/panel.json')
    old['sha256']=sha
    assert data==old
    return data

if __name__=='__main__':
    assert __debug__
    print(o.encode(run()),end='')
