"""Pin the candidate and the preserved offline instruments."""
from pathlib import Path
import sys, subprocess, json, lzma, csv, io, re, ast
from collections import Counter, defaultdict
from copy import deepcopy
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v13')]
import exercise13 as prev
from core13 import ex, base, check, lab, terms, normalize, sha, encode, FORK, ROOT
import panel9 as panel, stores9 as stores, raw9, probes13, exclusion13
from panel9 import p,h,d
BUILD='b72915e8882952d0207e3f675082a6d06b11347c'
FREEZE='3d0df0a5b4a90a9ac919166f17bbe628b198923a'
SHA='10e8446d2eab65b2ac18cd942e949a9884d69b1f73780951f25c14532809b5a4'
SOURCE=(FORK/'agent_v13.py').read_bytes()
def read(name):
    raw=(HERE/name).read_bytes()
    if name.endswith('.xz'):raw=lzma.decompress(raw)
    return json.loads(raw)
def write(name,obj):
    data=(obj if isinstance(obj,str) else encode(obj)).encode()
    if name.endswith('.xz'):data=lzma.compress(data,preset=3)
    (HERE/name).write_bytes(data)
def pin():
    assert len(SOURCE)==866701 and sha(SOURCE)==SHA
    for name in ('agent_v13.py','agent_v13.json','agent.py','dist/agent.py',
                 'analysis/v13/behavior.json','analysis/v13/exclusions.json.xz','analysis/v13/gates.json',
                 'analysis/v13/audit.json','analysis/v13-plan/regression.json.xz','analysis/v13-plan/crossed.json.xz',
                 'analysis/v9-plan/panel9.py','analysis/v9/panel.json','analysis/v10-plan/remaining.csv',
                 'analysis/v11-plan/events.csv','analysis/v10-paid/evidence.json.xz'):
        path=FORK/name
        raw=path.read_bytes()
        assert not path.is_symlink() and subprocess.check_output(['git','show',FREEZE+':./'+name],cwd=FORK)==raw
        if name in ('agent_v13.py','agent.py','dist/agent.py'):assert raw==SOURCE
    rec=read('../../agent_v13.json')
    assert rec['build_commit']==BUILD and rec['artifact']['sha256']==SHA and rec['gates']['ok']
    assert read('../v10-paid/results.json')['evidence_sha256']==sha(raw)
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA,paid=sha(raw))
def inventory():
    o=base.obs.old.predecessor.o
    with patch.object(o,'SOURCE',SOURCE),patch.object(o,'pin',pin):return o.dependencies()
if __name__=='__main__':
    assert __debug__
    deps=inventory()
    print(deps['control'],len(deps['functions']),len(deps['fields']))
    write('dependencies.json.xz',deps)
