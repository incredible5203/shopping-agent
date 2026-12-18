"""Measure the working tree and build the standalone artifact using the shared gates."""
import ast
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import challenge14 as challenge
import core14
from challenge14 import plan, FORK, ex, amend, sha
from core14 import ROOT, read, prev
audit,gate9=prev.build.audit,prev.build.gate9
PLAN='8986296ae1cf61b758b8ebbd570128a0e0b4d032'
PREVIOUS=core14.SHA
TRIAL='484281de0cb78427975b60b7043cc47c230dcac282a020b43941629c8ed3504f'
SHA='a945c3f4791db0a8d8bf80d3ef832bf71f0a7e320ebdf0b0c65e882e229daf90'
SIZE=877172
SOURCES=('agent.py','dist/agent.py','agent_v14.py')

def source(name):
    assert name in SOURCES
    target=FORK/name
    data=target.read_bytes()
    assert not target.is_symlink() and len(data)==SIZE<900000 and sha(data)==SHA
    return data.decode()

def stages():
    summary=read('summary.json')
    assert summary['selected']==plan.CHOSEN
    sizes={}
    for step in ('v13','P','PS','PSQ','PSQID','PSQIDE',plan.CANDIDATE,plan.CHOSEN):
        code=plan.closed(step)
        raw=code.encode()
        assert len(raw)<900000
        compile(code,'<measurement>','exec')
        sizes[step]=dict(bytes=len(raw),sha256=sha(raw))
        assert summary['arms'][step]==sizes[step]
    assert sizes['v13']['sha256']==PREVIOUS and sizes[plan.CHOSEN]['sha256']==TRIAL
    for part in ('S','C','U','SCU'):
        data=amend(code,part).encode()
        sizes['build-'+part]=dict(bytes=len(data),sha256=sha(data))
    assert data==source('agent.py').encode()
    return sizes

def delta():
    def index(text):
        nodes,used,_=audit.reachable(ast.parse(text))
        assert nodes.keys()==used
        return {k:ast.dump(v) for k,v in nodes.items()}
    old=index((FORK/'agent_v13.py').read_bytes())
    new=index(source('agent.py'))
    assert len(old)==1126 and len(new)==1128 and old.keys()<new.keys()
    changed=sorted(k for k in new if new[k]!=old.get(k))
    assert changed==read('closed-probes.json.xz')['inventory']['changed']
    return dict(reference=PREVIOUS,changed=changed,unreachable=[])

def static(code):
    b=gate9.b
    b.use_line('fork_5')
    tree=ast.parse(code)
    assert not b.security(tree)+b.dunder_strings(tree)+b.identities(code)+b.explanatory_text(code)
    assert not b.new_identity(tree)[0]
    a=ex.load(code)
    models=json.loads((HERE/'allowlist.json').read_bytes())['models']
    assert {a.LIGHT,a.HEAVY,a.SPARE}<=set(models)
    assert a._Limits().spend_hard==.048855
    return dict(models=sorted({a.LIGHT,a.HEAVY,a.SPARE}),available=len(models),stages=stages(),changed=delta()['changed'])

def compare():
    source('agent.py')
    report=audit.inspect()
    assert report['sha256']==SHA and report['bytes']==SIZE
    report['since_v13']=delta()
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    return report

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    assert sys.argv[1:] in (['gates'],['audit'],['source'])
    code=source('agent.py')
    if sys.argv[1]=='source':
        print(json.dumps(static(code),sort_keys=True,indent=1))
    elif sys.argv[1]=='gates':
        assert static(code)==json.loads((HERE/'source.json').read_bytes())
        dist=gate9.b.DIST
        assert not dist.is_symlink() and sha(dist.read_bytes()) in (SHA,PREVIOUS)
        dist.write_bytes(code.encode())
        with patch.object(gate9,'HERE',HERE):
            gate9.build()
        assert source('dist/agent.py')==code
    else:
        print(json.dumps(compare(),sort_keys=True,indent=1))
