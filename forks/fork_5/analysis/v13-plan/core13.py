"""Use the v12 implementation and frozen synthetic instruments."""
from pathlib import Path
import sys, subprocess, json, lzma, csv, io, re, ast
from collections import Counter, defaultdict
from copy import deepcopy
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v12')]
import exercise12 as ex
from exercise12 import plan,base,check,independent,SELECTED
lab=plan.study
terms=check.ex.plan.MODULES['terms']
FORK=HERE.parents[1]
ROOT=FORK.parents[1]
BUILD='f93c9d528317a0f95f532a5eca620677fe00c9f6'
FREEZE='4f00ca33ec554310d3c852b5851583659183705d'
SHA='c6fb1f4a1736df9ee4b3a1426c406647f1aa4fbc087bdd6b945bf1de2fc57901'
SOURCE=(FORK/'agent_v12.py').read_bytes()
sha,encode,normalize=base.sha,base.encode,check.d.e.normalized
def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    return json.loads(data)
def write(name,obj):
    data=(obj if isinstance(obj,str) else encode(obj)).encode()
    if name.endswith('.xz'):data=lzma.compress(data,preset=3)
    (HERE/name).write_bytes(data)
def pin():
    assert len(SOURCE)==861743 and sha(SOURCE)==SHA
    for name in ('agent_v12.py','agent_v12.json','agent.py','dist/agent.py',
                 'analysis/v12/behavior.json','analysis/v12/independent.json','analysis/v12/gates.json',
                 'analysis/v12/audit.json','analysis/v12-plan/study.json.xz','analysis/v12-plan/panels.json.xz',
                 'analysis/v11-plan/questions.csv','analysis/v10-paid/evidence.json.xz'):
        path=FORK/name
        raw=path.read_bytes()
        assert not path.is_symlink() and subprocess.check_output(['git','show',FREEZE+':./'+name],cwd=FORK)==raw
        if name.endswith('.py'):assert raw==SOURCE
    rec=read('../../agent_v12.json')
    assert rec['build_commit']==BUILD and rec['artifact']['sha256']==SHA and rec['gates']['ok']
    assert read('../v10-paid/results.json')['evidence_sha256']==sha(raw)
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA,paid=sha(raw))
def inventory():
    prev=base.obs.old.predecessor.o
    with patch.object(prev,'SOURCE',SOURCE),patch.object(prev,'pin',pin):
        return prev.dependencies()
if __name__=='__main__':
    assert __debug__
    data=inventory()
    assert len(data['functions'])==1126
    print(data['control'],len(data['fields']))
    write('dependencies.json.xz',data)
