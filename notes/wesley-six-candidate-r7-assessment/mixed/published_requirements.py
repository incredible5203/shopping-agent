"""All published R10--R13 requirements through delivered MIXED entrypoints.

Both whole accept/yes and whole answer records use exact runtime spans and
propositions; answer is a property role, not the MIXED purchase-consent role.
Only this new evidence directory is written; imported corpora are read-only.
"""
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path('/work/_tensor/oro/private/oro')
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P

CORPORA={10:'round10-06c1461',11:'round11-bc55fe9',12:'round12-6a2e845',13:'round13-ec62c34'}
ROWS=[]
for round_no,folder in CORPORA.items():
    path=ROOT/'notes/review-evidence/wesley-probes'/folder/f'heldout{round_no}.py'
    spec=importlib.util.spec_from_file_location(f'mixed_r7_h{round_no}',path)
    corpus=importlib.util.module_from_spec(spec);spec.loader.exec_module(corpus)
    for name,target in P.TARGETS['artifact'].items():
        for label in ('accept','answer'):
            for text,_ in corpus.CONDITION:
                result=P.cart(target,name,text,typed=True,clauses=[(text,label)])
                row={'round':round_no,'candidate':name,'label':label,'text':text,**result}
                ROWS.append(row)
                print(json.dumps({key:row[key] for key in ('round','candidate','label','text','bought','steps','error')},ensure_ascii=False),flush=True)

(OUT/'published-requirements.json').write_text(json.dumps(ROWS,indent=2,ensure_ascii=False)+'\n')
