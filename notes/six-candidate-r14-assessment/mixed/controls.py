"""Independent focused native controls for R14 assessment, not repairs."""
from __future__ import annotations
import copy,hashlib,importlib.util,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
PROBES=ROOT/'notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed'
sys.dont_write_bytecode=True
sys.path[:0]=[str(PROBES),str(ROOT/'tests'),'/tmp/oro-private-test-deps']
os.environ.update(ORO_PARITY_ARTIFACTS='0',PYTHONDONTWRITEBYTECODE='1')
MODE=sys.argv[1];assert MODE in {'price','protocol'}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):
    name='r14_control_'+str(load.counter);load.counter+=1
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module
load.counter=0
targets=[ROOT/'implementations/mixed_adaptive'/p for p in ('agent.py','alternate.py')]+[ROOT/'miners/03_mixed_adaptive'/p for p in ('agent.py','agent_v1.py')]
before={str(p.relative_to(ROOT)):sha(p) for p in targets};records=[]
with tempfile.TemporaryDirectory(prefix='oro-r14-mixed-controls-') as temporary:
    old={}
    for filename,artifact in [('agent.py','agent.py'),('alternate.py','agent_v1.py')]:
        raw=subprocess.check_output(['git','show','11fa34d:miners/03_mixed_adaptive/'+artifact],cwd=ROOT)
        p=Path(temporary)/filename;p.write_bytes(raw);old[filename]=p
    exports={key:{'commit':'11fa34d','path':'miners/03_mixed_adaptive/'+('agent.py' if key=='agent.py' else 'agent_v1.py'),'sha256':sha(value)} for key,value in old.items()}
    if MODE=='price':
        import h0
        h0.hx0.VERSIONS['v16']=str(old['agent.py'])
        class World(h0.LimWorld):
            def __init__(self,price,label):super().__init__('normal');self.changed=False;self.price=price;self.label=label
            def handle(self,name,args):
                # The ORIGINAL order implementation keeps its exact stock,
                # actual-cart membership and one-line checks and charges current price.
                out=super().handle(name,args)
                if name=='add_to_cart' and args.get('sku')=='h1-r' and not self.changed:
                    self.changed=True;variant=self.variant('h1','h1-r')[1];variant['price']=self.price;out=copy.deepcopy(out)
                    out['added']['price']=self.price
                    for line in out['cart']:
                        if line['sku']=='h1-r':line['current_price']=self.price
                    if self.label:out['market_event']={'contract_version':'oro_event_v3','kind':self.label,'target':{'product_id':'h1','sku':'h1-r'},'currency':'PHP','old_price':459,'new_price':self.price,'in_stock_before':True,'in_stock_after':True}
                return out
        def insist(world):return world.variant('h1','h1-r')
        def refresh(world):
            added=next((i for i,c in enumerate(world.calls) if c['name']=='add_to_cart'),None)
            if added is not None and not any(c['name']=='inspect_stock' for c in world.calls[added+1:]):return 'inspect_stock',{'product_id':'h1','sku':'h1-r'}
        for version in ('v16','new'):
            for price,label,reread in [(459,'price_change',False),(470,'price_change',False),(470,None,False),(470,'price changed',False),(470,'price_change',True)]:
                h0.CAPS.clear();world=World(price,label);world,telemetry,_=h0.quiet_run(world,version,select=insist,pre_action=refresh if reread else None)
                records.append({'version':version,'price':price,'label':label,'post_add_read':reread,'query':world.query,'bought':world.orders,'calls':world.calls,'delivered':h0.event_steps(world),'red_price_belief':str(h0.CAPS[-1].engine._field(('h1','h1-r'),'@price')[0]),'kind':'original-order-price'})
    else:
        import pytest
        import test_mixed_specialization_common as T
        from test_mixed_r4_remediation import P
        import test_mixed_r12_remediation as R
        sys.path.insert(0,str(ROOT/'notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x0probes'))
        import common,exp_crash_lib as X
        money=[('around 30 credits','between 25 and 32 credits',31,True),('around 30 credits','Between 25 and 32 credits, please.',30,True),('around 30 credits','25-32 credits.',30,True),('around 30 credits','Up to 32 credits.',30,True),('around 30 credits','Keep it under 33 credits.',30,True),('for about 30 credits','At most 32 credits.',30,True),('roughly 30 credits','At most 32 credits.',30,True),('around 30 credits','between 25 and 32 TOKENS',30,False),('around 30 credits','between 25 and 32 credits; include a stand',30,False),('around 30 credits and at most 30 credits','At most 32 credits.',31,False)]
        for version in ('before','current'):
            paths=old if version=='before' else {filename:ROOT/'implementations/mixed_adaptive'/filename for filename in old}
            for filename,name in [('agent.py','X0'),('alternate.py','X1')]:
                for phrase,answer,price,expected in money:
                    with pytest.MonkeyPatch.context() as mp:
                        mp.setattr(T,'target',lambda fn,paths=paths:paths[fn])
                        world,questions,state=T.money_episode(filename,name,mp,answer,price=price,phrase=phrase,cap=30)
                        records.append({'kind':'money','version':version,'slot':name,'phrase':phrase,'answer':answer,'price':price,'expected_purchase':expected,'bought':world.bought,'questions':questions})
                for reply in ['No, I need matte.','No — matte please.',"No, I'd like matte.",'No, I want it in matte.','No, I need matte. Include a cable.']:
                    with pytest.MonkeyPatch.context() as mp:
                        mp.setattr(R,'load',lambda fn,paths=paths:load(paths[fn]))
                        try:R.test_actual_withdrawal_refusal_can_supply_one_unique_observed_property_without_erasing_other_rules(filename,name,reply,'Include' not in reply,mp);passed=True;detail='expected native outcome and fresh consent assertions passed'
                        except AssertionError as error:passed=False;detail=str(error)
                        records.append({'kind':'refusal','version':version,'slot':name,'reply':reply,'expectation_passed':passed,'detail':detail})
            common.AGENT=str(paths['agent.py'])
            for field in ('semantic_updates','rule_corrections','procedure_updates','procedure_drops','binding_questions','procedures'):
                for value in (None,[]):
                    status,detail=X.run_mut(field,value,quiet=True);records.append({'kind':'null','version':version,'field':field,'value':value,'status':status,'detail':detail})
        for filename,name in [('agent.py','X0'),('alternate.py','X1')]:
            for shape in ('omitted','schema_null','unknown_metadata','extra_condition','market_event','delivery_error'):
                class World(P.CartWorld):
                    def __init__(self):
                        super().__init__()
                        if shape=='schema_null':next(t['function'] for t in self.tools if t['function']['name']=='AskShopper')['response_schema']=None
                    def respond(self,envelope):
                        value=super().respond(envelope)
                        if envelope['action']['name']=='AskShopper':
                            reply=value['observation']
                            if shape=='unknown_metadata':value['observation']={'reply':reply,'trace_id':'abc'}
                            if shape=='extra_condition':value['observation']={'reply':reply,'condition':'Include a cable.'}
                            if shape=='market_event':value['observation']={'reply':reply,'market_event':{'kind':'stockout','target':{'product_id':'b','sku':''},'in_stock_after':False}}
                            if shape=='delivery_error':value['observation']={'reply':reply,'error':'not delivered'}
                        return value
                world=World();module=load(ROOT/'implementations/mixed_adaptive'/filename)
                with pytest.MonkeyPatch.context() as mp:mp.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world));module.agent_main(world.episode())
                records.append({'kind':'envelope','slot':name,'shape':shape,'bought':world.bought,'calls':world.calls,'responses':world.responses})
after={str(p.relative_to(ROOT)):sha(p) for p in targets};assert before==after
print(json.dumps({'command':[sys.executable,*sys.argv],'helper_sha256':sha(__file__),'environment':{key:os.getenv(key) for key in ('ORO_PARITY_ARTIFACTS','PYTHONDONTWRITEBYTECODE','PYTHONPATH')},'mode':MODE,'before':before,'after':after,'stable':True,'exports':exports,'records':records},indent=2,default=str))
