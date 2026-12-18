"""Reproduce the v5 controls, checksums and immutable source lineage offline."""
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
    path=FORK/('agent_v5.py' if frozen else 'agent.py')
    src=path.read_bytes()
    text=src.decode('utf-8')
    sha=digest(path)
    assert len(src)<900000 and not path.is_symlink()
    assert sha=='b0ec388ab84ecdeeb64386d80e57acf8da4c7717783bd5697dc2c95c91615b5d'
    tree=ast.parse(text)
    assert not builder.security(tree)+builder.dunder_strings(tree)+builder.identities(text)+builder.explanatory_text(text)
    assert not builder.new_identity(tree)[0]
    gate=read('build.json')
    assert gate['ok'] and gate['artifact_bytes']==len(src) and gate['artifact_sha256']==sha
    audit=read('audit.json')
    checks=read('checks.json')
    assert audit['sha256']==sha==checks['sha256']==read('raw.json')['client']['candidate']
    assert audit['reference']==digest(FORK/'agent_v0.py')==read('../../agent_v0.json')['artifact']['sha256']
    delta=audit['since_v4']
    assert delta['reference']==digest(FORK/'agent_v4.py')==read('../../agent_v4.json')['artifact']['sha256']
    assert not any(audit[k] for k in ('changes_unreachable','newly_dead','new_matches','unparsed'))
    assert not delta['unreachable'] and not delta['newly_dead']
    assert delta['changed']==checks['changed']==sorted(checks['entrypoint'])
    assert audit['reachable']==audit['total'] and len(audit['comparisons'])==audit['peers']
    assert checks['reference']==delta['reference']
    assert all(v for v in checks['entrypoint'].values())
    assert len(checks['alternate'])==12
    assert len(checks['controls'])==27 and len(checks['matched_records'])==184
    assert len(checks['revisions'])==15 and len(checks['rewind'])==8
    groups=('episodes','fresh','later','multi','extra','limits')
    assert sum(checks['preserved'][group]['cases'] for group in groups)==469
    assert all(not row.get('differs') for row in checks['preserved'].values())
    assert checks['totals']['all']==read('../v5-plan/summary.json')['all']['selected']
    prior='68996a044ee58598e0f5dab43ebb3ecc3d2f4feb'
    subprocess.run(['git','diff','--exit-code','--quiet',prior,'--','forks/fork_5/analysis/v5-plan',
                    'forks/fork_5/update-plan-agent-v5-Codex-2026-12-18.md'],cwd=ROOT,check=True)
    for ref in ('agent_v0','agent_v1','agent_v2','agent_v3','agent_v4'):
        for ext in ('.py','.json'):
            file=ref+ext
            assert subprocess.check_output(['git','show',prior+':forks/fork_5/'+file],cwd=ROOT)==(FORK/file).read_bytes()
    if frozen:
        version=read('../../agent_v5.json')
        assert version['version']==5 and version['artifact']['sha256']==version['source']['sha256']==sha
        assert version['source']['same_bytes_as_artifact'] and version['artifact']['bytes']==len(src)
        assert version['status']=='not submitted' and not version['paid_evaluations'] and not version['submissions']
        assert all(gate[k]==v for k,v in version['gates'].items() if k!='report')
        assert (ROOT/version['gates']['report']).resolve()==HERE/'build.json'
        assert (ROOT/version['version_file']).resolve()==path
        for file in ('agent.py','dist/agent.py',*('analysis/v5/'+name for name in (
                'build.json','audit.json','checks.json','raw.json','allowlist.json','exercise5.py','compare.py',
                'public_checks5.py','controls5.py','verify.py'))):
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
    result=subprocess.check_output(run+[str(HERE/'exercise5.py'),*args],cwd=ROOT)
    assert result==(HERE/'checks.json').read_bytes()
    if raw:
        result=subprocess.check_output(run+[str(HERE/'public_checks5.py'),*args],cwd=ROOT)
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
