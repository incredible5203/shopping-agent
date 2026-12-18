"""Immutable controls and frozen v14 instruments. All variants live only in memory."""
from pathlib import Path
import sys, subprocess, json, lzma, csv, io, re, ast, itertools
from collections import Counter, defaultdict
from copy import deepcopy
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v14')]
import exercise14 as tests,build14 as build,challenge14 as challenge
import core14,price14
from core14 import ex, base, check, lab, terms, normalize, sha, encode, FORK, ROOT, panel,p,h,d,stores,prev
BUILD='43a9d4d0da8f6eaba48608d8bc8a9d48083c37c2'
FREEZE='f297c4b41384884211c84053cf7eb405374fef83'
BASE='f8bbaced89601e7bf8b66b16c0b232c5bcd77ca7'
SHA='a945c3f4791db0a8d8bf80d3ef832bf71f0a7e320ebdf0b0c65e882e229daf90'
SOURCE=(FORK/'agent_v14.py').read_bytes()
RECEIPT='notes/submissions/fork5-v14-ridge-hot1-2026-12-18/receipt.json'
ID='06b25812-331d-7e61-8000-3d6eb3179e6f'
def read(name):
    raw=(HERE/name).read_bytes()
    if name.endswith('.xz'):raw=lzma.decompress(raw)
    return json.loads(raw)
def write(name,obj):
    data=(obj if isinstance(obj,str) else encode(obj)).encode()
    if name.endswith('.xz'):data=lzma.compress(data,preset=3)
    (HERE/name).write_bytes(data)
def pin():
    assert len(SOURCE)==877172 and sha(SOURCE)==SHA
    for name in (*build.SOURCES,'agent_v14.json','analysis/v14/audit.json','analysis/v14/behavior.json',
                 'analysis/v14-plan/effects.csv','analysis/v14-plan/twins.json.xz','analysis/v14-plan/reasons.json.xz',
                 'analysis/v14-plan/returns.json.xz','analysis/v14-plan/blocks.json.xz',
                 'analysis/v14/exercise14.py','analysis/v14/challenge14.py','analysis/v14-plan/regress14.py',
                 'analysis/v9-plan/panel9.py',*('analysis/v14/'+g+'.json.xz' for g in tests.GROUPS),
                 'analysis/v10-paid/evidence.json.xz'):
        path=FORK/name
        raw=path.read_bytes()
        assert not path.is_symlink() and subprocess.check_output(['git','show',FREEZE+':./'+name],cwd=FORK)==raw
        if name in build.SOURCES:assert raw==SOURCE
    rec=read('../../agent_v14.json')
    assert rec['build_commit']==BUILD and rec['artifact']['sha256']==SHA and rec['gates']['ok']
    assert read('../v10-paid/results.json')['evidence_sha256']==sha(raw)
    src=(ROOT/RECEIPT).read_bytes()
    assert src==subprocess.check_output(['git','show',BASE+':'+RECEIPT],cwd=ROOT)
    receipt=json.loads(src)
    assert receipt['local_sha256']==SHA and receipt['agent_version_id']==ID and receipt['agent_name']=='jasmine'
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA,paid=sha(raw),receipt=sha(src))
def inventory():
    o=base.obs.old.predecessor.o
    with patch.object(o,'SOURCE',SOURCE),patch.object(o,'pin',pin):return o.dependencies()
if __name__=='__main__':
    assert __debug__
    deps=inventory()
    print(deps['control'],len(deps['functions']),len(deps['fields']))
    write('dependencies.json.xz',deps)
