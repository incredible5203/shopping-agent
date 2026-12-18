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

PLAN = 'fd8ac64c5f704862acd380c338f55e7ad0049a56'
SHA = 'a606f7568c9fac7fa21a077067a3531e44aaa109a16533c462b034038acd161e'
FILES = ('gates.json','refresh.json','allowlist.json','audit.json','checks.json','panel.json','preserved.json',
         'exercise8.py','extra8.py','additional.json','compare.py','verify.py')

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
    assert not path.is_symlink() and len(data)==848776<900000 and digest(data)==SHA
    builder.use_line('fork_5')
    tree = ast.parse(text)
    assert not builder.security(tree)+builder.dunder_strings(tree)+builder.identities(text)+builder.explanatory_text(text)
    assert not builder.new_identity(tree)[0]
    gate,audit = read('gates.json'),read('audit.json')
    assert gate['ok'] and gate['agent_main'] and gate['size_ok']
    assert gate['artifact_bytes']==audit['bytes']==len(data)
    assert gate['artifact_sha256']==audit['sha256']==SHA
    assert audit['reference']==digest((FORK/'agent_v0.py').read_bytes())
    assert audit['reachable']==audit['total'] and len(audit['comparisons'])==audit['peers']
    assert sum(len(row['paths']) for row in audit['comparisons'])==audit['paths']
    assert not any(audit[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    delta = audit['since_v7']
    assert not any(delta[k] for k in ('removed','newly_dead','unreachable'))
    assert delta['reference']==digest((FORK/'agent_v7.py').read_bytes())
    assert delta['reference']==read('../../agent_v7.json')['artifact']['sha256']
    extra_peer=read('refresh.json')
    assert extra_peer['candidate']==SHA and max(extra_peer['structural_jaccard'],extra_peer['prompt_jaccard'])<=builder.SIMILARITY_CEILING
    assert any(extra_peer['peer'] in r['paths'] and extra_peer['sha256']==r['sha256'] for r in audit['comparisons'])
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
    plan = read('../v8-plan/summary.json')
    assert delta['changed']==read('../v8-plan/comparison.json')['changed']
    assert delta['changed']==sorted(checks['entrypoint']) and all(checks['entrypoint'].values())
    assert len(delta['changed'])==9 and len(checks['matched_records'])==57
    assert checks['summary']==plan['stores'][checks['plan']]
    assert checks['summary']['outcomes']==dict(pay=13,leave=43,open=1)
    assert len(extra['stores'])==25 and len(extra['pages'])==7 and extra['summary']==dict(pay=10,leave=15)
    assert len(checks['limits']['receipts'])==13 and len(checks['notices']['cases'])==17
    assert panel['matched']==8091 and panel['summary'].keys()==plan['panel'].keys()
    for driver,group in panel['summary'].items():
        assert {k:v for k,v in group.items() if k!='digest'}==plan['panel'][driver][checks['plan']]['all']
    assert panel['summary']['resume']['verdicts']==dict(correct_order=899,correct_decline=180)
    assert panel['summary']['prefix']['verdicts']==dict(correct_order=493,correct_decline=180,false_decline=406)
    assert old['stores']==79 and old['additional']==23 and old['boundaries']==46 and old['restored']==4
    for k in ('control','stores','additional','advice','boundaries','restored','store_records'):
        assert old[k]==read('../v8-plan/preserved.json')[k],k
    assert old['preserved']['checks']['matched']==89 and old['preserved']['proposals']['matched']==1079
    assert old['preserved']['previous']['matched']==184
    assert old['preserved']['previous']['earlier']==read('../v6/preserved.json')['earlier']
    for v in range(8):
        for suffix in ('py','json'):
            prev = FORK/f'agent_v{v}.{suffix}'
            assert original(PLAN,prev)==prev.read_bytes()
    subprocess.run(['git','diff','--quiet',PLAN,'--','forks/fork_5/analysis/v8-plan',
                    'forks/fork_5/update-plan-agent-v8-Codex-2026-12-18.md'],check=True,cwd=ROOT)
    if source=='agent_v8.py':
        record = read('../../agent_v8.json')
        assert record['version']==8 and record['artifact']==dict(bytes=len(data),sha256=SHA)
        assert record['source']['same_bytes_as_artifact'] and record['source']['sha256']==SHA
        assert record['source']['path']=='forks/fork_5/agent.py'
        assert (ROOT/record['version_file']).resolve()==path
        assert (ROOT/record['gates']['report']).resolve()==HERE/'gates.json'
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
        out = subprocess.check_output([sys.executable,'-IB',str(HERE/'exercise8.py'),suite,'--source',source],cwd=ROOT)
        assert out==(HERE/(suite+'.json')).read_bytes(),suite
        print('Reproduced',suite,flush=True)
    print('Verified',source,len(data),digest(data))

if __name__=='__main__':
    assert __debug__
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',choices=('agent_v8.py','agent.py','dist/agent.py'),default='agent_v8.py')
    parser.add_argument('--full',action='store_true')
    parser.add_argument('--live',action='store_true')
    args = parser.parse_args()
    verify(args.source,args.full,args.live)
