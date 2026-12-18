"""Reproduce the v4 controls, checksums and immutable source lineage offline."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
ROOT=FORK.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'forks/fork_1')]
import build_fork as builder

def read(name):
    return json.loads((HERE/name).read_bytes())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(frozen,raw):
    builder.use_line('fork_5')
    path=FORK/('agent_v4.py' if frozen else 'agent.py')
    src=path.read_bytes()
    text=src.decode('utf-8')
    sha=digest(path)
    assert len(src)<900000 and not path.is_symlink()
    tree=ast.parse(text)
    assert not builder.security(tree)+builder.dunder_strings(tree)+builder.identities(text)+builder.explanatory_text(text)
    assert not builder.new_identity(tree)[0]
    gate=read('build.json')
    assert gate['ok'] and gate['artifact_bytes']==len(src) and gate['artifact_sha256']==sha
    audit=read('audit.json')
    checks=read('checks.json')
    assert audit['sha256']==sha==checks['sha256']==read('raw.json')['client']['candidate']
    assert audit['reference']==digest(FORK/'agent_v0.py')==read('../../agent_v0.json')['artifact']['sha256']
    delta=audit['since_v3']
    assert delta['reference']==digest(FORK/'agent_v3.py')==read('../../agent_v3.json')['artifact']['sha256']
    assert not any(audit[k] for k in ('changes_unreachable','newly_dead','new_matches','unparsed'))
    assert not delta['unreachable'] and not delta['newly_dead']
    assert delta['changed']==checks['changed'] and not checks['missing_from_entrypoint']
    assert audit['reachable']==audit['total'] and len(audit['comparisons'])==audit['peers']
    assert checks['reference']==delta['reference']
    assert checks['entrypoint']['episodes']['v4']['requests']==358
    assert checks['entrypoint']['episodes']['v4']['contacts']==33
    assert checks['entrypoint']['fresh']['cases']==103
    assert len(checks['entrypoint']['multi']['purchases'])==5
    assert checks['entrypoint']['extra']['cases']==29
    assert checks['entrypoint']['limits']['cases']==7
    assert checks['entrypoint']['later']['v4']['requests']==1432
    assert checks['entrypoint']['later']['v4']['contacts']==134
    assert checks['entrypoint']['later']['cases']==222 and len(checks['branches'])==37
    prior='4ad9022f4acc3e6aec1c51bf0d7de9893c46f0db'
    for ref in ('agent_v0','agent_v1','agent_v2','agent_v3'):
        for ext in ('.py','.json'):
            file=ref+ext
            assert subprocess.check_output(['git','show',prior+':forks/fork_5/'+file],cwd=ROOT)==(FORK/file).read_bytes()
    if frozen:
        version=read('../../agent_v4.json')
        assert version['version']==4 and version['artifact']['sha256']==version['source']['sha256']==sha
        assert version['source']['same_bytes_as_artifact'] and version['artifact']['bytes']==len(src)
        assert version['status']=='not submitted' and not version['paid_evaluations'] and not version['submissions']
        assert all(gate[k]==v for k,v in version['gates'].items() if k!='report')
        assert (ROOT/version['gates']['report']).resolve()==HERE/'build.json'
        assert (ROOT/version['version_file']).resolve()==path
        for file in ('agent.py','dist/agent.py',*('analysis/v4/'+name for name in (
                'build.json','audit.json','checks.json','raw.json','allowlist.json','exercise4.py','compare.py',
                'public_checks4.py','verify.py'))):
            ref=version['build_commit']+':forks/fork_5/'+file
            built=subprocess.check_output(['git','show',ref],cwd=ROOT)
            assert built==(src if file in ('agent.py','dist/agent.py') else (FORK/file).read_bytes())
        for md in (FORK/'README.md',HERE/'README.md'):
            for link in re.findall(r'\]\(([^)#]+)',md.read_text()):
                if not link.startswith('https://'):
                    assert (md.parent/link).is_file(),link
    else:
        assert src==(FORK/'dist/agent.py').read_bytes()
    args=['--frozen'] if frozen else []
    run=[sys.executable,'-IB']
    result=subprocess.check_output(run+[str(HERE/'exercise4.py'),*args],cwd=ROOT)
    assert result==(HERE/'checks.json').read_bytes()
    if raw:
        result=subprocess.check_output(run+[str(HERE/'public_checks4.py'),*args],cwd=ROOT)
        assert result==(HERE/'raw.json').read_bytes()
        print('Reproduced public client controls, receipts and messages',read('raw.json')['messages']['all'])
    print('Verified',path.name,len(src),sha)

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',action='store_true')
    parser.add_argument('--working',action='store_true')
    args=parser.parse_args()
    verify(not args.working,args.raw)
