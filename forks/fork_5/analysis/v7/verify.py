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

PLAN = '3e131c1471172b7b316f4af3cd024fa6b887dd2e'
SHA = '2db9f1e14fa37b78d51eff21e834889f2232fd70769132fb1fc317b9bce199e7'
FILES = ('build.json','allowlist.json','audit.json','checks.json','panel.json','preserved.json',
         'exercise7.py','additional.py','additional.json','compare.py','verify.py')

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def read(name):
    return json.loads((HERE/name).read_bytes())

def original(revision,path):
    return subprocess.check_output(['git','show',revision+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def verify(source,full,live):
    path = FORK/source
    data = path.read_bytes()
    text = data.decode('utf-8')
    assert not path.is_symlink() and len(data)==842685<900000 and digest(data)==SHA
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
    delta = audit['since_v6']
    assert not any(delta[k] for k in ('removed','newly_dead','unreachable'))
    assert delta['reference']==digest((FORK/'agent_v6.py').read_bytes())
    assert delta['reference']==read('../../agent_v6.json')['artifact']['sha256']
    if live:
        sys.path.insert(0,str(HERE))
        import compare
        live_rows = sorted((name,digest(raw)) for name,raw in compare.audit.files())
        checked = sorted((name,row['sha256']) for row in audit['comparisons'] for name in row['paths'])
        assert live_rows==checked, (set(live_rows)-set(checked),set(checked)-set(live_rows))
        print('Current peer inputs match',len(checked),flush=True)
    suites = ('checks','additional','panel','preserved')
    checks,extra,panel,old = [read(name+'.json') for name in suites]
    assert checks['sha256']==extra['sha256']==panel['sha256']==old['sha256']==SHA
    assert checks['reference']==delta['reference']
    plan = read('../v7-plan/summary.json')
    assert delta['changed']==read('../v7-plan/comparison.json')['changed']
    assert delta['changed']==sorted(checks['entrypoint']) and all(checks['entrypoint'].values())
    assert len(delta['changed'])==11 and len(checks['matched_records'])==79
    assert len(checks['boundaries'])==46 and len(checks['restored'])==4
    assert checks['summary']==plan['stores'][checks['plan']]
    assert checks['summary']['outcomes']==dict(pay=10,leave=67,open=2)
    assert len(extra['edits'])==20 and len(extra['stores'])==23 and extra['summary']==dict(pay=3,leave=20)
    assert panel['matched']==2157 and panel['summary']==plan['panel'][checks['plan']]
    assert panel['remaining']=={'equal minimum':26,'no detail group':24}
    assert panel['summary']['all']['verdicts']==dict(correct_order=849,correct_decline=180,false_decline=50)
    assert old['checks']==read('../v7-plan/preserved.json')['checks'] and old['checks']['matched']==89
    assert old['proposals']['matched']==1079 and old['proposals']['assignments']==2160
    assert old['previous']['matched']==184 and old['previous']['earlier']==read('../v6/preserved.json')['earlier']
    assert sum(old['previous']['earlier'][k]['cases'] for k in ('episodes','fresh','later','multi','extra','limits'))==469
    assert old['previous']['recoverable']==77 and old['previous']['messages']['matches_spoken_field']==1839
    for v in range(7):
        for suffix in ('py','json'):
            prev = FORK/f'agent_v{v}.{suffix}'
            assert original(PLAN,prev)==prev.read_bytes()
    subprocess.run(['git','diff','--quiet',PLAN,'--','forks/fork_5/analysis/v7-plan',
                    'forks/fork_5/update-plan-agent-v7-Codex-2026-12-18.md'],check=True,cwd=ROOT)
    if source=='agent_v7.py':
        record = read('../../agent_v7.json')
        assert record['version']==7 and record['artifact']==dict(bytes=len(data),sha256=SHA)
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
    for suite in (suites if full else ('checks','additional')):
        out = subprocess.check_output([sys.executable,'-IB',str(HERE/'exercise7.py'),suite,'--source',source],cwd=ROOT)
        assert out==(HERE/(suite+'.json')).read_bytes(),suite
        print('Reproduced',suite,flush=True)
    print('Verified',source,len(data),digest(data))

if __name__=='__main__':
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',choices=('agent_v7.py','agent.py','dist/agent.py'),default='agent_v7.py')
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--live',action='store_true')
    args = parser.parse_args()
    verify(args.source,args.full,args.live)
