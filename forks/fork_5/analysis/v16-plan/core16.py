"""Independent instruments for the frozen v15 investigation."""
from pathlib import Path
import sys
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v15')]
import exercise15 as buildtests,build15,holdout15
from core15 import (FORK,ROOT,base,sha,ex,tests,stores,encode,normalize,challenge,patch,Counter,
                    deepcopy,json,subprocess,lzma,ast,csv,io,re,itertools)
import contacts15,orders15,probes15,boundaries15,moves15,verify15
FREEZE='30d6f123d71401847ccbe371563cfc5ca11f1c42'
BUILD='2280fe73b26fb060f2a5769245864216833fc85b'
SHA=build15.SHA
SOURCE=(FORK/'agent_v15.py').read_bytes()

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
    assert sha(SOURCE)==SHA and len(SOURCE)==build15.SIZE==878410
    for name in (*build15.SOURCES,'agent_v15.json'):
        path=FORK/name
        data=path.read_bytes()
        assert not path.is_symlink() and subprocess.check_output(['git','show',FREEZE+':./'+name],cwd=FORK)==data
        if name in build15.SOURCES:assert data==SOURCE
    rec=read('../../agent_v15.json')
    assert rec['build_commit']==BUILD and rec['artifact']==dict(bytes=len(SOURCE),sha256=SHA)
    assert rec['gates']['ok'] and read('../v15/behavior.json')['sha256']==SHA
    files=subprocess.check_output(['git','ls-tree','-r','--name-only',FREEZE,'--','analysis'],cwd=FORK).decode().splitlines()
    assert 'analysis/v15/behavior.json' in files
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
