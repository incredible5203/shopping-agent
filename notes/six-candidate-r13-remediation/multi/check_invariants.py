"""Read-only source, frozen-fixture and mandatory-policy preservation checks."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
METHODS={'agent.py':{'CandidateTable':['acquisition_priority','competitive','bounded_baskets'],'OptimizerEpisode':['ordered_proof_priority']},'alternate.py':{'FrontierLedger':['support_domains','frontier']}}


def digest(node):return hashlib.sha256(ast.dump(node,include_attributes=False).encode()).hexdigest()

def functions(raw):
    tree=ast.parse(raw);out={}
    for node in tree.body:
        if isinstance(node,ast.ClassDef):
            out[node.name]=node
            for child in node.body:
                if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef)):out[node.name+'.'+child.name]=child
    return out


def main():
    report={'control':'11fa34d','sources':{},'fixtures':{},'checks':[]}
    for filename,classes in METHODS.items():
        path='implementations/multi_optimizer/'+filename;p=ROOT/path;raw=p.read_bytes();oldraw=subprocess.check_output(['git','show','11fa34d:'+path],cwd=ROOT);new=functions(raw);old=functions(oldraw)
        row={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'control_sha256':hashlib.sha256(oldraw).hexdigest(),'policy_ast':digest(new['InferenceModelPolicy']),'policy_unchanged':digest(new['InferenceModelPolicy'])==digest(old['InferenceModelPolicy']),'native_methods':{}}
        for owner,names in classes.items():
            for name in names:
                key=owner+'.'+name;row['native_methods'][key]={'sha256':digest(new[key]),'unchanged':digest(new[key])==digest(old[key])}
        assert row['policy_unchanged'] and all(v['unchanged'] for v in row['native_methods'].values()) and len(raw)<900000
        report['sources'][path]=row
    for p in sorted((ROOT/'tests').glob('test_six_candidate_r13_multi*.py')):
        row={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
        if p.name!='test_six_candidate_r13_multi_boundaries.py':
            original=subprocess.check_output(['git','show','cd2bd37:'+str(p.relative_to(ROOT))],cwd=ROOT);row['frozen_unchanged']=original==p.read_bytes();assert row['frozen_unchanged']
        report['fixtures'][str(p.relative_to(ROOT))]=row
    report['checks']=['Both approved model-policy ASTs unchanged','Six native optional policy methods unchanged','Both sources below900000 UTF8 bytes','Two preimplementation MULTI fixtures exactly cd2bd37 bytes']
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
