"""Independent targeted assessment; current sources only, no service calls."""
from __future__ import annotations
import argparse, contextlib, copy, hashlib, importlib.util, io, json, os, sys
from pathlib import Path
from types import SimpleNamespace
BASE=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(BASE/'tests'),str(BASE),str(BASE.parent.parent/'public/oro')]
from test_mixed_alternate_contracts import TransactionProxy,converted,load,ready
from test_mixed_round4_remediation import CartWorld,ScriptedProxy,state,observe
from test_mining_runtime import requirement,record,approval,tool
for key in ('INFERENCE_PROVIDER','ORO_MINER_MODEL_PIN','SANDBOX_MODEL'):os.environ.pop(key,None)
X0=load('agent.py');X1=load('alternate.py');X0.time.sleep=lambda value:None
RESULTS=[]
def case(name,result):RESULTS.append({'case':name,**result})
def run(module,world,proxy):
    previous=module.ProxyClient;module.ProxyClient=lambda **kwargs:proxy(world)
    escaped=None;history=[]
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):history=module.agent_main(world.episode())
    except Exception as error:escaped={'type':type(error).__name__,'message':str(error)}
    finally:module.ProxyClient=previous
    return {'escaped':escaped,'finished':world.finished,'bought':world.bought,'steps':len(world.calls),'messages':[call['args'].get('message') for call in world.calls if call['name']=='AskShopper'],'models':[request['model'] for request in world.requests],'calls':world.calls}

class NegatedWorld(CartWorld):
    def __init__(self,approval_required=True,reply='Keep red, not blue.'):
        super().__init__();self.rows['b']['attributes']['color']='blue';self.sent=False;self.required=approval_required;self.change_reply=reply
    def episode(self):
        data=super().episode()
        if not self.required:data['environment']['policy_view']['query']=data['environment']['policy_view']['query'].replace('Ask for approval before buying. ','')
        return data
    def compile(self,snapshot):
        data=super().compile(snapshot)
        if not self.required:data['procedures']=[]
        return data
    def choose(self):
        if not any(row['name']=='FindItems' for row in self.calls):return 'FindItems',{'query':''}
        for identifier in self.rows:
            if identifier not in self.reads:return 'ReadItem',{'id':identifier}
        if not self.sent:return 'AskShopper',{'message':'Any color changes?'}
        if not self.cart:return 'AddToCart',{'id':'b','quantity':1}
        if self.cart_read<self.cart_change:return 'ReadCart',{}
        if self.required and self.approved!=self.proposal():return 'AskShopper',{'message':'May I buy 1 blue item b for 40 credits?'}
        if self.required and self.reads['b']<=self.approval_step:return 'ReadItem',{'id':'b'}
        return 'Finish',{'mode':'buy','id':'b','quantity':1}
    def respond(self,envelope):
        question=envelope['action']['name']=='AskShopper';first=question and not self.sent
        if question:self.reply=self.change_reply if first else 'Yes.'
        data=super().respond(envelope)
        if first:self.sent=True
        return data
class Misread(TransactionProxy):
    def adapt(self,proposal,snapshot):
        if proposal['next']['tool']=='AskShopper' and not self.world.sent:proposal['next']['question']={'kind':'property','item':'1','field':'color'}
        if self.world.sent and snapshot.get('goals',{}).get('tests',{}).get('requested-color',{}).get('value')=='red':proposal['updates']=[{'source':'s4','quote':self.world.change_reply,'changes':[{'target':'test:requested-color','op':'replace','value':'blue'}]}]

class ReaskWorld(CartWorld):
    def respond(self,envelope):
        if envelope['action']['name']=='AskShopper':self.reply='I am uncertain.' if not self.approval_step else 'Yes.'
        return super().respond(envelope)
class FaultyProxy(TransactionProxy):
    mutation=None
    def adapt(self,proposal,snapshot):self.mutation(proposal,snapshot)
class Routed(TransactionProxy):
    status=429;mode='status'
    def post_verbose(self,path,*,json_data):
        if path!='/environment/call' and json_data['model']==X1.InferenceModelPolicy.LIGHT:
            self.world.requests.append(copy.deepcopy(json_data))
            if self.mode=='mismatch':return SimpleNamespace(data={'choices':[{'message':{'content':'{}'}}],'model':'unapproved','usage':{'cost':0}},error=None)
            return SimpleNamespace(data=None,error={'status':self.status})
        return super().post_verbose(path,json_data=json_data)
class UnknownWorld(CartWorld):
    def __init__(self):super().__init__('purchase_rejection');self.fail_step=None
    def respond(self,envelope):
        result=super().respond(envelope)
        if isinstance(result['observation'],dict) and result['observation'].get('error'):
            result['observation']={'error':'Receipt delivery failed; order effect is unknown.'};self.fail_step=len(self.calls);self.responses[-1]=copy.deepcopy(result)
        return result

class NamedWorld(CartWorld):
    def __init__(self,mode='baseline'):super().__init__(mode);self.members=set();self.ask_member=None
    def episode(self):
        data=super().episode();data['environment']['policy_view']['query']+=' The requested item kind is widget.';return data
    def choose(self):
        name,args=super().choose()
        if name=='AddToCart' and args['id'] not in self.members:
            self.ask_member=args['id'];return 'AskShopper',{'message':'Is this the requested widget?'}
        self.ask_member=None;return name,args
    def respond(self,envelope):
        membership=envelope['action']['name']=='AskShopper' and 'identity for item' in envelope['action']['args'].get('message','')
        mode=self.mode
        if membership:self.mode='baseline'
        data=super().respond(envelope);self.mode=mode
        if membership:self.members.add(self.ask_member)
        return data
class NamedProxy(TransactionProxy):
    def adapt(self,proposal,snapshot):
        if 'goals' in proposal:proposal['goals']['items']['1'].update(kind='widget',generic=False,quote='widget')
        if self.world.ask_member:
            proposal['next']['question']={'kind':'membership','item':'1','key':[self.world.ask_member,'']}
class BoundedWorld(CartWorld):
    def __init__(self):
        super().__init__();self.tools[1]['function']['description']='Search BM25 top-10 product matches; this does not enumerate the catalogue.'
        for row in self.rows.values():row['attributes']['color']='blue'
        self.actions=[('FindItems',{'query':'alpha'}),('FindItems',{'query':'beta'}),('ReadItem',{'id':'a'}),('ReadItem',{'id':'b'}),('Finish',{'mode':'decline'})]
    def episode(self):
        data=super().episode();data['environment']['policy_view']['query']='Buy one red item, spend at most 100 credits. Run exactly 2 searches: alpha and beta, then decline if none fits.';return data
    def choose(self):return self.actions[min(len(self.calls),len(self.actions)-1)]
    def compile(self,snapshot):
        data=super().compile(snapshot);data['procedures']=[];data['decline_scope']={'mode':'bounded_search','item':'1','source_id':'query','quote':'Run exactly 2 searches: alpha and beta, then decline if none fits.','stop':'all_listed_queries','queries':[{'tool_name':name,'args':args} for name,args in self.actions[:2]]};return data

def main():
    for module,label,proxy in ((X0,'X0',ScriptedProxy),(X1,'X1',TransactionProxy)):
        control=run(module,CartWorld(),proxy);assert control['bought']==['a'];case(label+'.baseline-control',control)
        case(label+'.bounded-decline',run(module,BoundedWorld(),proxy))
    for mode in ('baseline','after_approval','price_increase'):
        case('X1.named-kind.'+mode,run(X1,NamedWorld(mode),NamedProxy))
    for module,label in ((X0,'X0'),(X1,'X1')):
        for reply in ['Yes.','Yes, go ahead.','sure, go ahead','Absolutely.','Yes! Go ahead.','Yes, that works for me.','Yep, buy it.','Yes, please proceed with the purchase.','No problem, but please hurry.','Yes, but not red.']:
            parser=module._reply_polarity if label=='X0' else module.sentence_vote
            case(label+'.reply.'+reply,{'vote':parser(reply)})
    for reply in ['Yes, blue.','Keep it at 100.',"No, don't change it.",'No, keep it at 100.','Yes.']:
        value=state(X0);observe(value,record(currency='credits'));text='Maybe 80 credits would be better.';observe(value,text,'AskShopper',{'message':'Any changes?'},2);value.apply({'budget':80,'rule_updates':[{'field':'budget','source_id':'2','quote':text}]},2)
        question=next(row for row in value.work if 'Confirm change:' in row['args'].get('message',''));observe(value,reply,'AskShopper',question['args'],3);value.apply({'requirements_complete':True},3)
        case('X0.confirm.'+reply,{'budget':value.plan['budget'],'pending':bool(value.pending_rule_revisions)})
    value=state(X0);observe(value,record(currency='credits',attributes={'color':'blue'}));text='Maybe blue.';observe(value,text,'AskShopper',{'message':'Which color?'},2);value.apply({'requirements':[requirement(value='blue',source_id='2',quote=text)]},2);question=next(row for row in value.work if 'Confirm change:' in row['args'].get('message',''));observe(value,'Yes, blue.','AskShopper',question['args'],3);value.apply({'requirements_complete':True},3);case('X0.confirm-color.Yes-blue',{'value':value.requirements['requested-color']['value'],'pending':bool(value.pending_revisions),'question':question['args']['message']})
    for text in ['Actually, I can only spend 80 credits now.',"I can't go over 80 credits.",'Make it 80 credits max.']:
        value=state(X0,procedures=[approval()],questions_limit=2);observe(value,text,'AskShopper',{'message':'Any changes?'},1);value.apply({'budget':80,'rule_updates':[{'field':'budget','source_id':'1','quote':text}]},1)
        question=next((row for row in value.work if 'Confirm change:' in row['args'].get('message','')),None)
        case('X0.direct-budget.'+text,{'budget':value.plan['budget'],'pending':bool(value.pending_rule_revisions),'confirmation_allowed':value.guard(question['tool_name'],question['args'],steps_left=12)[0] if question else None})
    for required in (False,True):
        case('X1.negated-entry.approval-'+str(required),run(X1,NegatedWorld(required),Misread))
    for text in ['Keep red, not blue.','I said red, not blue.','Blue? No, red.','Do not change to blue.']:
        world,workflow,_=ready(X1);workflow.documents['s20']={'role':'shopper','value':text,'step':20}
        try:workflow.reduce({'source':'s20','quote':text,'changes':[{'target':'test:requested-color','op':'replace','value':'blue'}]});error=None
        except Exception as exc:error=type(exc).__name__
        case('X1.negated-helper.'+text,{'value':workflow.goals['tests']['requested-color']['value'],'error':error})
    world,workflow,_=ready(X1);text='Not blue.';workflow.documents['s20']={'role':'shopper','value':text,'step':20};workflow.reduce({'source':'s20','quote':text,'changes':[{'target':'test:exclude-blue','op':'add','value':{'item':'1','field':'color','op':'ne','value':'blue','hard':True,'quote':text}}]});case('X1.direct-negative-add-counterexample',{'op':workflow.goals['tests']['exclude-blue']['op'],'value':workflow.goals['tests']['exclude-blue']['value']})
    for module,label,proxy in ((X0,'X0',ScriptedProxy),(X1,'X1',TransactionProxy)):
        case(label+'.fresh-approval-after-unknown',run(module,ReaskWorld(),proxy))
        world=UnknownWorld();result=run(module,world,proxy);result['messages_after_unknown']=sum(row['name']=='AskShopper' for row in world.calls[world.fail_step or len(world.calls):]);case(label+'.unknown-effect-reserve',result)
    mutations={
      'missing-next':lambda p,s:p.pop('next',None),
      'string-next':lambda p,s:p.update(next='bad'),
      'string-question':lambda p,s:p['next'].update(question='bad'),
      'string-interface':lambda p,s:p.update(interfaces=['bad']),
      'string-update':lambda p,s:p.update(updates=['bad']),
      'string-profile':lambda p,s:p.update(profile=['bad']),
      'string-item':lambda p,s:p['goals']['items'].update({'1':'bad'}),
      'string-relation':lambda p,s:p['goals'].update(relations=['bad']),
      'string-clause':lambda p,s:p['goals'].update(clauses=['bad']),
      'null-objective':lambda p,s:p['goals'].update(objective=None),
    }
    for name,mutation in mutations.items():
        proxy=type('Malformed',(FaultyProxy,),{'mutation':staticmethod(mutation)})
        case('X1.shape.'+name,run(X1,CartWorld(),proxy))
    for status in (400,429,503):case('X1.routing.'+str(status),run(X1,CartWorld(),type('Status',(Routed,),{'status':status})))
    case('X1.routing.mismatch-counterexample',run(X1,CartWorld(),type('Mismatch',(Routed,),{'mode':'mismatch'})))
    for wrapper in ('fenced','prose'):
        class Wrapped(TransactionProxy):
            def post_verbose(self,path,*,json_data):
                result=super().post_verbose(path,json_data=json_data)
                if path!='/environment/call':
                    message=result.data['choices'][0]['message'];message['content']=('```json\n'+message['content']+'\n```') if wrapper=='fenced' else 'Here is the result:\n'+message['content']
                return result
        case('X1.json.'+wrapper,run(X1,CartWorld(),Wrapped))
    for value in ('40 W','5 V','$24.00','2,400'):
        case('X1.number.'+value,{'number':str(X1.decimal_value(value))})
    world,workflow,action=ready(X1);workflow.goals['budget']=None;workflow.goals['currency']='';case('X1.no-budget.currency-missing',{'payable':str(workflow.payable(action['lines'])),'feasible':workflow.feasible(action['lines'],True)})
    workflow.goals['currency']='credits';case('X1.no-budget.explicit-store-currency-counterexample',{'payable':str(workflow.payable(action['lines'])),'feasible':workflow.feasible(action['lines'],True)})
    for length in (100,200):
        world,workflow,_=ready(X1);workflow.tools['AskShopper']['parameters']['properties']['message']['maxLength']=length;action={'tool':'AskShopper','args':{'message':''},'question':{'kind':'revision','changes':[{'target':'budget','op':'replace','value':80}]}}
        try:workflow.safety(action);error=None
        except Exception as exc:error=type(exc).__name__
        case('X1.confirm-schema.'+str(length),{'length':len(action['args']['message']),'error':error})
    world,workflow,_=ready(X1);workflow.goals['items']['1'].update(kind='widget',generic=False);workflow.listings['a','']['title']='Red widget with useful visible facts';action={'tool':'AskShopper','args':{'message':''},'question':{'kind':'membership','item':'1','key':['a','']}};workflow.safety(action);case('X1.membership-display-reserve',{'message':action['args']['message'],'reserve':workflow.reserve()})
    policy=CartWorld().episode()['environment']['policy_view'];policy['opening']={'id':'opening-product','attributes':{'color':'red'}};workflow=X1.TransactionWorkflow(policy);case('X1.opening-not-ingested',{'document_keys':list(workflow.documents),'has_opening':'opening' in workflow.documents})
    case('X1.unit-literal-equality-counterexample',{'equal':X1.TransactionWorkflow(policy).relation('40 W','40 W','eq'),'ordered':X1.TransactionWorkflow(policy).relation('40 W','20 W','ge'),'joint_contains':X1.TransactionWorkflow(policy).relation(['red','blue'],'red','contains')})
    for text in ['LED only.','LED only, I do not want halogen.']:
        world,workflow,_=ready(X1);workflow.documents['s20']={'role':'shopper','value':text,'step':20}
        try:workflow.reduce({'source':'s20','quote':text,'changes':[{'target':'test:tech','op':'add','value':{'item':'1','field':'technology','value':'LED','quote':text,'hard':True}}]});error=None
        except Exception as exc:error=type(exc).__name__
        case('X1.independent-clause.'+text,{'installed':'tech' in workflow.goals['tests'],'error':error})
    clock=SimpleNamespace(now=261,reads=0)
    def monotonic():
        clock.reads+=1;return 0 if clock.reads==1 else clock.now
    class Slow(TransactionProxy):
        inference=environment=0
        def post_verbose(self,path,*,json_data):
            clock.now+=40
            if path=='/environment/call':
                self.environment+=1
                if self.environment<3:return SimpleNamespace(data=None,error={'kind':'network'})
            else:
                self.inference+=1
                if self.inference==1:
                    self.world.requests.append(copy.deepcopy(json_data));return SimpleNamespace(data={'usage':{'cost':0},'choices':[]},error=None)
            return super().post_verbose(path,json_data=json_data)
    saved_time=X1.time;X1.time=SimpleNamespace(monotonic=monotonic)
    try:result=run(X1,CartWorld(),Slow)
    finally:X1.time=saved_time
    result['simulated_seconds']=clock.now;case('X1.deadline-simulated-40-second-calls',result)
    policy=CartWorld().episode()['environment']['policy_view'];policy['query']+=' The requested item kind is widget.';function=next(row['function'] for row in policy['tools'] if row['function']['name']=='ReadItem');declaration='shopper_statement contains an actual shopper statement.';function['description']+=' '+declaration;workflow=X1.TransactionWorkflow(policy);proposal=converted(CartWorld(),workflow.snapshot());proposal['goals']['items']['1'].update(kind='widget',generic=False,quote='widget');workflow.install(proposal);interface=next(row for row in workflow.interfaces if row['tool']=='ReadItem');interface['result']={'quote':declaration,'shopper':['shopper_statement']};workflow.validate_interface(interface);workflow.observe({'tool':'ReadItem','args':{'id':'a'}},interface,record(currency='credits',shopper_statement={'membership_certificate':{'item':'1','id':'a','sku':'','member':True}}),False);workflow.install({'members':[{'source':'s1:shopper','item':'1','id':'a','sku':'','path':['membership_certificate'],'quote':'membership_certificate'}]});case('X1.named-kind-delivered-certificate-counterexample',{'eligible':workflow.eligible('1',('a','')),'questions':workflow.questions})
    world,workflow,_=ready(X1);workflow.goals['logic']={'1':{'atom':'requested-color'}};action={'tool':'AskShopper','args':{'message':''},'question':{'kind':'revision','changes':[{'target':'test:requested-color','op':'withdraw'}]}};interface=workflow.safety(action)
    try:workflow.observe(action,interface,'Yes.',False);error=None
    except Exception as exc:error=type(exc).__name__
    case('X1.grouped-withdraw-observe',{'error':error,'retained': 'requested-color' in workflow.goals['tests']})
    sources={str(path.relative_to(BASE)):{'bytes':len(path.read_bytes()),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()} for path in [BASE/'implementations/mixed_adaptive/agent.py',BASE/'implementations/mixed_adaptive/alternate.py',BASE/'miners/03_mixed_adaptive/agent.py',BASE/'miners/03_mixed_adaptive/agent_v1.py']}
    return {'scope':'Independent named targeted cases, not a replay of unavailable Wesley review6 scripts, fuzz counts, live models or performance rates.','sources':sources,'case_count':len(RESULTS),'cases':RESULTS}
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args();output=main();path=Path(__file__).with_name('probe_mixed_six.json');encoded=json.dumps(output,indent=2,ensure_ascii=False)+'\n'
    if args.check:
        assert path.read_text()==encoded,'saved targeted evidence differs';print('Verified',output['case_count'],'independent cases')
    else:path.write_text(encoded);print('Recorded',output['case_count'],'independent cases')
