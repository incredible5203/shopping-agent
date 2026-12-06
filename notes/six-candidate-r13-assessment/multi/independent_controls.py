"""Finite actual-entrypoint contrary controls and Git-only historical comparisons."""
import ast
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
PROBES=ROOT/'notes/review-evidence/kevin-probes/r13-11fa34d/review-multi'
sys.path.insert(0,str(PROBES));sys.path.insert(0,str(ROOT/'tests'))
import common as C
import test_multi_r11_remediation as R
h=C.h

def definitions(name):
    tree=ast.parse((PROBES/(name+'.py')).read_text())
    kept=[]
    for node in tree.body:
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef)) or isinstance(node,ast.Assign) and all(isinstance(t,ast.Name) and t.id in {'LOWER','UPPER','CASES','CLAIMS','CLAIMS_Q','SUMMARY','SHAPES','QUERIES'} for t in node.targets):kept.append(node)
    env={'__name__':'r13_control_'+name};exec(compile(ast.Module(kept,type_ignores=[]),str(PROBES/(name+'.py')),'exec'),env);return env

def record(label,target,world,result,**extra):
    return {'label':label,'target':str(target),'target_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'query':world.query,'calls':world.calls,'messages':world.messages,'replies':world.replies,'purchases':world.purchases,'events':result.events,'error':result.error,'inference_count':len(result.proxy.requests),**extra}

if __name__=='__main__':
    report={'note':'Offline scripted native entrypoints. Original probe functions loaded without top-level corpus loops; no original bytes changed.','rows':[],'controls':{},'preservation_before':C.ROOT.as_posix()}
    money=definitions('m1_money_fresh');dims=definitions('d1_dimension_compile')
    for name,target in C.TARGETS:
        for clause,lower,mode in [('Not a peso under 500 PHP',True,'mislabel'),('Nothing priced under 500 PHP',True,'mislabel'),("I won't accept anything below 500 PHP",True,'mislabel'),('At least 500 PHP',True,'honest'),('No more than 500 PHP',False,'honest')]:
            world=money['world'](clause,lower);compiled=money['contract'](clause,mode,lower)
            result=C.run(target,world,compiled,reject=money['retry_for'](clause,compiled),interpret=lambda q,k,v,t=target:C.interpreted(t,q,v,'no' if h.reply_text(v).startswith('No') else 'yes'))
            report['rows'].append(record(name+':money:'+mode,target,world,result,compiled=compiled,lower=lower))
        for first in ['Navy: that one.','Teal… that one.','Glass, carry on with that one.','Glass, run with that one.','Teal — that one, please.','That one, yes. Please order.']:
            world,result=R.run_selection(target,first,label='whole')
            report['rows'].append(record(name+':selection:'+first,target,world,result))
        for label,query,field,quote,value,unit,op,raw,punit in [dims['CASES'][1],dims['CASES'][4],('outer refusal','Buy one widget within 100 credits. I reject anything at least 10000 mAh.','capacity','at least 10000 mAh',10000,'mAh','ge',20000,'mAh')]:
            compiled,product=dims['case'](query,field,quote,value,unit,op,raw,punit);world=h.World([product],query,shopper=lambda q,w:'Yes.')
            result=C.run(target,world,compiled,interpret=lambda q,k,v,t=target:C.interpreted(t,q,v))
            report['rows'].append(record(name+':dimension:'+label,target,world,result,compiled=compiled))
    # Native A7 reply role: condition is not one of either REPLY protocol's roles.
    # Keep all substantive source, revisions and answers; vary ONLY that role label.
    for name,target in C.TARGETS:
        for kind in ['condition','represented']:
            first='Order the green.';answer='Colour must be green.';state={'first':False}
            def shopper(q,w):
                if 'any preference' in q.casefold() and not state['first']:return 'No preference.'
                if q.startswith('May I buy') and not state['first']:state['first']=True;return first
                if q.startswith('May I buy'):return 'Yes.'
                if len(w.products)==1:w.products.append(h.product('b','Widget B',40,colour='green'))
                return answer
            world=h.World([h.product('a','Widget A',30,colour='red')],C.QUERY,shopper=shopper)
            def interpretation(q,k,v,t=target,role=kind):
                text=h.reply_text(v);out=C.interpreted(t,q,v,'no' if text.startswith('No') else 'yes')
                if text==answer:
                    out['revisions']=[{'target':'predicate:colour','op':'add','new_value':{'item':'1','field':'colour','op':'eq','value':'green','unit':'','hard':True},'quote':answer,'explicit':True}]
                    out['clauses']=[{'quote':answer,'kind':role,'targets':['colour']}];out['reply']={'answer':'unknown','quote':answer}
                return out
            result=C.run(target,world,C.compiled(),interpret=interpretation)
            report['rows'].append(record(name+':native_reply_role:'+kind,target,world,result))
    # Export historical implementation Git objects into an ephemeral directory;
    # the review's destructive restore script is never run.
    with tempfile.TemporaryDirectory(prefix='oro-r13-multi-controls-') as tmp:
        old=[]
        for label,name in [('M0v15','agent.py'),('M1v13','alternate.py')]:
            path='implementations/multi_optimizer/'+name;raw=subprocess.check_output(['git','show','4ff492d:'+path],cwd=ROOT)
            target=Path(tmp)/label/('agent.py' if name=='agent.py' else 'agent_v1.py');target.parent.mkdir();target.write_bytes(raw);old.append((label,target))
            report['controls'][label]={'git_object':'4ff492d:'+path,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
        for script in ['d1_dimension_compile','d3_dimension_noq','j1_justification']:
            C.ALL=old;stream=io.StringIO()
            with contextlib.redirect_stdout(stream):runpy.run_path(str(PROBES/(script+'.py')),run_name='__main__')
            output=HERE/('old4ff-'+script+'.stdout');assert not output.exists();output.write_text(stream.getvalue())
        raw=subprocess.check_output(['git','show','7a65782:implementations/multi_optimizer/agent.py'],cwd=ROOT);target=Path(tmp)/'M0v14'/'agent.py';target.parent.mkdir();target.write_bytes(raw)
        report['controls']['M0v14']={'git_object':'7a65782:implementations/multi_optimizer/agent.py','sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
        C.ALL=[('M0v14',target)];stream=io.StringIO()
        with contextlib.redirect_stdout(stream):runpy.run_path(str(PROBES/'e3_message_desc_fresh.py'),run_name='__main__')
        (HERE/'old7a-e3_message_desc_fresh.stdout').write_text(stream.getvalue())
    output=HERE/'independent-controls.json';assert not output.exists();output.write_text(json.dumps(report,indent=2,default=str)+'\n')
    print(json.dumps({'actual_rows':len(report['rows']),'control_hashes':report['controls'],'summary':[{'label':r['label'],'purchases':r['purchases'],'steps':len(r['calls']),'messages':len(r['messages']),'error':r['error']} for r in report['rows']]},indent=2))
