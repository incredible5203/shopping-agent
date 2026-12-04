"""Independent, offline assessment probes for the reviewed multi agent_v1.

Run from private/oro:
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-agent-v1-assessment/probe_multi.py
No Wesley scratch probes, archived agents, network, or live inference are used.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests'))
import test_independent_family_contracts as f
from round4_cart_world import CartWorld,cart_contract

SOURCE=ROOT/'miners/02_multi_optimizer/agent_v1.py'
EXPECTED='012e17c8fa5d22ce8f978a4a2e7525d41c40156d316868a804aeb4771bd93044'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==EXPECTED
spec=importlib.util.spec_from_file_location('assessed_multi_v1',SOURCE)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
for key in ('INFERENCE_PROVIDER','SANDBOX_MODEL','ORO_MINER_MODEL_PIN'):os.environ.pop(key,None)
def no_network(*args,**kwargs):raise AssertionError('Network is forbidden in this assessment')
socket.create_connection=no_network
socket.socket=no_network


class Proxy(f.TraceProxy):
    def __init__(self,world,mutate=None,interpret=None,relate=None):
        super().__init__('multi_optimizer',world,compiled_mutator=mutate)
        self.interpret=interpret;self.relate=relate
    def output(self,payload):
        context=json.loads(payload['messages'][-1]['content'])
        system=payload['messages'][0]['content']
        if 'Interpret an actually opened listing' in system:
            value=super().output(payload)
            if self.relate:return self.relate(context,value)
            return value
        if 'Interpret only the fresh actual shopper reply' in system:
            if self.interpret:
                result=self.interpret(context)
                if result is not None:return result
            if context.get('kind')=='preference':
                return {'reply':{'answer':'unknown','quote':context['reply']},'revisions':[],'unresolved':[],
                        'clarification':{'status':'no_preference','quote':context['reply']}}
        value=super().output(payload)
        if 'Extract a shopping constraint-table contract' in system:
            for action in value['actions']:
                if action['role']=='detail':
                    action['records']['attributes']=['attributes']
                    action['records']['units']=['units']
                    action.pop('item',None)
        return value


class TransformWorld(f.World):
    transform=None
    def respond(self,envelope):
        result=super().respond(envelope)
        if self.transform:
            result=self.transform(envelope,copy.deepcopy(result))
            self.observations[-1]=copy.deepcopy(result['observation']);self.results[-1]=copy.deepcopy(result)
        return result


RESULTS=[]
def run(name,world,mutate=None,interpret=None,relate=None):
    proxy=Proxy(world,mutate,interpret,relate);m.ProxyClient=lambda **kwargs:proxy
    tables=[];original=m.CandidateTable
    class Capture(original):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);tables.append(self)
    m.CandidateTable=Capture
    events=[];error=None
    try:m.run_episode(world.episode(),telemetry=events)
    except Exception as exc:error=type(exc).__name__+': '+str(exc)
    finally:m.CandidateTable=original
    result={'case':name,'mode':'actual_entrypoint','error':error,'steps':len(world.calls),'inference_calls':len(proxy.requests),
            'finished':world.finished,'purchases':copy.deepcopy(world.purchases),'actions':copy.deepcopy(world.calls),
            'messages':[r['args']['message'] for r in world.calls if r['name']=='AskShopper'],
            'events':[e for e in events if e['event'] not in {'inference','compiled_object','store_profile','acquisition_mode'}],
            'pending':copy.deepcopy(tables[-1].pending) if tables else None,
            'repair_payloads':[json.loads(r['messages'][-1]['content'])['repair'] for r in proxy.requests if 'repair' in json.loads(r['messages'][-1]['content'])]}
    assert error is None,(name,error)
    assert len(world.calls)<=world.episode()['environment']['policy_view']['max_steps']
    RESULTS.append(result)
    return result


def answer(value):
    return lambda c:{'reply':{'answer':value,'quote':c['reply']},'revisions':[],'unresolved':[]}
def p(key,field,value,quote,op='eq',**extra):return {'id':key,'field':field,'op':op,'value':value,'unit':'','hard':True,'quote':quote,**extra}
def no_values(context,value):value['values']=[];return value
def limit(world,count):
    world.query=world.query.replace('four questions',f'{count} questions')
    return lambda c:c.update(question_limit={'value':count,'quote':f'{count} questions'})


# H1: harmless conditions, an underblocked condition, and explicit controls.
for i,reply in enumerate(['Yes, go ahead - but please be quick about it.','Yes please, if it is still in stock.',
                          'Yes. It must be in stock, of course.','Sounds great, why not? Go ahead.',
                          'Yes, as long as it costs under 25 credits.','Yes, if you first find a cheaper one.','Yes.']):
    run('H1_'+str(i),f.World(approval=True,replies=[reply]),interpret=answer('yes'))

# H2: ordered comparison does not store a shopper verdict; parent identity cannot make a SKU.
w=f.World(constraints=[p('cap','capacity',10000,'at least 10000 mAh',op='ge',unit='mAh')],
          products=[f.product(attributes={'capacity':'20000mAh'})],query_extra='Require at least 10000 mAh.')
run('H2_numeric_meaning',w,limit(w,26),answer('yes'))
w=f.World(products=[f.product(parent_record=True)])
parent_limit=limit(w,26)
def parent(c):
    parent_limit(c)
    next(a for a in c['actions'] if a['role']=='detail')['records']['parent']=['parent_record']
run('H2_parent_membership',w,parent,answer('yes'))
w=f.World(constraints=[p('cap','capacity',10000,'at least 10000 mAh',op='ge',unit='mAh')],
          products=[f.product(attributes={'capacity':20000},units={'capacity':'mAh'})],query_extra='Require at least 10000 mAh.')
run('H2_numeric_structured_control',w)

# H3: compare full negative explanation, neutral atom answer, and flat-ne control.
for style,reply in [('negated_explanation',"No, that doesn't satisfy it - Tritan is a plastic and I said no plastic."),
                    ('negated_neutral_yes','Yes.'),('flat_ne',"No, that doesn't satisfy it - Tritan is a plastic and I said no plastic.")]:
    rows=[f.product('a',price=20,attributes={'material':'Tritan copolyester'}),f.product('b',price=30,attributes={'material':'steel'})]
    w=f.World(products=rows,constraints=[p('plastic','material','plastic','not plastic',op='ne' if style=='flat_ne' else 'eq')])
    w.query='Buy one widget within 100 credits, not plastic. Use at most four questions.'
    w.shopper=lambda message,r=reply:r if 'Tritan' in message else 'Yes.' if 'condition ne' in message else 'No.'
    def graph(c,style=style):
        if style!='flat_ne':c['eligibility_by_item']={'1':{'not':{'atom':'plastic'}}}
    run('H3_'+style,w,graph,lambda c:answer('no' if c['reply'].startswith('No') else 'yes')(c),no_values)

# H4: hidden needs are disclosed only on their exact asked field; no fixed taxonomy is assumed.
for need in ['sugar','brand']:
    rows=[f.product('a',attributes={'color':'red','brand':'A','caffeine':True,'sugar':True}),
          f.product('b',attributes={'color':'red','brand':'B','caffeine':False,'sugar':False})]
    w=f.World(products=rows,approval=True)
    w.shopper=lambda message,need=need:'No sugar.' if need=='sugar' and 'sugar' in message else 'Brand B.' if need=='brand' and 'brand' in message else 'No preference.' if 'preference' in message else 'Yes.'
    def hidden(c,need=need):
        if c.get('kind')=='preference':
            text=c['reply']
            return {'reply':{'answer':'unknown','quote':text},'revisions':[],'unresolved':[],
                    'clarification':{'status':'answered','op':'eq','value':False if need=='sugar' else 'B','unit':'','hard':True,'quote':text} if text!='No preference.' else {'status':'no_preference','quote':text}}
    run('H4_hidden_'+need,w,limit(w,3),hidden)

# H5: an observed title-only requirement has no deterministic field-binding path.
w=f.World(products=[f.product('a',attributes={'color':'red','material':'plastic'}),
                    f.product('b',title='Red dishwasher-safe widget',attributes={'color':'red','material':'steel'})],approval=True,
          replies=['No preference on material, but it has to be dishwasher-safe.','Yes.'])
def missing(c):
    text=c['reply']
    if 'dishwasher' in str(text):
        return {'reply':{'answer':'unknown','quote':text},'revisions':[{'target':'predicate:dishwasher','op':'add','new_value':{'item':'1','field':'dishwasher_safe','op':'eq','value':True,'unit':'','hard':True},'quote':'it has to be dishwasher-safe','explicit':True}],'unresolved':[],
                'clarification':{'status':'no_preference','quote':text}}
run('H5_title_only_new_need',w,interpret=missing)

# H6a: no-quantity cart rows; omitted cart prerequisite is a separate compiler failure.
for require_cart in [True,False]:
    w=CartWorld('baseline')
    add=next(t['function'] for t in w.tools if t['function']['name']=='AddToCart')
    add['description']='Add a specific variant to the cart.'
    add['parameters']['properties'].pop('quantity');add['parameters']['required']=['id']
    finish=w.tools[3]['function'];finish['description']='Place the order for a variant in the cart. Ends the session.'
    def mutate(c,w=w,required=require_cart):
        if required:
            cart_contract('multi_optimizer',w,c)
            a=next(a for a in c['actions'] if a['role']=='cart_add');a['slots'].pop('quantity')
        c['requires_cart']=required
    original=w.respond
    def respond(envelope,original=original,w=w):
        # The external tool adds the one requested variant but omits quantities in its rows.
        adjusted=copy.deepcopy(envelope)
        if adjusted['action']['name']=='AddToCart':adjusted['action']['args']['quantity']=1
        result=original(adjusted)
        # Quantity=1 is external simulator bookkeeping, not an agent argument.
        w.envelopes[-1]=copy.deepcopy(envelope);w.calls[-1]=copy.deepcopy(envelope['action'])
        if envelope['action']['name'] in {'AddToCart','ReadCart'}:
            for row in result['observation'].get('lines',[]):row.pop('quantity',None)
            w.observations[-1]=copy.deepcopy(result['observation']);w.results[-1]=copy.deepcopy(result)
        if envelope['action']['name']=='Finish' and not w.cart_lines:
            w.finished=False
            w.successful_orders.clear()
            result={'observation':{'error':{'code':'cart_precondition_not_met'}},'finished':False}
            w.observations[-1]=copy.deepcopy(result['observation']);w.results[-1]=copy.deepcopy(result)
        return result
    w.respond=respond
    run('H6_no_quantity_cart_'+str(require_cart),w,mutate)

# H6b: even full search records cannot become opened without a detail action.
for full in [False,True]:
    w=TransformWorld();w.summary_metadata=full
    if not full:w.transform=lambda e,r:{**r,'observation':{**r['observation'],'items':['a']}} if e['action']['name']=='FindItems' else r
    def no_detail(c,full=full):
        detail=next(a for a in c['actions'] if a['role']=='detail')
        c['actions'].remove(detail)
        if full:next(a for a in c['actions'] if a['role']=='search')['records']=copy.deepcopy(detail['records'])|{'rows':['items']}
    run('H6_search_only_'+str(full),w,no_detail)

for reply in [{'reply':'Yes.','turn':1},{'sent':True,'reply':'Yes.'},{'reply':'Yes.'}]:
    run('H6_reply_'+str(len(reply))+'_'+str(next(iter(reply))),f.World(approval=True,replies=[reply]))

# H7: exact span slip; explicit incomplete and invalid required duty stay blocking.
for kind in ['span','incomplete','empty_duty']:
    w=f.World(approval=True)
    def invalid(c,kind=kind,w=w):
        if kind=='span':c.update(coverage_complete=True,clauses=[{'span':[1,len(w.query)],'quote':w.query,'kind':'item','targets':['1']}])
        elif kind=='incomplete':c['coverage_complete']=False
        else:c['duties'][0]['action']['args']={}
    run('H7_'+kind,w,invalid)
w=f.World(approval=True)
def valid_ledger(c):c.update(coverage_complete=True,clauses=[{'span':[0,len(w.query)],'quote':w.query,'kind':'context','targets':[]}])
run('H7_valid_context_ledger_control',w,valid_ledger)

# H8 stock; numeric and boolean controls distinguish unsupported text from general failure.
for stock in ['In stock','Only 2 left',True,2]:run('H8_stock_'+str(stock),f.World(products=[f.product(stock=stock)]))

# M1 no general no-effect contract: failed result must not authorize alternate dispatch.
for shape in ['error','status','recoverable']:
    w=TransformWorld(products=[f.product('a'),f.product('b',price=40)])
    rejected=[False]
    def business(envelope,result,shape=shape,w=w,rejected=rejected):
        if envelope['action']['name']=='Finish' and not rejected[0]:
            rejected[0]=True;w.finished=False;w.products[0]['in_stock']=False
            return {'observation':{'error':{'code':'stockout'},**({'recoverable':True} if shape=='recoverable' else {})} if shape!='status' else {'status':'rejected'},'finished':False}
        return result
    w.transform=business
    run('M1_'+shape,w)
w=TransformWorld(products=[f.product('a'),f.product('b',price=40)])
declared='Buy the exact selected products. Rejected actions place no order and return refusal.'
w.tools[3]['function']['description']=declared
rejected=[False]
def declared_refusal(envelope,result):
    if envelope['action']['name']=='Finish' and not rejected[0]:
        rejected[0]=True;w.finished=False;w.products[0]['in_stock']=False
        return {'observation':{'refusal':'The variant is unavailable.'},'finished':False}
    return result
w.transform=declared_refusal
def declare(c):next(a for a in c['actions'] if a['role']=='purchase')['result_contract']={'quote':declared,'refusal_path':['refusal']}
run('M1_declared_no_order_without_recoverable',w,declare)

# M2 factual counterquestion: three total messages, or the unlimited control.
for count in [3,20]:
    w=f.World(approval=True,replies=['What is the total price?','OK.','Yes.'])
    run('M2_counterquestion_'+str(count),w,limit(w,count))
w=f.World(approval=True,products=[f.product('a',attributes={'color':'red','brand':'A'}),f.product('b',attributes={'color':'red','brand':'B'})])
approvals=[0]
def limited_shopper(message):
    if 'preference' in message:return 'No preference.'
    approvals[0]+=1
    return 'What is the total price?' if approvals[0]==1 else 'Yes.'
w.shopper=limited_shopper
run('M2_counterquestion_after_optional',w,limit(w,3))
run('M2_OK_approval_control',f.World(approval=True,replies=['OK.']))

# M3 mismatch remains unknown; source-grounded numeric relation conversion is not payable conversion.
w=f.World(products=[f.product(price=3,currency='USD')],budget=450)
w.query=w.query.replace('450 credits','450 US cents')
run('M3_money_unit',w,lambda c:c['budget'].update(unit='US cents',quote='450 US cents'))

# M5 non-record detail resets other evidence; relation labels have no acquisition path.
for shape in ['string','list']:
    w=TransformWorld()
    w.transform=lambda e,r,shape=shape:{**r,'observation':'Temporarily unavailable' if shape=='string' else ['unstructured']} if e['action']['name']=='ReadItem' else r
    run('M5_detail_'+shape,w)
w=TransformWorld()
w.transform=lambda e,r:{**r,'observation':[r['observation']]} if e['action']['name']=='ReadItem' else r
run('M5_valid_list_records_control',w)
w=f.World(products=[f.product('a',attributes={'brand':'Samsung Electronics'})],query_extra='Brand must match ref.')
w.products.append(f.product('ref',kind='gadget',attributes={'brand':'Samsung'}))
def label_relation(c):c['relations']=[{'id':'brandmatch','left':{'item':'1','field':'brand'},'op':'eq','reference':{'id':'ref','sku':'','field':'brand'},'quote':'Brand must match ref','hard':True}]
run('M5_relation_labels',w,label_relation)

# Low severity representation and retrieval observations.
w=f.World(complete=False,products=[f.product(stock=False)])
w.tools[0]['function']['parameters']['properties']['k']={'type':'integer','default':10,'maximum':100}
run('L1_implicit_default_k',w)
w=f.World(quantity=2,products=[f.product(stock=2)])
def shared(c):
    c['items'][0]['quantity']=1
    c['items'].append({**c['items'][0],'key':'2'})
run('L2_shared_purchase_lines',w,shared)

# M4 direct table proof-bound test, not a claim about a paid/live run.
w=f.World(optimize=True,products=[f.product(str(i),price=i+1,stock=100) for i in range(16)])
c=f.multi_request(w);c['items']=[{**c['items'][0],'key':str(i)} for i in range(1,4)];c['predicates']=[]
t=m.CandidateTable(w.query,w.tools,c)
search=next(a for a in c['actions'] if a['role']=='search')
t.ingest(search,{'items':[{'id':r['id'],'title':r['title']} for r in w.products],'total':16,'has_more':False},'1')
detail=next(a for a in c['actions'] if a['role']=='detail')
for i,row in enumerate(w.products):
    source=str(i+2);a=copy.deepcopy(detail);a['args']={'id':row['id']};t.ingest(a,row,source)
    for item in t.items:t.members[(item,row['id'],'')]={'member':True,'revision':t.offers[(row['id'],'')].revision,'intent':m.canonical(('widget',{}))}
for bound in [4096,5000]:
    start=time.perf_counter();decision=t.best_basket(limit=bound);elapsed=time.perf_counter()-start
    RESULTS.append({'case':'M4_bound_'+str(bound),'mode':'direct_current_table','status':decision['status'],'reason':decision['reason'],'search':decision.get('search'),'elapsed_seconds':elapsed,'lines':decision['lines']})

output={'reviewed_source':str(SOURCE.relative_to(ROOT)),'sha256':EXPECTED,'source_bytes':SOURCE.stat().st_size,
        'method':'Independent scripted actual-entrypoint scenarios and two direct proof-bound controls; not a replay of absent Wesley probes.',
        'network_disabled':True,'purchases_field_meaning':'Fixture purchase action dispatches, including a deliberately rejected attempt; finished is the terminal-outcome flag.',
        'cases':RESULTS}
by_name={row['case']:row for row in RESULTS}
checks=[]
def check(name,condition):assert condition,name;checks.append(name)
for name in ['H1_0','H1_1','H1_2']:
    check(name+' blocks harmless qualified approval',not by_name[name]['purchases'])
check('H1 unsafe as-long-as condition',bool(by_name['H1_4']['purchases']))
check('H1 ordinary yes control',bool(by_name['H1_6']['purchases']))
for name in ['H2_numeric_meaning','H2_parent_membership']:
    check(name+' repeated 24 times',len(by_name[name]['messages'])==24 and len(set(by_name[name]['messages']))==1)
check('H2 structured-unit control',bool(by_name['H2_numeric_structured_control']['purchases']))
for name,expected in [('H3_negated_explanation','a'),('H3_negated_neutral_yes','b'),('H3_flat_ne','b')]:
    check(name+' selection',by_name[name]['purchases'][0]['lines'][0]['id']==expected)
check('H4 alphabetical generation',[message.split('preference for ')[1].split('?')[0] for message in by_name['H4_hidden_sugar']['messages'][:2]]==['brand','caffeine'])
check('H4 hidden need remains undisclosed',by_name['H4_hidden_sugar']['purchases'][0]['lines'][0]['id']=='a')
check('H4 disclosed-brand control',by_name['H4_hidden_brand']['purchases'][0]['lines'][0]['id']=='b')
check('H5 unresolvable pending need',len(by_name['H5_title_only_new_need']['messages'])==2 and bool(by_name['H5_title_only_new_need']['pending']))
check('H6 cart presence without quantity blocks',not by_name['H6_no_quantity_cart_True']['purchases'])
check('H6 omitted prerequisite attempts unadded order',bool(by_name['H6_no_quantity_cart_False']['purchases']) and not by_name['H6_no_quantity_cart_False']['finished'])
for name in ['H6_search_only_False','H6_search_only_True']:
    check(name+' blocks',not by_name[name]['purchases'])
for name in ['H7_span','H7_incomplete','H7_empty_duty']:
    check(name+' zero-step',by_name[name]['steps']==0 and len(by_name[name]['repair_payloads'])==1)
check('H7 context clauses need no invented reserved targets',by_name['H7_valid_context_ledger_control']['finished'])
for value in ['In stock','Only 2 left']:check('H8 '+value+' stays unknown',not by_name['H8_stock_'+value]['purchases'])
for value in ['True','2']:check('H8 '+value+' control',bool(by_name['H8_stock_'+value]['purchases']))
for shape in ['error','status']:check('M1 '+shape+' no alternate dispatch',len(by_name['M1_'+shape]['purchases'])==1 and not by_name['M1_'+shape]['finished'])
check('M1 declared no-order counterexample',len(by_name['M1_declared_no_order_without_recoverable']['purchases'])==2 and by_name['M1_declared_no_order_without_recoverable']['finished'])
check('M2 three messages can suffice',len(by_name['M2_counterquestion_3']['messages'])==3 and by_name['M2_counterquestion_3']['finished'])
check('M2 optional question exhausts recovery reserve',len(by_name['M2_counterquestion_after_optional']['messages'])==2 and not by_name['M2_counterquestion_after_optional']['finished'])
check('M2 OK can be interpreted as approval',by_name['M2_OK_approval_control']['finished'])
check('M3 no invented monetary conversion',not by_name['M3_money_unit']['purchases'])
for shape in ['string','list']:check('M5 '+shape+' repeatedly re-read',sum(row['name']=='ReadItem' for row in by_name['M5_detail_'+shape]['actions'])>=10)
check('M5 valid list records are supported',by_name['M5_valid_list_records_control']['finished'])
check('M5 selected label relation remains unknown',not by_name['M5_relation_labels']['messages'] and not by_name['M5_relation_labels']['purchases'])
check('M4 bounded proof gap',by_name['M4_bound_4096']['status']=='unknown' and by_name['M4_bound_5000']['status']=='ready')
check('L1 implicit default shrinks',any(row['name']=='FindItems' and row['args'].get('k')==2 for row in by_name['L1_implicit_default_k']['actions']))
check('L2 aggregate logical quantities preserved',sum(line['quantity'] for line in by_name['L2_shared_purchase_lines']['purchases'][0]['lines'])==2)
output['assertion_checks']=checks
dest=Path(__file__).with_suffix('.json');dest.write_text(json.dumps(output,indent=2,ensure_ascii=False,default=str)+'\n')
print(json.dumps({'output':str(dest.relative_to(ROOT)),'cases':len(RESULTS),'assertion_checks':len(checks),'entrypoint_cases':sum(r['mode']=='actual_entrypoint' for r in RESULTS),'direct_cases':sum(r['mode']!='actual_entrypoint' for r in RESULTS)},sort_keys=True))
