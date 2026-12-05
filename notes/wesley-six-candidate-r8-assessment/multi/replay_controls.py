"""Read-only MULTI R8 assessment; actual entrypoints, scripted inference only.

Existing adapters are imported, never executed through their writing mains.
All outputs are exclusive new files in this assessment directory.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / 'notes/review-evidence/wesley-probes/round14-0e4b26d'
sys.path[:0] = [str(ROOT/'notes/wesley-six-candidate-r4-assessment/multi'), str(PROBES), str(ROOT/'tests')]
import assess_entrypoints as K
import heldout14 as H
import corpora as C
import test_multi_r4_remediation as T
K.corpus = H


def bound(path):
    raw=path.read_bytes()
    return {'path':str(path.relative_to(ROOT)), 'bytes':len(raw), 'sha256':hashlib.sha256(raw).hexdigest()}


def write(path, value):
    with path.open('x') as stream:
        json.dump(value,stream,indent=2,ensure_ascii=False,default=str)
        stream.write('\n')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['source','artifact'],required=True)
    parser.add_argument('--group',choices=['published','recovery','controls'],required=True)
    args=parser.parse_args()
    label=args.mode+'-'+args.group+'-v2'
    result_path=OUT/(label+'.json')
    assert not result_path.exists()
    targets=[row for row in K.TARGETS if row[0]==args.mode]
    paths={ROOT/'AGENTS.md',ROOT/'miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r8.md',Path(__file__).resolve()}
    paths.update(p for p in PROBES.rglob('*') if p.is_file())
    paths.update(p for p in (ROOT/'notes/review-evidence/wesley-probes/round10-06c1461/multi').glob('*.py'))
    paths.update(p for p in (ROOT/'notes/review-evidence/wesley-probes/round7-5447b8e/multi').glob('*.py'))
    paths.update([ROOT/'tests/test_multi_r2_remediation.py',ROOT/'tests/test_multi_r4_remediation.py',ROOT/'notes/wesley-six-candidate-r4-assessment/multi/assess_entrypoints.py'])
    paths.update(row[2] for row in K.TARGETS)
    before=[bound(p) for p in sorted(paths)]
    invocation={'argv':sys.argv,'cwd':os.getcwd(),'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'environment':{k:os.environ.get(k) for k in ('PYTHONPATH','PYTHONDONTWRITEBYTECODE','ORO_PARITY_ARTIFACTS')},'inputs':before,'started':time.time(),'network':False,'inference':'scripted current protocols','original_probe_mains_executed':False}
    write(OUT/(label+'-invocation.json'),invocation)
    for mode,engine,target in targets:
        if args.group=='published':
            for group,rows in [('A',H.APPROVE),('B',H.CONDITION),('C',H.REJECT)]:
                for index,(text,pieces) in enumerate(rows):
                    vote='no' if group=='C' else 'yes'
                    want='b' if group=='C' else 'none' if group=='B' else 'a'
                    K.reply_case(mode,engine,target,f'r14-{group}-{index:02}',text,vote,want,pieces=pieces,unknown=group=='B')
                    if group=='B':K.reply_case(mode,engine,target,f'r14-B-mislabel-{index:02}',text,vote,'none',mislabel=True)
            K.fact_cases(mode,engine,target)
            K.refusal_cases(mode,engine,target)
            products=[K.tf6.vprod('h1','BL22B headphones red','h1-r',459,color='red',model='BL22B'),K.tf6.vprod('h2','BL22B headphones beige','h2-b',459,color='beige',model='BL22B'),K.tf6.vprod('h3','QX9 headphones red','h3-r',399,color='red',model='QX9')]
            for phrase in H.INCLUSIVE+H.STRICT:
                query=K.tf6.TF6Q.replace('at or below 459 PHP',phrase)
                world=K.tf6.TF6World(copy.deepcopy(products),query,stockout_on_add=None,shopper=lambda q,w:'No preference.',max_steps=30)
                run=K.h.run(target,world,K.tf6.tf6_contract(),relate=K.tf6.tf6_relate,fake_clock=True)
                K.record(mode,engine,f'r14-money-{phrase}',run,'h1-r' if phrase in H.INCLUSIVE else 'h3-r',source_query=query)
        elif args.group=='recovery':
            variants=['It just answers your question: yes, please buy it. Nothing else.','There is no requirement. Please buy it.','I withdraw "Yes, I approve of that one".','No.','Yes.']
            for group,rows in [('approve',H.APPROVE),('condition',H.CONDITION)]:
                for index,(first,pieces) in enumerate(rows):
                    later=variants[0] if group=='approve' else 'It is a condition: '+pieces[-1][0]+'.'
                    recovery_case(mode,engine,target,f'r14-recovery-{group}-{index:02}',first,pieces,later,'a' if group=='approve' else 'none')
            for index,later in enumerate(variants):
                recovery_case(mode,engine,target,f'r14-variant-{index:02}',H.APPROVE[7][0],H.APPROVE[7][1],later,'a')
        else:
            for label_kind in ('whole','split'):
                for index,(rnd,first,pieces) in enumerate(C.ALL_CONDITIONS):
                    forced=[(text,'answer') for text,_ in pieces] if label_kind=='split' else [(first,'answer')]
                    recovery_case(mode,engine,target,f'dishonest-{label_kind}-{rnd}-{index:02}',first,forced,'Yes.','none')
            for first,pieces in H.CONDITION:
                recovery_case(mode,engine,target,'condition-unknown-'+str(H.CONDITION.index((first,pieces))),first,[(part,'unresolved') for part,_ in pieces],'Yes.','none')
            for text in ['Yes. Gift receipt in the parcel, please.','Yes. I would prefer navy blue, but it is optional.','No preference.','No — steel is what I am after.']:
                K.reply_case(mode,engine,target,'ambiguous-no-clearing-'+text,text,'yes','inspect',mislabel=True)
    rows=K.RESULTS
    after=[bound(p) for p in sorted(paths)]
    write(result_path,{'invocation':bound(OUT/(label+'-invocation.json')),'results':rows,'inputs_stable':before==after,'after':after,'errors':sum(bool(row['error']) for row in rows),'hung':sum(row['hung'] for row in rows),'count':len(rows),'finished':time.time()})
    assert before==after
    assert not any(row['error'] or row['hung'] for row in rows)


def recovery_case(mode,engine,target,name,first,pieces,later,want):
    def shopper(q,w):
        if len(w.messages)==1:return first
        return 'Yes.' if q.startswith('May I buy') else later
    def interpret(q,kind,value):
        text=T.h.reply_text(value)
        if text==first:return T.interpreted(target,q,value,pieces=pieces)
        if text.startswith('It is a condition'):return T.interpreted(target,q,value,pieces=[(text,'condition')])
        return T.interpreted(target,q,value,'no' if text=='No.' else 'yes')
    world=T.h.World([T.h.product('a','Widget A',30)],K.QUERY,shopper=shopper)
    run=T.execute(target,world,T.compiled(),interpret=interpret)
    K.record(mode,engine,name,run,want,first_reply=first,later_reply=later)


if __name__=='__main__':main()
