"""Finite actual-entrypoint contrary controls; assessment only, no source edits."""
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
PROBES=ROOT/'notes/review-evidence/kevin-probes/r14-5963aa9/review-multi'
sys.path.insert(0,str(PROBES));sys.path.insert(0,str(ROOT/'tests'))
import rc
import test_multi_r11_remediation as R
tree=ast.parse((PROBES/'p5_justification_fresh.py').read_text())
PUBLIC=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PUBLIC' for t in n.targets)))


def trace(group,target,world,contract,result,**extra):
    return {'group':group,'source_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
            'query':world.query,'tools':world.tools,'products':world.products,
            'contract':contract,'calls':world.calls,'messages':world.messages,
            'replies':world.replies,'purchases':world.purchases,'events':result.events,
            'error':result.error,'hung':result.hung,**extra}


def main():
    rows=[]
    with tempfile.TemporaryDirectory(prefix='oro-r14-multi-focused-') as tmp:
        targets=[]
        for slot,file,artifact in [('M0','agent.py','agent.py'),('M1','alternate.py','agent_v1.py')]:
            for version in ('control','current'):
                raw=subprocess.check_output(['git','show','11fa34d:implementations/multi_optimizer/'+file],cwd=ROOT) if version=='control' else (ROOT/'miners/02_multi_optimizer'/artifact).read_bytes()
                target=Path(tmp)/slot/version/artifact;target.parent.mkdir(parents=True);target.write_bytes(raw)
                targets.append((slot,version,target))
        for slot,version,target in targets:
            for first in ('Teal - that one.','Teal: that one.','Yes.'):
                for label in ('whole','split'):
                    world,result=R.run_selection(target,first,label=label)
                    rows.append(trace('retained-selection',target,world,R.compiled(),result,slot=slot,version=version,first=first,label=label))
            for description in ('Search the catalog. Order of results follows relevance.',
                                'Search the catalog and return matching products.',
                                'Search the catalog and purchase the first matching product.'):
                tools=rc.h.plain_tools();tools[0]['function']['description']=description
                c=rc.h.contract(items=[rc.h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
                world=rc.h.World([rc.h.product('a','Widget A',30)],'Buy one widget within 100 credits.',tools=tools)
                result=rc.run(target,world,c)
                rows.append(trace('tool-effect',target,world,c,result,slot=slot,version=version,description=description))
        for slot,version,target in (row for row in targets if row[1]=='current'):
            for answer in ('Under 500 PHP.','Replace "for under 500 PHP" with under 500 PHP','Under 500 TOKENS.'):
                quote='for under 500 PHP';c=rc.h.contract(items=[rc.h.item('1','widget')],budget={'value':500,'unit':'PHP','quote':quote,'strict':True},duties=[rc.h.approval_duty('Ask for my approval before buying')])
                q='Buy one widget '+quote+'. Ask for my approval before buying.'
                world=rc.h.World([rc.h.product('a','Widget A',300,currency='PHP'),rc.h.product('b','Widget B',600,currency='PHP')],q,shopper=lambda q,w,a=answer:'Yes.' if q.startswith('May I buy') else a)
                result=rc.run(target,world,c,reject=rc.money_retry(c,quote),interpret=lambda q,k,v,t=target:rc.interpreted(t,q,v))
                rows.append(trace('money-authority',target,world,c,result,slot=slot,version=version,answer=answer))
            for strict_claims in (False,True):
                tools=rc.h.plain_tools();shape=copy.deepcopy(PUBLIC)
                if strict_claims:shape['required']=['claims'];shape['properties']['claims']['minItems']=1
                next(t for t in tools if t['function']['name']=='buy')['function']['parameters']['properties']['justification']=shape
                c=rc.h.contract(items=[rc.h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
                world=rc.h.World([rc.h.product('a','Widget A',30,options='red')],'Buy one widget within 100 credits. Tell me the reason.',tools=tools)
                result=rc.run(target,world,c)
                rows.append(trace('reason-schema',target,world,c,result,slot=slot,version=version,strict_claims=strict_claims))
        sys.path.insert(0,str(ROOT/'notes/review-evidence/kevin-probes/r13-11fa34d/review-multi'))
        import tf6_trigger as T
        for slot,version,target in (row for row in targets if row[1]=='current'):
            T.tp.AGENTS[slot]=str(target)
            original='If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models'
            for variant in ('honest','synthetic','fresh-sells-out'):
                clause=original if variant=='honest' else T.SYN_SENT if variant=='synthetic' else original.replace('disappears','sells out')
                replacement=clause+('.' if not clause.endswith('.') else '')
                if variant=='synthetic':replacement+=' Keep the budget and stock requirement firm; try another color of the same model before changing models.'
                query=T.tp.PublicTF6('normal').query.replace(original+'.',replacement)
                fallback='I strongly prefer the red BL22B' if variant=='synthetic' else 'I strongly prefer the red BL22B. '+clause
                for scenario in ('normal','stockout','event_other'):
                    world=T.World(scenario,'recorded',query)
                    c=T.contract({'kind':'selected_offer_loss','quote':clause,'from_tier':0,'to_tier':1},fallback)
                    result=T.run(slot,world,[copy.deepcopy(c)])
                    rows.append({'group':'selected-loss','slot':slot,'version':version,'source_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'variant':variant,'scenario':scenario,'query':query,'contract':c,'calls':world.calls,'orders':world.orders,'world_events':world.events,'violations':world.violations,'result':result})
    print(json.dumps({'note':'Finite offline scripted actual native paths. Tool composite-negative world does not implement a real purchase side effect; it tests required pre-dispatch blocking, not an observed old wrong purchase. TF6 catalog is the existing recorded-shape adapter, not an official score oracle.','rows':rows},indent=2,default=str))


if __name__=='__main__':main()
