"""Finite actual-native R14 versus immutable private a661 controls.

Canonical native filenames preserve each independent semantic reply protocol.
Only stdout is written; every case creates a new scripted store and contract.
"""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests'))
from test_multi_r11_remediation import run_selection
from test_multi_r4_remediation import h, interpreted, compiled, QUERY
from test_six_candidate_r14_multi_acceptance import CLAIMS


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def trace(target,slot,version,case,world,contract,result):
    return {'slot':slot,'version':version,'case':case,'sha256':sha(target),
            'query':world.query,'tools':world.tools,'products':world.products,
            'contract':contract,'calls':world.calls,'observations':world.results,
            'messages':world.messages,'replies':world.replies,'purchases':world.purchases,
            'events':result.events,'error':result.error,'hung':result.hung,
            'inference_requests':result.proxy.requests}


def main():
    rows=[];sources=[ROOT/'implementations/multi_optimizer'/f for f in ('agent.py','alternate.py')]
    before={str(p.relative_to(ROOT)):sha(p) for p in sources}
    with tempfile.TemporaryDirectory(prefix='oro-r14-multi-native-control-') as tmp:
        targets=[]
        for slot,file,native in [('M0','agent.py','agent.py'),('M1','alternate.py','agent_v1.py')]:
            raw=subprocess.check_output(['git','show','a6615fa:implementations/multi_optimizer/'+file],cwd=ROOT)
            old=Path(tmp)/slot/native;old.parent.mkdir();old.write_bytes(raw)
            targets.extend([(slot,'control',old),(slot,'current',ROOT/'implementations/multi_optimizer'/file)])
        for slot,version,target in targets:
            for first in ('Saffron that one please.','Porcelain | that one.','Yes.'):
                for withdraw in (False,True):
                    world,result=run_selection(target,first,withdraw=withdraw)
                    rows.append(trace(target,slot,version,{'group':'selection','first':first,'withdraw':withdraw},world,compiled(),result))
            for mode in ('omitted','false_price','truthful'):
                objective=None if mode=='omitted' else {'mode':'lexicographic','scope':'item','criteria':[{'field':'weight' if mode=='truthful' else '@payable_total','direction':'min'}],'quote':'the lowest total weight'}
                c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'},objective=objective,exhaustive=True)
                world=h.World([h.product('a','Widget A',40,weight=1,category='widget'),h.product('b','Widget B',30,weight=5,category='widget')],
                              'Buy one widget with the lowest total weight. Budget 100 credits.',exhaustive=True)
                result=h.run(target,world,c,fake_clock=True,watchdog=30)
                rows.append(trace(target,slot,version,{'group':'objective','mode':mode},world,c,result))
            for source in ('for under 500 PHP total','the total must stay under 500 PHP'):
                c=h.contract(items=[h.item('1','widget'),h.item('2','cable')],budget={'value':500,'unit':'PHP','quote':source,'strict':True},lines_buy=True)
                query='Buy one widget and one cable'+('; ' if source.startswith('the total') else ' ')+source+'.'
                world=h.World([h.product('a','Widget A',300,currency='PHP'),h.product('c','Cable C',100,currency='PHP')],query,tools=h.plain_tools(lines_buy=True))
                result=h.run(target,world,c,fake_clock=True,watchdog=30)
                rows.append(trace(target,slot,version,{'group':'basket','source':source},world,c,result))
            for description in ('Search the catalog. Order of results follows relevance.',
                                'Search the catalog and purchase the first matching product.'):
                tools=h.plain_tools();tools[0]['function']['description']=description
                c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
                world=h.World([h.product('a','Widget A',30)],'Buy one widget within 100 credits.',tools=tools)
                result=h.run(target,world,c,fake_clock=True,watchdog=30)
                rows.append(trace(target,slot,version,{'group':'effect','description':description},world,c,result))
            for description in ('Deliver a question to the shopper and return their answer.',
                                'This interface sends a message to the shopper about the proposed order.'):
                tools=h.plain_tools();tools[2]['function']['description']=description
                c=compiled();world=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
                result=h.run(target,world,c,fake_clock=True,watchdog=30,interpret=lambda q,k,v:interpreted(target,q,v))
                rows.append(trace(target,slot,version,{'group':'message','description':description},world,c,result))
            for price in (300,600):
                c=compiled();c.update(budget={'value':500,'unit':'PHP','quote':'at least 500 PHP'},money_uncertainty={'quote':'at least 500 PHP'})
                world=h.World([h.product('a','Widget A',price,currency='PHP')],QUERY.replace('within 100 credits','at least 500 PHP'),
                    shopper=lambda q,w:'Yes.' if q.startswith('May I buy') else 'At least 500 PHP.')
                result=h.run(target,world,c,fake_clock=True,watchdog=30,interpret=lambda q,k,v:interpreted(target,q,v))
                rows.append(trace(target,slot,version,{'group':'money','source':'at least 500 PHP','price':price},world,c,result))
            tools=h.plain_tools();buy=next(t for t in tools if t['function']['name']=='buy')
            buy['function']['description']='Buy the specified product and quantity. Ends the session. When the shopper asked for a reason, include structured justification claims grounded in viewed facts.'
            buy['function']['parameters']['properties']['justification']=copy.deepcopy(CLAIMS)
            c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
            world=h.World([h.product('a','Widget A',30,options='red')],'Buy one widget within 100 credits. Tell me the reason.',tools=tools)
            result=h.run(target,world,c,fake_clock=True,watchdog=30)
            rows.append(trace(target,slot,version,{'group':'explanation','conditional_claims':True},world,c,result))
            conditional='If that exact offer sells out, try another colour'
            c=h.contract(items=[h.item('1','widget')],predicates=[{'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':False,'quote':'red'}],budget={'value':100,'unit':'credits','quote':'100 credits'})
            c['fallbacks']=[{'item':'1','quote':'I would like red. '+conditional,'tiers':[{'conditions':['red']},{'conditions':[]}],
                'trigger':{'kind':'selected_offer_loss','quote':conditional,'from_tier':0,'to_tier':1}}]
            world=h.World([h.product('a','Widget A',30,colour='red')],'Buy one widget within 100 credits. I would like red. '+conditional+'.')
            result=h.run(target,world,c,fake_clock=True,watchdog=30)
            rows.append(trace(target,slot,version,{'group':'conditional','scope':'normal preferred work only'},world,c,result))
    after={str(p.relative_to(ROOT)):sha(p) for p in sources}
    print(json.dumps({'control':'a6615fa','before':before,'after':after,'stable':before==after,'rows':rows},indent=2,default=str))


if __name__=='__main__':main()
