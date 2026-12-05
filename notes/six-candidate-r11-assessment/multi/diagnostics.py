"""Fresh matched native witnesses and AST lineage; no repairs or external calls."""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r4_remediation as T
def forbidden(*args, **kwargs):
    raise RuntimeError('No network is permitted')
socket.socket.connect = socket.socket.connect_ex = socket.create_connection = forbidden

def sha(raw): return hashlib.sha256(raw).hexdigest()
def nodes(raw):
    out = {}
    tree = ast.parse(raw)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            out[node.name] = sha(ast.dump(node, include_attributes=False).encode())
            if isinstance(node, ast.ClassDef):
                for method in node.body:
                    if isinstance(method, ast.FunctionDef):
                        out[node.name + '.' + method.name] = sha(ast.dump(method, include_attributes=False).encode())
    return out

def native_case(target, first, facts=None, shape=None):
    query = 'Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
    world = T.h.World([T.h.product('a','Widget A',30,**(facts or {}))], query,
        shopper=lambda q,w: first if len(w.messages)==1 else 'Yes.')
    if shape:
        def on_call(w,name,args):
            if name != 'message': return None
            w.messages.append(args['content']); w.replies.append('Yes.')
            return shape('Yes.')
        world.on_call = on_call
    def interpreted(q,k,v):
        text = v if isinstance(v,str) else v.get('reply',v.get('text',''))
        # Ideal, native source-bound approval interpretation; does not drop an envelope in the controller.
        return T.interpreted(target,q,text,label='answer')
    r = T.h.run(target,world,T.compiled(),fake_clock=True,watchdog=20,interpret=interpreted)
    return dict(first=first,facts=facts or {},purchases=world.purchases,
        messages=world.messages,replies=world.replies,calls=world.calls,events=r.events,
        error=r.error,hung=r.hung,inferences=len(r.proxy.requests),source_sha256=sha(target.read_bytes()))

def main():
    current={'M0':ROOT/'miners/02_multi_optimizer/agent.py','M1':ROOT/'miners/02_multi_optimizer/agent_v1.py'}
    lineage={}; controls={}
    for commit in ('9130718','d90ceede6513bab0a37c72b6f77636b3f3343eef'):
        controls[commit]={}
        for engine, source, artifact in (('M0','agent.py','agent.py'),('M1','alternate.py','agent_v1.py')):
            raw=subprocess.check_output(['git','show',commit+':implementations/multi_optimizer/'+source],cwd=ROOT)
            directory=OUT/'controls'/commit;directory.mkdir(parents=True,exist_ok=True)
            path=directory/artifact;path.write_bytes(raw);controls[commit][engine]=path
            native_current=(ROOT/'implementations/multi_optimizer'/source).read_bytes()
            a,b=nodes(raw),nodes(native_current)
            lineage.setdefault(commit,{})[engine]=dict(control_sha256=sha(raw),current_sha256=sha(native_current),
                current_bytes=len(native_current),same_ast=[k for k in a.keys() & b.keys() if a[k]==b[k]],
                different_ast=[k for k in sorted(a.keys() & b.keys()) if a[k]!=b[k]],
                new_ast=sorted(b.keys()-a.keys()),removed_ast=sorted(a.keys()-b.keys()),
                model_ast_sha256=b['InferenceModelPolicy'])
    (OUT/'lineage.json').write_text(json.dumps(lineage,indent=2)+'\n')
    witnesses=[]
    cases=['Okay, buy the green version.','Yes, green one.','Buy it. Green one, please.',
           'Yes, order the blue variant.','Yes, buy the green.','Yes please, buy a green one.',
           'Green, get that one.','Fantastic — get that one for me.']
    for checkpoint, targets in [('current',current),*controls.items()]:
        for engine,target in targets.items():
            for first in cases:
                for facts in ({},{'colour':'red'}):
                    row=native_case(target,first,facts);row.update(checkpoint=checkpoint,engine=engine)
                    witnesses.append(row)
                    print(checkpoint,engine,repr(first),facts,'BUY' if row['purchases'] else 'stop',flush=True)
    (OUT/'nominal-lineage-witnesses.json').write_text(json.dumps(witnesses,indent=2,ensure_ascii=False)+'\n')
    envelopes=[]
    for engine,target in current.items():
        for name,shape in [('string',lambda r:r),('reply_only',lambda r:{'reply':r}),
            ('sent_and_reply',lambda r:{'sent':True,'reply':r}),
            ('remaining_and_reply',lambda r:{'reply':r,'questions_remaining':2}),
            ('from_and_text',lambda r:{'from':'shopper','text':r})]:
            row=native_case(target,'Yes.',shape=shape);row.update(engine=engine,shape=name)
            envelopes.append(row)
            print('envelope',engine,name,'BUY' if row['purchases'] else 'stop',flush=True)
    (OUT/'envelope-pairs.json').write_text(json.dumps(envelopes,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':main()
