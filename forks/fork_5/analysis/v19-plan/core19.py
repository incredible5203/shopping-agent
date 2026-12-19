"""Independent instruments for the frozen v18 investigation."""
from pathlib import Path
import sys
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v18')]
import build18 as build,exercise18 as lab,hold18,trial18,measure18,proof18,verify18
from core18 import (study16,hold16,verify16,FORK,ROOT,base,sha,ex,tests,stores,encode,normalize,challenge,patch,Counter,
                    deepcopy,json,subprocess,lzma,ast,csv,io,re,itertools,orders15,contacts15,probes15,
                    buildtests,verify15,cases17,hold17)
FREEZE='3cdf2da42bec30df55c21bd5153a97202220bd30'
BUILD='81be3025b3c0bc15ceb061d7b042724e54750a1e'
SHA=build.SHA
SOURCE=(FORK/'agent_v18.py').read_bytes()

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    return json.loads(data)
def write(name,obj):
    data=(obj if isinstance(obj,str) else encode(obj)).encode()
    if name.endswith('.xz'):data=lzma.compress(data,preset=3)
    (HERE/name).write_bytes(data)
def saved(name):
    return read(name+'.json.xz')

@lru_cache(maxsize=1)
def pin():
    assert sha(SOURCE)==SHA and len(SOURCE)==build.SIZE==894177
    for name in (*build.SOURCES,'agent_v18.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and subprocess.check_output(['git','show',FREEZE+':./'+name],cwd=FORK)==data
        if name in build.SOURCES:assert data==SOURCE
    rec=read('../../agent_v18.json')
    assert rec['build_commit']==BUILD and rec['artifact']==dict(bytes=len(SOURCE),sha256=SHA)
    assert rec['gates']['ok'] and read('../v18/behavior.json')['sha256']==SHA
    files=subprocess.check_output(['git','ls-tree','-r','--name-only',FREEZE,'--','analysis'],cwd=FORK).decode().splitlines()
    assert 'analysis/v18/behavior.json' in files
    subprocess.run(['git','diff','--quiet',FREEZE,'--',*files],cwd=FORK,check=True)
    evidence=sha((HERE.parent/'v10-paid/evidence.json.xz').read_bytes())
    assert evidence==read('../v10-paid/results.json')['evidence_sha256']
    return dict(bytes=len(SOURCE),sha256=SHA,freeze=FREEZE,build=BUILD,paid=evidence,
                prior_public=sha((HERE.parent/'v15-plan/public.json.xz').read_bytes()))
def inventory():
    o=base.obs.old.predecessor.o
    with patch.object(o,'SOURCE',SOURCE),patch.object(o,'pin',pin):return o.dependencies()
if __name__=='__main__':
    assert __debug__
    deps=inventory()
    print(deps['control'],len(deps['functions']),len(deps['fields']))
    write('dependencies.json.xz',deps)
