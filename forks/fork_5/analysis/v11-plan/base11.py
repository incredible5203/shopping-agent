"""Pin frozen inputs. Use only the fork and the repository's isolated shop and buyer."""
from pathlib import Path
import sys, subprocess, json, lzma, csv, io, re, ast
from collections import Counter, defaultdict
from copy import deepcopy
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'v10'),str(HERE.parent/'v10-plan')]
import exercise10 as ex
from exercise10 import build,plan
from base10 import p,h,d,m,w,prior,obs
from build10 import FORK,ROOT,SHA,SIZE
SOURCE=(FORK/'agent_v10.py').read_bytes()
BUILD='e4ed20c7c3f9eca699ef716888e512b060a004ff'
FREEZE='d20db094296cec16b0109424dd8697887fd7b742'
PAID='2ab459c72a5a33929ab8b12dd72dc1126917956a'
encode,sha=obs.encode,obs.sha
def read(name):
    raw=(HERE/name).read_bytes()
    if name.endswith('.xz'):raw=lzma.decompress(raw)
    return json.loads(raw)
def write(name,obj):
    data=(obj if isinstance(obj,str) else encode(obj)).encode()
    if name.endswith('.xz'):data=lzma.compress(data,preset=4)
    (HERE/name).write_bytes(data)
def pin():
    assert len(SOURCE)==SIZE and sha(SOURCE)==SHA
    for name in ('agent_v10.py','agent_v10.json','agent.py','dist/agent.py',
                 'analysis/v10/audit.json','analysis/v10/gates.json','analysis/v10-paid/evidence.json.xz',
                 'analysis/v10-paid/results.json','analysis/v10-paid/paired.csv','analysis/v10-paid/verify.py'):
        path=FORK/name
        raw=path.read_bytes()
        rev=FREEZE if name.startswith('agent_v10') else PAID if '/v10-paid/' in name else BUILD
        assert not path.is_symlink() and subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)==raw
        if name in ('agent_v10.py','agent.py','dist/agent.py'):assert raw==SOURCE
    ref=read('../v10-paid/results.json')
    assert ref['freeze']==FREEZE and ref['sha256']==SHA and ref['overall']['v10']['passed']==279
    assert ref['evidence_sha256']==sha((HERE.parent/'v10-paid/evidence.json.xz').read_bytes())
    return dict(build=BUILD,freeze=FREEZE,paid=PAID,sha256=SHA,bytes=SIZE,evidence=ref['evidence_sha256'])

def dependencies():
    prev=obs.old.predecessor.o
    with patch.object(prev,'SOURCE',SOURCE),patch.object(prev,'pin',pin):
        return prev.dependencies()

def inputs():
    trials={r['result']['task']:r for r in read('../v10-paid/evidence.json.xz')['records']}
    assert len(trials)==540
    for c in p.panel.schedule():
        yield c,trials.pop(c['task'])
    assert not trials

if __name__=='__main__':
    assert __debug__
    print(pin())
    write('dependencies.json',dependencies())
