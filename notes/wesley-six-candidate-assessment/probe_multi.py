"""Independent review-six probes; current multi sources only, scripted/offline.

Run from private/oro with PYTHONPATH=/tmp/oro-private-test-deps
PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-assessment/probe_multi.py
No original Wesley review6 scripts are available; this is not a replay.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import signal
import socket
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
import test_independent_family_contracts as f
from test_multi_v2_remediation import EvidenceProxy,condition
from round4_cart_world import CartWorld,cart_contract
from src.agent.proxy_client import ProxyClient

SOURCES={'M0':('agent.py','f75a7b8bb14bd6f5470c8251f67bee904287d1ac0b8a5d0a9b3d9b09f599ce08'),
         'M1':('alternate.py','7fa8a70405dd22ad090b119230db26409ec88ffcba307d99873b66a46415d85b')}
PROTECTED={}
for family,directory in f.DIRECTORIES.items():
    for source,artifact in [('agent.py','agent.py'),('alternate.py','agent_v1.py')]:
        for path in [ROOT/'implementations'/family/source,ROOT/'miners'/directory/artifact]:
            PROTECTED[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
for key in ('INFERENCE_PROVIDER','SANDBOX_MODEL','ORO_MINER_MODEL_PIN'):os.environ.pop(key,None)
def no_network(*args,**kwargs):raise AssertionError('Network forbidden in assessment')
socket.socket=no_network
socket.create_connection=no_network

class Clock:
    """Only the agent's deadline clock; a tight no-action loop expires quickly."""
    def __init__(self):self.polls=0
    def monotonic(self):self.polls+=1;return self.polls*.1
    def sleep(self,seconds):pass

def load(engine):
    file,expected=SOURCES[engine];path=ROOT/'implementations/multi_optimizer'/file
    assert hashlib.sha256(path.read_bytes()).hexdigest()==expected
    spec=importlib.util.spec_from_file_location('review6_independent_'+engine,path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module

RESULTS=[]
def run(name,engine,world,mutate=None,respond=None,reject=None,max_steps=None,pin=None):
    if pin:os.environ['ORO_MINER_MODEL_PIN']=pin
    m=load(engine);proxy=EvidenceProxy('multi_optimizer',world,compiled_mutator=mutate,respond=respond,reject=reject)
    m.ProxyClient=lambda **kwargs:proxy
    clock=Clock();m.time=clock;events=[];captured=[]
    old=m.CandidateTable if engine=='M0' else m.FrontierLedger
    class Capture(old):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);captured.append(self)
    if engine=='M0':m.CandidateTable=Capture
    else:m.FrontierLedger=Capture
    episode=world.episode()
    if max_steps:episode['environment']['policy_view']['max_steps']=max_steps
    error=None;start=time.process_time()
    def timeout(*_):raise TimeoutError('independent 8-second CPU/wall safety cap')
    previous=signal.signal(signal.SIGALRM,timeout);signal.alarm(8)
    try:m.run_episode(episode,telemetry=events)
    except Exception as exc:error=type(exc).__name__+': '+str(exc)
    finally:signal.alarm(0);signal.signal(signal.SIGALRM,previous)
    if pin:os.environ.pop('ORO_MINER_MODEL_PIN',None)
    state=captured[-1] if captured else None
    signatures=[]
    for payload in proxy.requests:
        context=json.loads(payload['messages'][-1]['content'])
        if 'reply' in context:signatures.append({'model':payload['model'],'kind':context.get('kind'),'reply':context['reply']})
    row={'case':name,'engine':engine,'mode':'actual_entrypoint','error':error,'steps':len(world.calls),'finished':world.finished,
         'purchases':copy.deepcopy(world.purchases),'actions':copy.deepcopy(world.calls),'inference_calls':len(proxy.requests),
         'reply_models':signatures,'clock_polls':clock.polls,'process_seconds':round(time.process_time()-start,6),
         'pending':copy.deepcopy(state.pending) if state else None,
         'duties':copy.deepcopy(state.duties) if state else None,
         'request_revision':getattr(state,'request_revision',getattr(state,'epoch',None)) if state else None,
         'events':[e for e in events if e['event'] not in {'inference','store_profile','compiled_object','acquisition_mode'}],
         'repairs':[json.loads(r['messages'][-1]['content'])['repair'] for r in proxy.requests if 'repair' in json.loads(r['messages'][-1]['content'])]}
    if state and engine=='M0':
        row['clarifications']=copy.deepcopy(state.clarifications)
        row['stock_evidence']=copy.deepcopy(state.availability)
    RESULTS.append(row)
    print(name,engine,'steps',row['steps'],'buy',bool(row['purchases']),'finished',row['finished'],'error',error,flush=True)
    return row

def reply_budget(context,value,system):
    if context.get('reply') in ('No, keep it under 50 credits.','Yes, but keep it under 50 credits.'):
        text=context['reply'];value.update(reply={'answer':'no' if text.startswith('No') else 'yes','quote':text},revisions=[{'target':'budget','op':'replace','new_value':{'value':50,'unit':'credits'},'quote':text,'explicit':True}],unresolved=[])
    return value

def stock_reading(context,value,system):
    if 'actually opened listing' in system:
        raw=context['observation']
        if isinstance(raw.get('in_stock'),str):value['availability']=[{'id':raw['id'],'sku':raw.get('sku',''),'source':context['source'],'quote':raw['in_stock'],'value':True}]
    return value

def hidden_world(stock=True,reveal='sugar',disclose_on='own'):
    rows=[f.product('c1',kind='cola',price=20,stock=stock,attributes={'caffeine':'regular','sugar':'regular'}),
          f.product('c2',kind='cola',price=30,stock=stock,attributes={'caffeine':'none','sugar':'none'})]
    world=f.World(products=rows,approval=True,constraints=[])
    world.query='Buy one cola within 100 credits. Ask for approval before buying.'
    text='Sugar must be none.' if reveal=='sugar' else 'Caffeine must be none.'
    def shopper(message):
        if 'Atomic fact' in message or 'Atomic comparison' in message:
            return 'No.' if '=regular eq none' in message else 'Yes.'
        if 'preference' in message.casefold():
            if disclose_on=='first' or reveal in message: return text
            return 'No preference.'
        return 'Yes.'
    world.shopper=shopper
    def mutate(c):
        c['items'][0].update(kind='cola',quote='cola');c['question_limit']=None
        next(a for a in c['actions'] if a['role']=='search')['args']['query']='cola'
    def respond(context,value,system):
        stock_reading(context,value,system)
        if 'actually opened listing' in system:
            raw=context['observation'];fields=raw.get('attributes',{})
            value['values']=[{'item':str(rule['item']),'id':raw['id'],'sku':raw.get('sku',''),'field':rule['field'],'actual':fields[rule['field']],'expected':rule.get('value'),'relation':'equal' if fields[rule['field']]==rule.get('value') else 'different','source':context['source'],'quote':str(fields[rule['field']])} for rule in context['predicates'].values() if rule['field'] in fields and rule['op'] in ('eq','ne')]
        if context.get('reply')==text:
            value.update(reply={'answer':'unknown','quote':text},clarification={'status':'no_preference','quote':text},revisions=[{'target':'predicate:need','op':'add','new_value':{'item':'1','field':reveal,'op':'eq','value':'none','unit':'','hard':True},'quote':text,'explicit':True}],unresolved=[])
    # Keep function explicit rather than returning None from the callback.
        return value
    return world,mutate,respond

for engine in SOURCES:
    run('baseline',engine,f.World())
    for response in ['Yes.','Yes, that was just a reminder.']:
        run('qualified_scope_'+('literal' if response=='Yes.' else 'natural'),engine,f.World(approval=True,replies=['Yes, but please be quick.',response,'Yes.']))
    for response in ['Yes.','Yes, 20000mAh is plenty.']:
        world=f.World(products=[f.product(attributes={'capacity':'20000mAh'})],constraints=[condition('cap','capacity',10000,'at least 10000 mAh',op='ge',unit='mAh')],query_extra='Require at least 10000 mAh.',replies=[response])
        run('ordered_meaning_'+('literal' if response=='Yes.' else 'natural'),engine,world)
    for stock in [True,'In stock']:
        for disclose in ['own','first']:
            world,mutate,respond=hidden_world(stock,'sugar',disclose)
            run('hidden_sugar_'+str(stock)+'_'+disclose,engine,world,mutate,respond)
    world,mutate,respond=hidden_world('In stock','caffeine','own')
    run('revealed_caffeine_text_stock',engine,world,mutate,respond)
    for price in [30,60]:
        run('budget_revision_'+str(price),engine,f.World(products=[f.product(price=price),f.product('b',price=40)],approval=True,replies=['No, keep it under 50 credits.','Yes.']),respond=reply_budget)
    world=f.World(products=[f.product('a',price=20,attributes={'color':'red','quality':1}),f.product('b',price=30,attributes={'color':'red','quality':2}),f.product('c',price=40,attributes={'color':'red','quality':3})])
    world.query='Buy one red widget within 100 credits. Any Pareto non-dominated option minimizing price and maximizing quality is acceptable. Use at most four questions.'
    def pareto(c):c['objective']={'mode':'pareto','scope':'item','criteria':[{'field':'@price','direction':'min'},{'field':'quality','direction':'max'}],'quote':'Pareto non-dominated option minimizing price and maximizing quality'}
    run('pareto_any_member',engine,world,pareto)
    world=f.World();world.query+=' Return the entire frontier.'
    run('full_frontier_no_output_action',engine,world,lambda c:c.update(objective={'mode':'frontier','scope':'item','criteria':[{'field':'@price','direction':'min'}],'quote':'entire frontier'}))
    world=CartWorld('baseline');world.query+=' Ask for approval before adding anything to the cart.'
    def pre_cart(c):
        cart_contract('multi_optimizer',world,c);c['duties'][0].update(when='before_cart',quote='Ask for approval before adding anything to the cart')
    run('approval_before_cart',engine,world,pre_cart)
    world=CartWorld('baseline');world.quote=False;world.tools=[row for row in world.tools if row['function']['name']!='QuoteCart']
    world.query='Buy one red widget within 100 credits. Add the selected products to the cart and inspect the resulting cart before buying. Ask for approval before adding anything to the cart. Use at most four questions.'
    run('approval_before_cart_price_only',engine,world,pre_cart)
    world=CartWorld('baseline');world.quote=False;world.tools=[row for row in world.tools if row['function']['name']!='QuoteCart']
    world.tools[-1]['function']['description']='Read current cart exact product IDs, SKUs and quantities.'
    world.query='Buy one red widget within 100 credits. Add the selected products to the cart and inspect the resulting cart before buying. Ask for approval before adding anything to the cart. Use at most four questions.'
    def pre_cart_no_final_cost(c):
        pre_cart(c);next(a for a in c['actions'] if a['role']=='cart_view').pop('payable',None)
    run('approval_before_cart_no_payable_view',engine,world,pre_cart_no_final_cost)
    world=f.World(approval=True,replies=['Yes.',{'error':'message delivery failed'},'Yes.']);world.query+=' After approval send me a selected-item report.'
    def after_message(c):
        c['duties'].append({'key':'report','kind':'message','when':'after_approval','depends_on':['approval'],'quote':'After approval send me a selected-item report','action':{'tool':'AskShopper','args':{'message':'Selected item report.'}},'expects_reply':False})
    run('after_approval_message_error',engine,world,after_message)
    def fail_first_listing(n,payload):
        if 'actually opened listing' in payload['messages'][0]['content'] and n<=3:return {'error':{'message':'503 service unavailable','status':503}}
        return NotImplemented
    run('listing_503_one_bad_listing',engine,f.World(products=[f.product('a'),f.product('b')]),reject=fail_first_listing)
    run('single_503_fallback_control',engine,f.World(products=[f.product('a'),f.product('b')]),reject=lambda n,payload:{'error':{'message':'503 service unavailable','status':503}} if n==2 else NotImplemented)
    run('counterquestion_info_ok',engine,f.World(approval=True,replies=['What is the total price?','OK.','Yes.']),lambda c:c.update(question_limit=None))
    for key in ['choice_groups','eligibility_by_item','relations']:
        run('optional_null_'+key,engine,f.World(),lambda c,key=key:c.update({key:None}))
    def bad_pattern(c):pass
    world=f.World();world.tools[1]['function']['parameters']['properties']['id']['pattern']=r'\p{L}+'
    run('nonpython_schema_pattern',engine,world)
    run('tight_six_steps',engine,f.World(approval=True,replies=['Yes.']),max_steps=6)
    run('tight_six_steps_two_candidates',engine,f.World(products=[f.product('a'),f.product('b',price=40)],approval=True,replies=['Yes.']),max_steps=6)
    # Harmless separators versus meaningful uncovered operators are separate.
    for suffix in ['.','<']:
        world=f.World();world.query=world.query.strip()+suffix
        def gap(c):c.update(coverage_complete=True,clauses=[{'quote':world.query[:-1],'span':[0,len(world.query)-1],'kind':'item','targets':['1','budget','question_limit']}])
        run('coverage_gap_'+suffix,engine,world,gap)
    world=f.World();world.query=world.query.replace('widget','Widget')
    run('kind_quote_case',engine,world)
    world=f.World();world.query=world.query.replace('widget','Widget')
    run('kind_case_actual_quote',engine,world,lambda c:c['items'][0].update(quote='Widget'))
    run('unapproved_pin_telemetry',engine,f.World(),pin='unapproved/model')
    run('objective_price_unreserved',engine,f.World(optimize=True),lambda c:c['objective']['criteria'][0].update(field='price'))
    run('objective_reserved_price_control',engine,f.World(optimize=True))
    for text,op,val in [("Red doesn't matter anymore.",'withdraw',None),('Red is not essential.','set-strength',False)]:
        world=f.World(products=[f.product('a',price=30),f.product('b',price=40,color='blue')],approval=True,replies=[text,'Yes.'])
        def revision_words(context,value,system):
            if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:color','op':op,'new_value':val,'quote':text,'explicit':True}],unresolved=[])
            return value
        run('revision_words_'+op,engine,world,respond=revision_words)
    world=f.World(products=[f.product('a',price=30,color='blue'),f.product('b',price=40)],approval=True,constraints=[condition('color','color','blue','blue')],replies=['Keep red, not blue.','Yes.'])
    world.query=world.query.replace('red widget','blue widget')
    def keep_red(context,value,system):
        if context.get('reply')=='Keep red, not blue.':value.update(reply={'answer':'unknown','quote':context['reply']},revisions=[{'target':'predicate:color','op':'replace','new_value':'red','quote':context['reply'],'explicit':True}],unresolved=[])
        return value
    run('revision_keep_red_not_blue',engine,world,respond=keep_red)
    world=f.World(products=[f.product('a',price=60),f.product('b',price=40,color='blue')],approval=True)
    text='Yes, but keep it under 50 credits; buy blue instead.';world.replies=[text,'Yes.']
    def budget_and_color(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'yes','quote':text},revisions=[{'target':'budget','op':'replace','new_value':{'value':50,'unit':'credits'},'quote':text,'explicit':True},{'target':'predicate:color','op':'replace','new_value':'blue','quote':text,'explicit':True}],unresolved=[])
        return value
    run('budget_color_valid_new_proposal',engine,world,respond=budget_and_color)
    world=f.World(products=[f.product('c1',kind='cola',price=20,attributes={'brand':'A','caffeine':'regular','package':'can','sugar':'regular'}),f.product('c2',kind='cola',price=30,attributes={'brand':'B','caffeine':'none','package':'bottle','sugar':'none'})],approval=True,constraints=[])
    world.query='Buy one cola within 100 credits. Ask for approval before buying.'
    world.shopper=lambda message:'Sugar must be none.' if 'sugar' in message else 'No preference.' if 'preference' in message else 'Yes.'
    def hidden_four(c):c['items'][0].update(kind='cola',quote='cola');c['question_limit']=None;next(a for a in c['actions'] if a['role']=='search')['args']['query']='cola'
    def four_reply(context,value,system):
        if context.get('kind')=='preference' and 'sugar' in context['question']:value['clarification']={'status':'answered','op':'eq','value':'none','unit':'','hard':True,'quote':context['reply']}
        return value
    run('unasked_hidden_sugar_four_fields',engine,world,hidden_four,four_reply)
    world=f.World(products=[f.product('c1',kind='cola',price=20,stock='In stock',attributes={'brand':'A','caffeine':'regular','package':'can','sugar':'regular'}),f.product('c2',kind='cola',price=30,stock='In stock',attributes={'brand':'B','caffeine':'none','package':'bottle','sugar':'none'})],approval=True,constraints=[])
    world.query='Buy one cola within 100 credits. Ask for approval before buying.'
    world.shopper=lambda message:'Sugar must be none.' if 'sugar' in message else 'No preference.' if 'preference' in message else 'Yes.'
    def four_text(context,value,system):return four_reply(context,stock_reading(context,value,system),system)
    run('unasked_hidden_sugar_four_fields_text_stock',engine,world,hidden_four,four_text)
    for count,width in [(3,4),(4,10)]:
        kinds=['widget','gadget','device','accessory'][:count]
        products=[f.product(kind+str(i),kind=kind,price=10+i,stock=10) for kind in kinds for i in range(width)]
        world=f.World(products=products,budget=1000)
        world.query='Buy one red '+', one red '.join(kinds)+' within 1000 credits. Use at most four questions.'
        world.catalog_by_query={kind:[p['id'] for p in products if p['category']==kind] for kind in kinds}
        def joint(c):
            base=copy.deepcopy(c['items'][0]);c['items']=[{**base,'key':str(i+1),'kind':kind,'quote':kind} for i,kind in enumerate(kinds)]
            pred=copy.deepcopy(c['predicates'][0]);c['predicates']=[{**pred,'key':'red'+str(i+1),'item':str(i+1)} for i in range(count)]
            search=copy.deepcopy(next(a for a in c['actions'] if a['role']=='search'))
            c['actions']=[a for a in c['actions'] if a['role']!='search']+[dict(copy.deepcopy(search),item=str(i+1),args={'query':kind}) for i,kind in enumerate(kinds)]
        run('entry_joint_'+str(count)+'x'+str(width),engine,world,joint,max_steps=64)

# Direct finite proof experiments complement entrypoints without claiming CPU races.
for engine in SOURCES:
    m=load(engine);world=f.World(products=[f.product(str(i),price=i+1,stock=100) for i in range(27)])
    world.query='Buy three red widgets within 100 credits. Choose the cheapest final payable total. Use at most four questions.'
    c=f.multi_request(world)
    for action in c['actions']:
        if action['role']=='detail':action['records'].update(attributes=['attributes']);action.pop('item',None)
    c['items']=[{**c['items'][0],'key':str(i),'quantity':1} for i in range(1,4)]
    c['predicates']=[{**c['predicates'][0],'key':'red'+str(i),'item':str(i)} for i in range(1,4)]
    c['budget']['value']=100
    for objective,criteria in [('none',[]),('lexicographic',[{'field':'@payable_total','direction':'min'}]),('lexicographic',[{'field':'@price','direction':'min'}])]:
        c['objective']={'mode':objective,'scope':'item' if criteria and criteria[0]['field']=='@price' else 'basket','criteria':criteria,'quote':'cheapest final payable total' if objective!='none' else ''}
        state=m.CandidateTable(world.query,world.tools,c) if engine=='M0' else m.FrontierLedger(world.query,world.tools,c)
        for i,raw in enumerate(world.products):
            action=state.action('detail');source=str(i+1)
            if engine=='M0':state.ingest(action,raw,source=source)
            else:state.ingest(action,raw,i+1)
            meanings={'meanings':[{'item':item,'id':raw['id'],'sku':'','member':True,'quote':raw['title'],'source':source} for item in state.items]}
            if engine=='M0':state.interpret_records(meanings,source)
            else:state.relate(meanings,source)
        if engine=='M0':state.ingest(state.action('search'),{'items':[{'id':r['id']} for r in world.products],'total':27,'has_more':False},source='scope')
        else:state.ingest(state.action('search'),{'items':[{'id':r['id']} for r in world.products],'total':27,'has_more':False},28)
        start=time.process_time();error=None
        try:decision=state.best_basket() if engine=='M0' else state.frontier(28)
        except Exception as exc:decision={};error=type(exc).__name__+': '+str(exc)
        RESULTS.append({'case':'direct_3x27_'+(criteria[0]['field'] if criteria else 'none'),'engine':engine,'mode':'direct_current_ledger','decision':decision,'error':error,'process_seconds':round(time.process_time()-start,6)})

assert all(hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest for path,digest in PROTECTED.items())
output={'schema_version':1,'head':'3aeecaca518479ce0840c89cd4baa1ea60f17933','method':'independent scripted reproduction, not replay; no network or archived execution','protected_sha256':PROTECTED,'clock':'agent-only monotonic increments 0.1 seconds per poll, not measured elapsed latency','results':RESULTS}
def serial(value):
    if isinstance(value,dict):return {str(k):serial(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [serial(v) for v in value]
    if type(value) not in (str,int,float,bool,type(None)):return str(value)
    return value
Path(__file__).with_suffix('.json').write_text(json.dumps(serial(output),indent=2)+'\n')
print('TOTAL',len(RESULTS))
