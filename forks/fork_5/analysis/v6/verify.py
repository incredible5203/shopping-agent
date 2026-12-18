"""Check the frozen lineage, build gates, exact planned behavior and regression records offline."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
sys.path.insert(0,str(ROOT/'forks/fork_1'))
import build_fork as builder

PLAN = 'f567ee48dceaa6f5c51f01cc88f5694ff0fa9919'
SHA = '575bbf8472335a2af0293a102944f2a4d66488eb178ec1a3db1d7ff7a87e11f1'
FILES = ('build.json','allowlist.json','audit.json','checks.json','panel.json','preserved.json',
         'exercise6.py','additions6.py','compare.py','verify.py')

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def read(name):
    return json.loads((HERE/name).read_bytes())

def original(revision,path):
    return subprocess.check_output(['git','show',revision+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def verify(source,full):
    path = FORK/source
    data = path.read_bytes()
    text = data.decode('utf-8')
    assert not path.is_symlink() and len(data)==832294<900000 and digest(data)==SHA
    builder.use_line('fork_5')
    tree = ast.parse(text)
    assert not builder.security(tree)+builder.dunder_strings(tree)+builder.identities(text)+builder.explanatory_text(text)
    assert not builder.new_identity(tree)[0]
    gate,audit = read('build.json'),read('audit.json')
    assert gate['ok'] and gate['agent_main'] and gate['size_ok']
    assert gate['artifact_bytes']==audit['bytes']==len(data)
    assert gate['artifact_sha256']==audit['sha256']==SHA
    assert audit['reference']==digest((FORK/'agent_v0.py').read_bytes())
    assert audit['reachable']==audit['total'] and len(audit['comparisons'])==audit['peers']
    assert sum(len(row['paths']) for row in audit['comparisons'])==audit['paths']
    assert not any(audit[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    delta = audit['since_v5']
    assert not any(delta[k] for k in ('removed','newly_dead','unreachable'))
    assert delta['reference']==digest((FORK/'agent_v5.py').read_bytes())
    assert delta['reference']==read('../../agent_v5.json')['artifact']['sha256']
    checks,panel,old = [read(name+'.json') for name in ('checks','panel','preserved')]
    assert checks['sha256']==panel['sha256']==old['sha256']==SHA
    assert checks['reference']==delta['reference']
    assert delta['changed']==sorted(checks['entrypoint']) and all(checks['entrypoint'].values())
    assert len(delta['changed'])==17 and len(checks['matched_records'])==89
    assert len(checks['extra'])==24 and len(checks['boundaries'])==13
    assert len(checks['revisions'])==29 and len(checks['attribution'])==17
    assert checks['summary']==read('../v6-plan/stress.json')['summary'][checks['plan']]
    assert checks['summary']['passed']==89 and not checks['summary']['losses']
    assert panel['matched']==1079 and panel['projections']==270 and panel['assignments']==2160
    assert panel['proposals']['eligible']['verdicts']==dict(correct_order=450,correct_decline=90)
    assert panel['proposals']['conflict']['verdicts']==dict(correct_decline=90,false_decline=449)
    assert old['matched']==184 and old['groups']==read('../v6-plan/preserve.json')['groups']
    assert old['earlier']==read('../v5/checks.json')['preserved']
    assert sum(old['earlier'][k]['cases'] for k in ('episodes','fresh','later','multi','extra','limits'))==469
    assert old['repeated']==78 and old['recoverable']==77 and old['messages']['matches_spoken_field']==1839
    for v in range(6):
        for suffix in ('py','json'):
            prev = FORK/f'agent_v{v}.{suffix}'
            assert original(PLAN,prev)==prev.read_bytes()
    subprocess.run(['git','diff','--quiet',PLAN,'--','forks/fork_5/analysis/v6-plan',
                    'forks/fork_5/update-plan-agent-v6-Codex-2026-12-18.md'],check=True,cwd=ROOT)
    if source=='agent_v6.py':
        record = read('../../agent_v6.json')
        assert record['version']==6 and record['artifact']==dict(bytes=len(data),sha256=SHA)
        assert record['source']['same_bytes_as_artifact'] and record['source']['sha256']==SHA
        assert record['source']['path']=='forks/fork_5/agent.py'
        assert (ROOT/record['version_file']).resolve()==path
        assert (ROOT/record['gates']['report']).resolve()==HERE/'build.json'
        assert all(gate[k]==v for k,v in record['gates'].items() if k!='report')
        assert record['status']=='not submitted' and not record['paid_evaluations'] and not record['submissions']
        for name in ('agent.py','dist/agent.py'):
            assert original(record['build_commit'],FORK/name)==data
        for name in FILES:
            assert original(record['build_commit'],HERE/name)==(HERE/name).read_bytes(),name
        for md in (FORK/'README.md',HERE/'README.md'):
            for link in re.findall(r'\]\(([^)#]+)',md.read_text()):
                if not link.startswith('https://'):assert (md.parent/link).is_file(),link
    else:
        assert data==(FORK/'agent.py').read_bytes()==(FORK/'dist/agent.py').read_bytes()
    for suite in (('checks','panel','preserved') if full else ('checks',)):
        out = subprocess.check_output([sys.executable,'-IB',str(HERE/'exercise6.py'),suite,'--source',source],cwd=ROOT)
        assert out==(HERE/(suite+'.json')).read_bytes(),suite
        print('Reproduced',suite,flush=True)
    print('Verified',source,len(data),digest(data))

if __name__=='__main__':
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',choices=('agent_v6.py','agent.py','dist/agent.py'),default='agent_v6.py')
    parser.add_argument('--full',action='store_true')
    args = parser.parse_args()
    verify(args.source,args.full)
