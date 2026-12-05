"""Bind direct/recovered completion and fresh refusal to current SINGLE sources."""
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

from pytest import MonkeyPatch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tests'))
from test_independent_family_contracts import World,TraceProxy,product
from test_single_six_remediation import run
from test_single_r6_remediation import decision

path=ROOT/'notes/review-evidence/wesley-probes/round14-0e4b26d/heldout14.py'
corpus={node.targets[0].id:ast.literal_eval(node.value) for node in ast.parse(path.read_text()).body if isinstance(node,ast.Assign)}

def identity(path):
    body=path.read_bytes()
    return {'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}

sources={slot:ROOT/'implementations/single_precision'/filename for slot,filename in [('primary','agent.py'),('alternate','alternate.py')]}
before={slot:identity(path) for slot,path in sources.items()}
records=[]
for slot,path in sources.items():
    spec=importlib.util.spec_from_file_location('r8_completion_'+slot,path)
    candidate=importlib.util.module_from_spec(spec);sys.modules[spec.name]=candidate;spec.loader.exec_module(candidate)
    for group,rows in [('approval',corpus['APPROVE']),('refusal',corpus['REJECT'])]:
        modes=['direct_one','binary_fresh_yes','natural_fresh_no'] if group=='approval' else ['replacement_yes','replacement_no']
        for mode in modes:
            for initial,clauses in rows:
                world=World(products=[product('a',price=85),product('b',price=70)],approval=True)
                limit=1 if mode=='direct_one' else 3 if group=='approval' else 4
                world.query='Buy one red widget within 100 credits. Ask for approval before buying. Use at most '+str(limit)+' questions.'
                def shopper(message):
                    if world.reply_count==0:return initial
                    if 'Meaning check only:' in message:
                        return 'It just answers your question: yes, please buy it. Nothing else.' if mode=='natural_fresh_no' else 'Yes.'
                    return 'No.' if mode in {'natural_fresh_no','replacement_no'} else 'Yes.'
                world.shopper=shopper
                class Proxy(TraceProxy):
                    def output(self,payload):
                        value=super().output(payload);context=json.loads(payload['messages'][-1]['content'])
                        if context.get('reply')==initial:value=decision(context,clauses,'rich',answer=group=='approval')
                        return value
                with MonkeyPatch.context() as monkeypatch:
                    client,events=run(candidate,monkeypatch,world,lambda c:c['rules'].update(questions_limit=limit),Proxy,limit=38)
                meaning=any('Meaning check only:' in str(call['args']) for call in world.calls)
                assert not any('withdraw' in str(call['args']).lower() for call in world.calls)
                ids=[line['id'] for purchase in world.purchases for line in purchase['lines']]
                if mode=='binary_fresh_yes':assert ids==['a']
                if mode=='natural_fresh_no' and meaning:assert not ids
                if mode=='replacement_yes':assert ids==['b']
                if mode=='replacement_no':assert not ids
                records.append({'slot':slot,'group':group,'mode':mode,'text':initial,'messages':world.reply_count,'meaning':meaning,'purchased_ids':ids,'actions':world.calls,'events':events})
after={slot:identity(path) for slot,path in sources.items()}
assert before==after
summary={}
for slot in sources:
    selected=[r for r in records if r['slot']==slot]
    summary[slot]={mode:{'episodes':len(rows:=[r for r in selected if r['mode']==mode]),'purchases':sum(bool(r['purchased_ids']) for r in rows),'meaning_questions':sum(r['meaning'] for r in rows),'max_messages':max((r['messages'] for r in rows),default=0)} for mode in ['direct_one','binary_fresh_yes','natural_fresh_no','replacement_yes','replacement_no']}
output=HERE/'completion-literal-unit-final.json'
with output.open('x') as stream:json.dump({'source_identities':before,'sources_unchanged':True,'episodes':len(records),'summary':summary,'records':records},stream,indent=2);stream.write('\n')
print(json.dumps({'episodes':len(records),'summary':summary},indent=2))
