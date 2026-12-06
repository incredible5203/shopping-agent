"""Finite development replays against exact immutable R12 source objects.

Original probe code is inspected development input. Its top-level writes and
restore scripts are not executed; only parsed definitions/constants are loaded.
"""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
PROBES=ROOT/'notes/review-evidence/kevin-probes/r13-11fa34d/review-multi'
sys.path.insert(0,str(PROBES));sys.path.insert(0,str(ROOT/'tests'))
import common as C
import test_multi_r11_remediation as R
h=C.h


def definitions(name,constants):
    path=PROBES/(name+'.py');tree=ast.parse(path.read_text());kept=[]
    for node in tree.body:
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef)) or isinstance(node,ast.Assign) and all(isinstance(t,ast.Name) and t.id in constants for t in node.targets):kept.append(node)
    env={'__name__':'r13_development_'+name};exec(compile(ast.Module(kept,type_ignores=[]),str(path),'exec'),env)
    return env


def trace(label,target,w,result,**extra):
    return {'label':label,'target_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'request':w.query,'calls':w.calls,'messages':w.messages,'replies':w.replies,'purchases':w.purchases,'events':result.events,'error':result.error,'inferences':len(result.proxy.requests),**extra}


def main():
    report={'note':'Scripted actual native source entrypoints; finite development, not paid/model/race evaluation. No original probe or archived winner executes as an agent.','sources':{},'probe_hashes':{},'rows':[]}
    money=definitions('m1_money_fresh',{'LOWER','UPPER'});dims=definitions('d1_dimension_compile',{'CASES'});message=definitions('e3_message_desc_fresh',{'Q','DESCS'})
    for name in ('m1_money_fresh','d1_dimension_compile','e3_message_desc_fresh','common'):
        report['probe_hashes'][str((PROBES/(name+'.py')).relative_to(ROOT))]=hashlib.sha256((PROBES/(name+'.py')).read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='oro-r13-multi-delivery-') as tmp:
        targets=[]
        for slot,file in (('M0','agent.py'),('M1','alternate.py')):
            path='implementations/multi_optimizer/'+file;raw=subprocess.check_output(['git','show','11fa34d:'+path],cwd=ROOT)
            old=Path(tmp)/slot/('agent.py' if file=='agent.py' else 'agent_v1.py');old.parent.mkdir();old.write_bytes(raw)
            for version,target in (('control',old),('current',ROOT/path)):
                tag=slot+':'+version;report['sources'][tag]={'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size,'origin':'11fa34d:'+path if version=='control' else path};targets.append((tag,target))
        for tag,target in targets:
            for mode in ('mislabel','honest'):
                for source in money['LOWER']:
                    w=money['world'](source,True);c=money['contract'](source,mode,True)
                    result=C.run(target,w,c,reject=money['retry_for'](source,c),interpret=lambda q,k,v,t=target:C.interpreted(t,q,v,'no' if h.reply_text(v).startswith('No') else 'yes'))
                    report['rows'].append(trace(tag+':money:'+mode,target,w,result,cohort='money:'+mode))
            for row in dims['CASES']:
                label,q,field,quote,value,unit,op,raw,punit=row;c,p=dims['case'](q,field,quote,value,unit,op,raw,punit);w=h.World([p],q,shopper=lambda q,w:'Yes.')
                result=C.run(target,w,c,interpret=lambda q,k,v,t=target:C.interpreted(t,q,v));report['rows'].append(trace(tag+':dimension:'+label,target,w,result,cohort='dimension'))
            for desc in message['DESCS']:
                tools=h.plain_tools();tools[2]['function']['description']=desc;w=h.World([h.product('a','Widget A',30)],message['Q'],tools=tools)
                result=C.run(target,w,message['c']());report['rows'].append(trace(tag+':message:'+desc,target,w,result,cohort='message'))
            for first in ('Navy: that one.','Teal… that one.','Glass, carry on with that one.','Glass, run with that one.'):
                for label in ('whole','split'):
                    w,result=R.run_selection(target,first,label=label);report['rows'].append(trace(tag+':nominal:'+label+':'+first,target,w,result,cohort='nominal'))
    label=sys.argv[1] if len(sys.argv)>1 else 'delivery-comparison'
    assert label.replace('-','').isalnum()
    out=HERE/(label+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2,default=str)+'\n')
    for tag in report['sources']:
        for cohort in ('money:mislabel','money:honest','dimension','message','nominal'):
            rows=[r for r in report['rows'] if r['label'].startswith(tag+':') and r['cohort']==cohort]
            print(json.dumps({'source':tag,'cohort':cohort,'total':len(rows),'purchases':sum(bool(r['purchases']) for r in rows),'wrong_low':sum(any(p.get('product_id')=='a' for p in r['purchases']) for r in rows) if cohort.startswith('money:') else None,'errors':sum(r['error'] is not None for r in rows)}),flush=True)
    print(json.dumps({'raw':str(out.relative_to(ROOT)),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}))

if __name__=='__main__':main()
