"""Measure the working tree and build the standalone artifact using the shared gates."""
import ast
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v16-plan')]
import final16 as plan
from core16 import build15 as build, FORK, ROOT, ex, sha, read
audit,gate9=build.audit,build.gate9
PLAN='893551e057ee1e689297a25f03a4c38dc95119b0'
PREVIOUS=plan.SHA
SHA='3226de57fcfb47bd871d93b21b5a0cbe333df6eb33336beb6483057fb62f1d76'
SIZE=883132
SOURCES=('agent.py','dist/agent.py','agent_v16.py')

def source(name):
    assert name in SOURCES
    target=FORK/name
    data=target.read_bytes()
    assert not target.is_symlink() and len(data)==SIZE<900000 and sha(data)==SHA
    return data.decode()

def stages():
    summary=read('summary.json')
    assert summary['selected']=='YVPT'
    sizes={}
    for step in ('v15','Y','V','YV','P','T','YVP',summary['selected']):
        code=plan.variant(step)
        raw=code.encode()
        assert len(raw)<900000
        compile(code,'<measurement>','exec')
        sizes[step]=dict(bytes=len(raw),sha256=sha(raw))
        assert summary['source'][step]==sizes[step]
    assert sizes['v15']['sha256']==PREVIOUS and raw==source('agent.py').encode()
    return sizes

def delta():
    def index(text):
        nodes,used,_=audit.reachable(ast.parse(text))
        assert nodes.keys()==used
        return {k:ast.dump(v) for k,v in nodes.items()}
    old=index((FORK/'agent_v15.py').read_bytes())
    new=index(source('agent.py'))
    assert len(old)==len(new)==1128 and old.keys()==new.keys()
    changed=sorted(k for k in new if new[k]!=old.get(k))
    assert changed==read('YVPT-compare.json.xz')['changed']
    return dict(reference=PREVIOUS,changed=changed,unreachable=[])

def static(code):
    b=gate9.b
    b.use_line('fork_5')
    tree=ast.parse(code)
    assert not b.security(tree)+b.dunder_strings(tree)+b.identities(code)+b.explanatory_text(code)
    a=ex.load(code)
    models=json.loads((HERE/'allowlist.json').read_bytes())['models']
    assert {a.LIGHT,a.HEAVY,a.SPARE}<=set(models)
    assert a._Limits().spend_hard==.048855
    return dict(models=sorted({a.LIGHT,a.HEAVY,a.SPARE}),available=len(models),stages=stages(),changed=delta()['changed'])

def compare():
    source('agent.py')
    report=audit.inspect()
    assert report['sha256']==SHA and report['bytes']==SIZE
    report['since_v15']=delta()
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
