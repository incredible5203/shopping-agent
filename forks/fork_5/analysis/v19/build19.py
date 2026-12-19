"""Pin the decision, compare the released source and run both existing build gates."""
import ast
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'v19-race58')]
import retain58 as retained, trial, core19 as prior
from trial import FORK, ROOT, sha, ex

audit, gate9 = prior.build.audit, prior.build.gate9
PLAN = '16e07d0721d7a1ce6ac12ea581c703f59d6c6d75'
PREVIOUS = trial.SHA
SHA = '19c7d990e30505a47a127eb604d1e476ee7ceb2b67cb4551ac0e21adc50f3508'
SIZE = 899909
SOURCES = ('agent.py','dist/agent.py','agent_v19.py')

def source(name):
    assert name in SOURCES
    target = FORK/name
    data = target.read_bytes()
    assert not target.is_symlink() and len(data)==SIZE<900000 and sha(data)==SHA
    return data.decode()

def git(rev,path):
    return subprocess.check_output(['git','show',rev+':'+str(path.relative_to(ROOT))],cwd=ROOT)

def predecessor():
    # The two mutable paths now hold the release. Read their original bytes at the decision.
    assert len(trial.SOURCE)==894177 and sha(trial.SOURCE)==PREVIOUS
    for name in prior.build.SOURCES:
        assert git(PLAN,FORK/name)==git(prior.FREEZE,FORK/name)==trial.SOURCE
    assert git(prior.FREEZE,FORK/'agent_v18.json')==(FORK/'agent_v18.json').read_bytes()
    record = prior.read('../../agent_v18.json')
    assert record['build_commit']==prior.BUILD and record['gates']['ok']
    assert record['artifact']==dict(bytes=len(trial.SOURCE),sha256=PREVIOUS)
    assert prior.read('../v18/behavior.json')['sha256']==PREVIOUS
    evidence = sha((HERE.parent/'v10-paid/evidence.json.xz').read_bytes())
    assert evidence==prior.read('../v10-paid/results.json')['evidence_sha256']
    control = dict(bytes=len(trial.SOURCE),sha256=PREVIOUS,freeze=prior.FREEZE,build=prior.BUILD,
                   paid=evidence,prior_public=sha((HERE.parent/'v15-plan/public.json.xz').read_bytes()))
    assert control==reference('compare')['control']
    return control

def reference(name):
    return json.loads((trial.HERE/'frozen-tests'/(name+'.json')).read_bytes())

def stages():
    summary = json.loads((trial.HERE/'summary.json').read_bytes())
    sizes = {}
    for step in ('v18','DHK','MHK','CIWB','FHI','UHKJL','RKJL',retained.SELECTED):
        code = trial.variant(step)
        raw = code.encode()
        assert len(raw)<900000
        compile(code,'<measurement>','exec')
        sizes[step] = dict(bytes=len(raw),sha256=sha(raw))
        assert all(summary['arms'][step][k]==v for k,v in sizes[step].items())
    assert sizes['v18']['sha256']==PREVIOUS and sha(raw)==retained.DIGEST
    before = '        self.observe(tool, observation)\n        after = self.rows.get(ident) or {}'
    after = '''        p = self.listed_price(ident)
        self.observe(tool, observation)
        if p is not None and self.reserved_at != self.cart_at and (self.listed_price(ident) or 0) > p:
            self.read_block_at = self.cart_at
        after = self.rows.get(ident) or {}'''
    assert code.count(before)==1 and code.replace(before,after)==source('agent.py')
    sizes['release'] = dict(bytes=SIZE,sha256=SHA)
    return sizes

def delta():
    def index(text):
        nodes,used,_ = audit.reachable(ast.parse(text))
        assert nodes.keys()==used
        return {k:ast.dump(v) for k,v in nodes.items()}
    old = index(trial.SOURCE)
    new = index(source('agent.py'))
    assert len(old)==1129 and len(new)==1130 and new.keys()-old.keys()=={'Request.choice_pair'}
    changed = sorted(k for k in new if new[k]!=old.get(k))
    assert changed==sorted(reference('compare')['changed']+['CartCheck.note_offer_change'])
    return dict(reference=PREVIOUS,changed=changed,unreachable=[])

def static(code):
    b = gate9.b
    b.use_line('fork_5')
    tree = ast.parse(code)
    assert not b.security(tree)+b.dunder_strings(tree)+b.identities(code)+b.explanatory_text(code)
    a = ex.load(code)
    models = json.loads((HERE/'allowlist.json').read_bytes())['models']
    assert {a.LIGHT,a.HEAVY,a.SPARE}<=set(models)
    assert a._Limits().spend_hard==.048855
    return dict(models=sorted({a.LIGHT,a.HEAVY,a.SPARE}),available=len(models),stages=stages(),changed=delta()['changed'])

def compare(report):
    assert report['sha256']==SHA and report['bytes']==SIZE
    report['since_v18'] = delta()
    assert not any(report[k] for k in ('new_matches','unparsed','changes_unreachable','newly_dead'))
    return report

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    assert sys.argv[1:] in (['gates'],['audit'],['source'])
    code = source('agent.py')
    if sys.argv[1]=='source':
        print(json.dumps(static(code),sort_keys=True,indent=1))
    elif sys.argv[1]=='gates':
        assert static(code)==json.loads((HERE/'source.json').read_bytes())
        dist = gate9.b.DIST
        assert not dist.is_symlink() and sha(dist.read_bytes()) in (SHA,PREVIOUS)
        dist.write_bytes(code.encode())
        with patch.object(gate9,'HERE',HERE):
            gate9.build()
        assert source('dist/agent.py')==code
    else:
        print(json.dumps(compare(audit.inspect()),sort_keys=True,indent=1))
