"""Reproduce the v2 controls, checksums and immutable source lineage offline."""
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
    path=FORK/('agent_v2.py' if frozen else 'agent.py')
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
    assert audit['sha256']==sha==checks['sha256']==read('client.json')['candidate']
    assert audit['reference']==digest(FORK/'agent_v0.py')==read('../../agent_v0.json')['artifact']['sha256']
    delta=audit['since_v1']
    assert delta['reference']==digest(FORK/'agent_v1.py')==read('../../agent_v1.json')['artifact']['sha256']
    assert not any(audit[k] for k in ('changes_unreachable','newly_dead','new_matches','unparsed'))
    assert not delta['unreachable'] and not delta['newly_dead']
    assert delta['changed']==checks['changed'] and not checks['missing_from_entrypoint']
    assert audit['reachable']==audit['total'] and len(audit['comparisons'])==audit['peers']
    if frozen:
        version=read('../../agent_v2.json')
        assert version['version']==2 and version['artifact']['sha256']==version['source']['sha256']==sha
        assert version['source']['same_bytes_as_artifact'] and version['artifact']['bytes']==len(src)
        assert version['status']=='not submitted' and not version['paid_evaluations'] and not version['submissions']
        assert all(gate[k]==v for k,v in version['gates'].items() if k!='report')
        assert (ROOT/version['gates']['report']).resolve()==HERE/'build.json'
        assert (ROOT/version['version_file']).resolve()==path
        for file in ('agent.py','dist/agent.py','analysis/v2/build.json','analysis/v2/audit.json','analysis/v2/checks.json'):
            ref=version['build_commit']+':forks/fork_5/'+file
            built=subprocess.check_output(['git','show',ref],cwd=ROOT)
            assert built==(src if file.endswith('.py') else (FORK/file).read_bytes())
        for md in (FORK/'README.md',HERE/'README.md'):
            for link in re.findall(r'\]\(([^)#]+)',md.read_text()):
                if not link.startswith('https://'):
                    assert (md.parent/link).is_file(),link
    else:
        assert src==(FORK/'dist/agent.py').read_bytes()
    args=['--frozen'] if frozen else []
    run=[sys.executable,'-IB']
    result=subprocess.check_output(run+[str(HERE/'exercise.py'),*args],cwd=ROOT)
    assert result==(HERE/'checks.json').read_bytes()
    if raw:
        assert subprocess.check_output(run+[str(HERE/'client.py'),*args],cwd=ROOT)==(HERE/'client.json').read_bytes()
        import exercise
        actual=exercise.normalized(exercise.observations.probe(exercise.load(path)))
        assert actual==read('../v1/observations.json') and not actual['unmatched_shapes']
        print('Reproduced public client controls and receipt totals',actual['totals'])
    print('Verified',path.name,len(src),sha)

if __name__=='__main__':
    assert __debug__
    parser=argparse.ArgumentParser()
    parser.add_argument('--raw',action='store_true')
    parser.add_argument('--working',action='store_true')
    args=parser.parse_args()
    verify(not args.working,args.raw)
