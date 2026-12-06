"""Native MIXED policy choices; frozen common controls and invented stores.

The protocol interpreter is scripted. Question/menu choice is performed by
the actual runtime, separately from any claim about live model accuracy.
Controls load committed source bytes, without a permanent /tmp dependency.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

import pytest

from test_mining_runtime import TOOLS, plan, record, requirement
from test_mixed_round4_remediation import CartWorld, ScriptedProxy
from test_mixed_alternate_contracts import TransactionProxy, ready
from test_mixed_r3_remediation import target


BASE=Path(__file__).resolve().parents[1]
COMMON='d90ceede6513bab0a37c72b6f77636b3f3343eef'
COMMON_HASHES={'agent.py':'a31119a8982ffea231050fa750b9807dd4126facd0f0ba8e8dde02b2d0c2bddd',
               'alternate.py':'85f650c5fdc5c71b037781cfb41ac36c01773f1f6e95cf67394ff78a41a9cc99'}


def load(path,label):
    spec=importlib.util.spec_from_file_location('mixed_policy_'+label,path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope='module')
def modules(tmp_path_factory):
    folder=tmp_path_factory.mktemp('mixed_common_control')
    result={}
    for filename in COMMON_HASHES:
        content=subprocess.check_output(['git','show',COMMON+':implementations/mixed_adaptive/'+filename],cwd=BASE)
        assert hashlib.sha256(content).hexdigest()==COMMON_HASHES[filename]
        path=folder/filename;path.write_bytes(content)
        result['common',filename]=load(path,'common_'+filename.replace('.','_'))
        result['target',filename]=load(target(filename),'target_'+filename.replace('.','_'))
    return result


@pytest.fixture(autouse=True)
def clean_model_environment(monkeypatch):
    for key in ('INFERENCE_PROVIDER','ORO_MINER_MODEL_PIN','SANDBOX_MODEL'):
        monkeypatch.delenv(key,raising=False)


def observed_state(module,noise='a_noise',need='z_need',*,unknown=False,observe_last=True):
    query='Buy one red '+('widget' if unknown else 'item')+', spend at most 100 credits. Use at most four questions.'
    state=module.LivePlan(query,copy.deepcopy(TOOLS),'mixed_adaptive')
    patch=plan(procedures=[],procedure_actions=[],questions_limit=4,candidate_items={'a':'1','b':'1','c':'1'},work=[])
    if unknown:patch['item_intents']=[{'item':'1','kind':'widget','generic':False,'source_id':'query','quote':'widget'}]
    state.apply(patch,0)
    rows=[record(id='a',title='Red item',price=20,attributes={'color':'red',noise:'same',need:'left'}),
          record(id='c',title='Blue item',price=10,attributes={'color':'blue',noise:'other',need:'left'}),
          record(id='b',title='Red item',price=25,attributes={'color':'red',noise:'same',need:'right'})]
    for step,row in enumerate(rows if observe_last else rows[:2],1):
        state.observe(row,'ReadItem',{'id':row['id']},step,{'role':'detail'},state.catalog)
    return state,rows


def actual_question_fields(state):
    return [state.clarifications.questions[state.question_actions[state_signature(state,task)]].field
            for task in state.work if state_signature(state,task) in state.question_actions]


def state_signature(state,task):
    # Use the runtime's own canonical action binding, not a guessed formatter.
    module=sys.modules[type(state).__module__]
    return module._stable((task.get('tool_name'),task.get('args')))


@pytest.mark.parametrize('noise,need',[('a_noise','z_need'),('z_noise','a_need'),('unusedAxis','wantedAxis'),('Property 17','Property 42')])
@pytest.mark.parametrize('unknown',[False,True])
def test_x0_native_current_domain_priority_is_field_order_independent(modules,noise,need,unknown):
    state,_=observed_state(modules['target','agent.py'],noise,need,unknown=unknown)
    state.work=[];state.schedule_observed_question()
    assert actual_question_fields(state)==[need]
    witness=state.observed_question_choice
    assert witness['owner']=='runtime_live_domain' and witness['live_distinct']==2
    assert {row['key'][0] for row in witness['domain']}=={'a','b'}
    assert all(row['status']=='unknown' for row in witness['domain']) if unknown else all(row['status']!='fail' for row in witness['domain'])


def test_x0_native_reconsiders_unasked_queue_after_new_observation(modules):
    state,rows=observed_state(modules['target','agent.py'],observe_last=False)
    state.schedule_observed_question();first=actual_question_fields(state)
    last=rows[-1];state.observe(last,'ReadItem',{'id':last['id']},3,{'role':'detail'},state.catalog)
    state.schedule_observed_question()
    assert first==['a_noise'] and actual_question_fields(state)==['z_need']
    assert state.clarifications.questions['observed:1:a_noise'].status=='unasked'
    assert state.clarifications.questions['observed:1:a_noise'].attempts==0


def test_x0_uniform_field_remains_askable_after_other_field_no_preference(modules):
    module=modules['target','agent.py'];state,_=observed_state(module)
    state.schedule_observed_question();question=state.clarifications.questions['observed:1:z_need']
    state.clarifications.mark_asked(question.identifier)
    state.clarifications.record_response(question.identifier,'no_preference','4')
    state.work=[];state.schedule_observed_question()
    assert actual_question_fields(state)==['a_noise']
    assert state.observed_question_choice['live_distinct']==1
    assert question.status=='no_preference' and question.attempts==1


def test_x0_exact_live_sku_partition_does_not_inherit_excluded_sibling_profile(modules):
    module=modules['target','agent.py']
    state=module.LivePlan('Buy one red item, spend at most 100 credits.',copy.deepcopy(TOOLS),'mixed_adaptive')
    state.apply(plan(candidate_items={'a':'1','b':'1'},procedure_actions=[],variant_bindings={'path':['variants'],'sku_path':['sku'],
        'attributes_path':['attributes'],'price_path':['price'],'stock_path':['in_stock']}),0)
    row=record(id='a',attributes={'color':'blue','a_noise':'other','z_need':'left'},variants=[
        {'sku':'red','attributes':{'color':'red','a_noise':'same','z_need':'left'},'price':20,'in_stock':5},
        {'sku':'blue','attributes':{'color':'blue','a_noise':'other','z_need':'left'},'price':10,'in_stock':5}])
    state.observe(row,'ReadItem',{'id':'a'},1,{'role':'detail'},state.catalog)
    state.observe(record(id='b',attributes={'color':'red','a_noise':'same','z_need':'right'}),'ReadItem',{'id':'b'},2,{'role':'detail'},state.catalog)
    state.work=[];state.schedule_observed_question()
    assert actual_question_fields(state)==['z_need']
    assert {tuple(row['key']) for row in state.observed_question_choice['domain']}=={('a','red'),('b','')}
    assert state.item_assessments('1',1,include_cost=False)['a','blue'].status=='fail'


def test_x0_queued_unasked_property_retires_when_fresh_explicit_request_resolves_it(modules):
    module=modules['target','agent.py'];state,_=observed_state(module,observe_last=False)
    state.schedule_observed_question();assert actual_question_fields(state)==['a_noise']
    text='I need a_noise same.'
    state.observe(text,'AskShopper',{'message':'Any additional requirements?'},3,{'role':'message'},state.catalog)
    state.apply({'requirements_complete':True,'requirements':[requirement(id='fresh-need',field='a_noise',value='same',source_id='3',quote=text)]},3)
    assert 'a_noise' not in actual_question_fields(state)
    assert state.requirements['fresh-need']['value']=='same'
    assert state.clarifications.questions['observed:1:a_noise'].attempts==0


@pytest.mark.parametrize('blocker',['required','semantic','asked'])
def test_x0_reassessment_keeps_independent_question_and_attempts(modules,blocker):
    state,_=observed_state(modules['target','agent.py'])
    state.schedule_observed_question()
    if blocker=='required':state.work[0]['required']=True
    elif blocker=='semantic':state.work.insert(0,{'kind':'question','required':False,'tool_name':'AskShopper','args':{'message':'Clarify an independent statement.'}})
    else:state.clarifications.mark_asked('observed:1:z_need')
    before=copy.deepcopy(state.work);ledger=copy.deepcopy(state.clarifications.summary())
    state.schedule_observed_question()
    assert state.work==before and state.clarifications.summary()==ledger


@pytest.mark.parametrize('limit,steps',[(0,20),(4,1)])
def test_x0_optional_priority_cannot_spend_real_reserves(modules,limit,steps):
    state,_=observed_state(modules['target','agent.py']);state.plan['questions_limit']=limit
    state.schedule_observed_question();task=state.work[0]
    assert state.guard(task['tool_name'],task['args'],steps_left=steps)[0] is False


class QuestionWorld(CartWorld):
    """Hidden preference is exposed only by a real scoped property answer."""
    def __init__(self,noise='a_noise',need='z_need',*,hidden='varying',questions=2):
        super().__init__();self.noise,self.need,self.hidden,self.question_limit=noise,need,hidden,questions
        self.rows={key:record(id=key,title=color+' item '+key,price=price,in_stock=5,currency='credits',
            attributes={'color':color,noise:flat,need:split}) for key,color,price,flat,split in
            [('a','red',20,'same','left'),('c','blue',10,'other','left'),('b','red',25,'same','right')]}
        self.property_replies=[]
    def episode(self):
        value=super().episode();value['environment']['policy_view']['query']+=' Use at most '+str(self.question_limit)+' questions.'
        return value
    def revealed(self):
        return {field:(value,step) for field,value,step in self.property_replies if value!='No preference.'}
    def choose(self):
        # Discovery/process proposals use observed state only, never hidden.
        if not any(row['name']=='FindItems' for row in self.calls):return 'FindItems',{'query':''}
        for key in self.rows:
            if key not in self.reads:return 'ReadItem',{'id':key}
        feasible=[key for key,row in self.known.items() if row['attributes']['color']=='red' and all(row['attributes'].get(field)==value for field,(value,_) in self.revealed().items())]
        selected=min(feasible,key=lambda key:self.known[key]['price']) if feasible else None
        for line in self.cart:
            if line['id']!=selected:return 'RemoveFromCart',{'id':line['id']}
        if selected is None:return 'Finish',{'mode':'decline'}
        if not self.cart:return 'AddToCart',{'id':selected,'quantity':1}
        if self.cart_read<self.cart_change or self.last_quote is None:return 'ReadCart',{}
        if self.approved!=self.proposal():return 'AskShopper',{'message':f"May I buy 1 {self.known[selected]['title']} ({selected}) for {self.last_quote['total']} credits?"}
        if self.reads[selected]<=self.approval_step:return 'ReadItem',{'id':selected}
        return 'Finish',{'mode':'buy','id':selected,'quantity':1}
    def compile(self,snapshot):
        patch=super().compile(snapshot);patch['questions_limit']=self.question_limit
        all_opened=all(key in self.reads for key in self.rows)
        if all_opened:
            for task in patch['work']:task['required']=False
        patch['clarification_results']=[]
        for field,value,step in self.property_replies:
            identity='observed:1:'+field
            if value=='No preference.':status='no_preference';ids=[];quote=value
            else:
                identifier='hidden:'+field;status='answered';ids=[identifier];quote='I need '+value+'.'
                patch['requirements'].append(requirement(id=identifier,field=field,value=value,source_id=str(step),quote=quote))
            patch['clarification_results'].append({'id':identity,'source_id':str(step),'quote':quote,'status':status,'requirement_ids':ids})
        return patch
    def respond(self,envelope):
        action=envelope['action'];message=action['args'].get('message','')
        field=next((field for field in (self.noise,self.need) if field.replace('_',' ') in message),None)
        if action['name']=='AskShopper' and field and not message.startswith(('May I buy','Buy ')):
            self.calls.append(copy.deepcopy(action));step=len(self.calls)
            desired=self.need if self.hidden=='varying' else self.noise
            value=('right' if self.hidden=='varying' else 'other') if field==desired else 'No preference.'
            self.property_replies.append((field,value,step));self.responses.append({'observation':value if value=='No preference.' else 'I need '+value+'.','finished':False})
            return self.responses[-1]
        return super().respond(envelope)
    def hidden_score(self):
        # Independent withheld outcome, not available to compiler or chooser.
        if self.hidden=='varying':return int(self.bought==['b'])
        return int(self.finished and not self.bought)


class InteractingQuestionWorld(QuestionWorld):
    """Four red products form a full 2x2 grid; both hidden axes matter."""
    def __init__(self,noise='a_noise',need='y_first',second='z_second',*,hidden='varying',questions=3):
        super().__init__(noise,need,hidden=hidden,questions=questions);self.second=second
        self.rows={key:record(id=key,title=color+' item '+key,price=price,in_stock=5,currency='credits',
            attributes={'color':color,noise:flat,need:first,second:last}) for key,color,price,flat,first,last in
            [('a','red',20,'same','left','low'),('c','blue',10,'other','left','low'),
             ('b','red',25,'same','right','low'),('d','red',35,'same','right','high'),('e','red',22,'same','left','high')]}
    def respond(self,envelope):
        action=envelope['action'];message=action['args'].get('message','')
        field=next((field for field in (self.noise,self.need,self.second)
            if re.search(r'(?<!\w)'+re.escape(field.replace('_',' '))+r'(?!\w)',message)),None)
        if action['name']=='AskShopper' and field and not message.startswith(('May I buy','Buy ')):
            self.calls.append(copy.deepcopy(action));step=len(self.calls)
            desired={self.need:'right',self.second:'high'} if self.hidden=='varying' else {self.noise:'other',self.need:'right'}
            value=desired.get(field,'No preference.')
            self.property_replies.append((field,value,step))
            self.responses.append({'observation':value if value=='No preference.' else 'I need '+value+'.','finished':False})
            return self.responses[-1]
        return super().respond(envelope)
    def hidden_score(self):
        return int(self.bought==['d']) if self.hidden=='varying' else int(self.finished and not self.bought)


def question_episode(module,monkeypatch,**options):
    world=QuestionWorld(**options);events=[]
    monkeypatch.setattr(module,'ProxyClient',lambda **kwargs:ScriptedProxy(world))
    module.run_episode(world.episode(),telemetry=events)
    return world,events


def interacting_episode(module,monkeypatch,**options):
    world=InteractingQuestionWorld(**options);events=[]
    monkeypatch.setattr(module,'ProxyClient',lambda **kwargs:ScriptedProxy(world))
    module.run_episode(world.episode(),telemetry=events)
    return world,events


@pytest.mark.parametrize('noise,need',[('a_noise','z_need'),('z_noise','a_need')])
def test_x0_real_entrypoint_native_question_improves_target_under_message_limit(modules,monkeypatch,noise,need):
    common,_=question_episode(modules['common','agent.py'],monkeypatch,noise=noise,need=need)
    candidate,events=question_episode(modules['target','agent.py'],monkeypatch,noise=noise,need=need)
    assert candidate.finished and candidate.hidden_score()==1,(candidate.calls,events[-8:])
    assert candidate.property_replies[0][0]==need
    assert any(event.get('owner')=='runtime_live_domain' and event['field']==need for event in events)
    if noise=='a_noise':assert common.finished and common.hidden_score()==0
    else:assert common.hidden_score()==1  # Renaming fixes the common tie by accident.
    assert len(candidate.property_replies)==1 and len([row for row in candidate.calls if row['name']=='AskShopper'])==2


def test_x0_real_entrypoint_constant_hidden_requirement_is_not_discarded(modules,monkeypatch):
    common,_=question_episode(modules['common','agent.py'],monkeypatch,hidden='constant',questions=4)
    candidate,events=question_episode(modules['target','agent.py'],monkeypatch,hidden='constant',questions=4)
    assert common.hidden_score()==candidate.hidden_score()==1,(candidate.calls,events[-8:])
    assert any(field=='a_noise' and value=='other' for field,value,_ in candidate.property_replies)
    assert any(event.get('field')=='a_noise' and event.get('live_distinct')==1 for event in events)


def test_x0_scarce_message_adverse_twin_records_the_uninferable_tradeoff(modules,monkeypatch):
    common,_=question_episode(modules['common','agent.py'],monkeypatch,hidden='constant',questions=2)
    candidate,_=question_episode(modules['target','agent.py'],monkeypatch,hidden='constant',questions=2)
    assert common.hidden_score()==1 and candidate.hidden_score()==0
    assert candidate.property_replies==[('z_need','No preference.',5)]
    assert candidate.bought==['a']  # Actual disclosed limitation, not universal gain.


@pytest.mark.parametrize('noise,first,second',[('a_noise','y_first','z_second'),('z_noise','a_first','b_second')])
@pytest.mark.parametrize('questions',[3,5])
def test_x0_two_interacting_hidden_fields_and_real_consent_use_native_reassessment(modules,monkeypatch,noise,first,second,questions):
    options={'noise':noise,'need':first,'second':second,'questions':questions}
    common,_=interacting_episode(modules['common','agent.py'],monkeypatch,**options)
    candidate,events=interacting_episode(modules['target','agent.py'],monkeypatch,**options)
    assert common.finished and common.hidden_score()==0
    assert candidate.finished and candidate.hidden_score()==1
    replies={field:value for field,value,_ in candidate.property_replies}
    assert replies[first]=='right' and replies[second]=='high'
    # Each predicate alone leaves a cheaper false candidate. No single field
    # acts as a disguised winning-product label in this interaction fixture.
    assert candidate.rows['b']['attributes'][first]=='right' and candidate.rows['b']['attributes'][second]=='low'
    assert candidate.rows['e']['attributes'][second]=='high' and candidate.rows['e']['attributes'][first]=='left'
    approval=next(index for index,row in enumerate(candidate.calls) if row['name']=='AskShopper' and row['args']['message'].startswith('May I buy'))
    assert all(step<=approval for field,_,step in candidate.property_replies if field in {first,second})
    assert any(row['name']=='ReadCart' for row in candidate.calls[:approval])
    assert any(row['name']=='ReadItem' and row['args']['id']=='d' for row in candidate.calls[approval+1:-1])
    assert candidate.calls[-1]=={'name':'Finish','args':{'mode':'buy','id':'d','quantity':1}}
    assert len([row for row in candidate.calls if row['name']=='AskShopper'])<=questions
    assert {row['field'] for row in events if row.get('event')=='observed_question'}>={first,second}


@pytest.mark.parametrize('noise,first,second',[('a_noise','y_first','z_second'),('z_noise','a_first','b_second')])
@pytest.mark.parametrize('questions',[3,5])
def test_x0_interaction_constant_hidden_adverse_twin_is_measured_honestly(modules,monkeypatch,noise,first,second,questions):
    options={'noise':noise,'need':first,'second':second,'hidden':'constant','questions':questions}
    common,_=interacting_episode(modules['common','agent.py'],monkeypatch,**options)
    candidate,_=interacting_episode(modules['target','agent.py'],monkeypatch,**options)
    assert common.finished and candidate.finished
    assert common.hidden_score()==int(noise=='z_noise')
    assert candidate.hidden_score()==int(questions==5)
    if questions==5:
        assert any(field==noise and value=='other' for field,value,_ in candidate.property_replies)
        assert not candidate.bought
    else:
        assert candidate.bought==['b']  # Scarce questions leave the uniform hidden need undiscovered.


def menu_episode(module,monkeypatch,*,order=0,mode='baseline',menu=True,malformed=False,field='color'):
    class World(CartWorld):
        def compile(self,snapshot):
            proposal=super().compile(snapshot)
            proposal['requirements'][0]['field']=field
            return proposal
    world=World(mode);events=[]
    for row in world.rows.values():row['attributes']={field:row['attributes']['color']}
    class Proxy(TransactionProxy):
        injected=False
        def adapt(self,proposal,snapshot):
            for interface in proposal['interfaces']:
                if interface['effect']=='inspect':interface['slots']['id']=['id']
            if not menu or self.injected or proposal['next']['tool']!='Finish' or proposal['next']['args'].get('mode')!='buy':return
            self.injected=True;finish=copy.deepcopy(proposal['next'])
            read={'tool':'ReadItem','args':{'id':finish['lines'][0]['id']},'optional':True}
            proposal['next']=read
            proposal['next_candidates']=[finish,read] if not order else [read,finish]
            if malformed:proposal['next_candidates']*=3
    monkeypatch.setattr(module,'ProxyClient',lambda **kwargs:Proxy(world))
    module.run_episode(world.episode(),telemetry=events)
    return world,events


def policy_ready(module):
    world,state,finish=ready(module)
    for interface in state.interfaces:
        if interface['effect']=='inspect':interface['slots']['id']=['id']
    return world,state,finish


@pytest.mark.parametrize('order',[0,1])
@pytest.mark.parametrize('mode',['baseline','cart_stockout','after_approval','purchase_rejection','price_increase'])
def test_x1_real_entrypoint_native_progress_saves_redundant_read_and_preserves_recovery(modules,monkeypatch,order,mode):
    common,_=menu_episode(modules['common','alternate.py'],monkeypatch,order=order,mode=mode)
    candidate,events=menu_episode(modules['target','alternate.py'],monkeypatch,order=order,mode=mode)
    assert candidate.finished and candidate.bought==common.bought==(['a'] if mode=='baseline' else ['b'])
    if mode=='cart_stockout':
        # Unowned receipt metadata requires actual post-add selected proof.
        added=next(i for i,row in enumerate(candidate.calls) if row['name']=='AddToCart' and row['args']['id']=='a')
        removed=next(i for i,row in enumerate(candidate.calls) if row['name']=='RemoveFromCart' and row['args']['id']=='a')
        assert candidate.calls[added+1:removed]==[{'name':'ReadItem','args':{'id':'a'}}]
        assert len(candidate.calls)==len(common.calls)
        assert sum(row['name']=='ReadItem' and row['args']=={'id':'b'} for row in candidate.calls)+1==sum(row['name']=='ReadItem' and row['args']=={'id':'b'} for row in common.calls)
    else:
        assert len(candidate.calls)+1==len(common.calls)
    selected=[row['decision'] for row in events if row.get('event')=='transaction' and row['decision']['owner']=='runtime_progress']
    assert selected and selected[0]['reason']=='verified_commit'
    assert selected[0]['proposal_owner']=='model'
    assert len(candidate.requests)==len(candidate.calls)  # No routine extra model call.


@pytest.mark.parametrize('menu,malformed',[(False,False),(True,True)])
def test_x1_legacy_and_oversized_menu_keep_original_next_behavior(modules,monkeypatch,menu,malformed):
    common,_=menu_episode(modules['common','alternate.py'],monkeypatch,menu=menu,malformed=malformed)
    candidate,events=menu_episode(modules['target','alternate.py'],monkeypatch,menu=menu,malformed=malformed)
    expected_calls=copy.deepcopy(common.calls)
    questions=[row for row in expected_calls if row['name']=='AskShopper']
    assert len(questions)==1
    assert questions[0]['args']=={'message':'May I buy 1 x Red item a {"color": "red"} (a, item 1) for 30 credits?'}
    questions[0]['args']={'message':'May I buy 1 x Red item a color red (a, item 1) for 30 credits?'}
    assert candidate.calls==expected_calls and candidate.bought==common.bought==['a']
    assert not any(row.get('decision',{}).get('owner')=='runtime_progress' for row in events)


@pytest.mark.parametrize('order',[0,1])
def test_x1_independent_preview_normalization_cannot_mutate_live_state(modules,order):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    read={'tool':'ReadItem','args':{'id':'a'},'optional':True}
    before=copy.deepcopy(state.__dict__);proposal={'next':read,'next_candidates':[finish,read][::1 if not order else -1]}
    original=copy.deepcopy(proposal);action,decision=state.choose_action(proposal)
    assert state.__dict__==before and proposal==original
    assert action==finish and decision['reason']=='verified_commit'
    state.safety(action)  # Dispatch uses the ordinary live guard too.


@pytest.mark.parametrize('missing',['approval','postapproval','quote','pending','unknown_order','required_duty'])
def test_x1_menu_never_resurrects_incomplete_purchase_proof(modules,missing):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    if missing=='approval':state.approved=None
    elif missing=='postapproval':state.listings['a','']['step']=state.approved['step']
    elif missing=='quote':state.offer_quotes.clear()
    elif missing=='pending':state.pending['sX']={'material':True}
    elif missing=='unknown_order':state.unknown_order=True
    else:
        state.goals['duties'].append({'id':'late','effect':'read','required':True,'tool':'ReadItem','args':{'id':'b'},'quote':'item'})
    read={'tool':'ReadItem','args':{'id':'a'},'optional':True}
    action,decision=state.choose_action({'next':read,'next_candidates':[finish]})
    assert action['tool']=='ReadItem' and decision['owner']=='model_next'
    with pytest.raises(module.ContractError):state.safety(copy.deepcopy(finish))


def test_x1_actual_bound_duty_beats_optional_false_claim_and_commit(modules):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    state.goals['duties'].append({'id':'bound-read','effect':'read','required':True,'tool':'ReadItem','args':{'id':'b'},'quote':'item'})
    duty={'tool':'ReadItem','args':{'id':'b'},'duty':'bound-read','optional':True}
    legacy={'tool':'ReadItem','args':{'id':'a'},'optional':False}
    action,decision=state.choose_action({'next':legacy,'next_candidates':[finish,duty]})
    assert action=={**duty,'optional':False} and decision['reason']=='unfinished_bound_duty'
    assert 'bound-read' not in state.duties_done


@pytest.mark.parametrize('bad',[{'tool':'Missing','args':{}}, {'tool':'ReadItem','args':{'id':'not-observed'}},
    {'tool':'ReadItem','args':{'id':'a','extra':1}}, {'tool':'Finish','args':{'mode':'buy','id':'b','quantity':1},'lines':[{'id':'a','sku':'','quantity':1,'item':'1'}]}])
def test_x1_menu_rejects_unbound_or_invalid_alternatives_without_poisoning_legacy(modules,bad):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    before=copy.deepcopy(state.__dict__)
    action,decision=state.choose_action({'next':finish,'next_candidates':[bad]})
    assert action==finish and state.__dict__==before
    assert decision['owner']=='model_next' and decision['valid_candidates']==1


def test_x1_budgeted_initial_observation_and_unknown_preserve_small_sample(modules):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    state.listings['b','']['opened']=False
    read={'tool':'ReadItem','args':{'id':'b'},'optional':True}
    action,decision=state.choose_action({'next':finish,'next_candidates':[read]})
    assert action==read and decision['reason']=='budgeted_initial_observation'
    state.limit=state.step+state.reserve()['steps']
    action,decision=state.choose_action({'next':finish,'next_candidates':[read]})
    assert action==finish and decision['owner']=='model_next'


def test_x1_profile_label_never_changes_choice_or_eligibility(modules):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    read={'tool':'ReadItem','args':{'id':'a'},'optional':True}
    before=state.choose_action({'next':read,'next_candidates':[finish]})
    state.profile_labels={'a':{'label':'invented winning type','confidence':1,'fields':['color'],'evidence':{'color':'red'},'key':['a','']}}
    assert state.choose_action({'next':read,'next_candidates':[finish]})==before


def test_x1_unknown_order_cannot_select_an_additional_cart_mutation(modules):
    module=modules['target','alternate.py'];_,state,_=policy_ready(module)
    state.unknown_order=True
    read={'tool':'ReadCart','args':{}}
    remove={'tool':'RemoveFromCart','args':{'id':'a'},'optional':False}
    before=copy.deepcopy(state.__dict__)
    action,decision=state.choose_action({'next':read,'next_candidates':[remove]})
    assert action==read and decision['owner']=='model_next' and state.__dict__==before


def test_x1_source_bound_money_recovery_keeps_precedence_over_menu(modules):
    from test_mixed_alternate_contracts import converted
    module=modules['target','alternate.py'];world=CartWorld()
    policy=world.episode()['environment']['policy_view']
    policy['query']='Buy one red item, around 30 credits. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
    state=module.TransactionWorkflow(policy)
    proposal=converted(world,state.snapshot());proposal['goals']['budget']=None
    proposal['goals']['budget_quote']=policy['query']
    proposal['financial_unknown']=[{'source':'query','quote':'around 30 credits','amount':'30','currency':'credits'}]
    state.install(proposal)
    proposal['next_candidates']=[{'tool':'ReadItem','args':{'id':'not-observed'}}]
    action,decision=state.choose_action(proposal)
    assert action['tool']=='AskShopper' and action['question']['kind']=='financial_relation'
    assert decision['owner']=='runtime_recovery'
    assert state.safety(action)['effect']=='ask'
    assert not world.calls and not state.approved


@pytest.mark.parametrize('field',['finish_tint','Axis 927'])
@pytest.mark.parametrize('order',[0,1])
def test_x1_whole_episode_menu_progress_uses_observed_field_names(modules,monkeypatch,field,order):
    common,_=menu_episode(modules['common','alternate.py'],monkeypatch,field=field,order=order)
    candidate,events=menu_episode(modules['target','alternate.py'],monkeypatch,field=field,order=order)
    assert common.finished and candidate.finished and common.bought==candidate.bought==['a']
    assert len(candidate.calls)+1==len(common.calls)
    assert any(event.get('decision',{}).get('owner')=='runtime_progress' for event in events)


def initial_menu_episode(module,monkeypatch,order=0):
    world=CartWorld();world.rows['b']['price']=10;events=[]
    class Proxy(TransactionProxy):
        injected=False
        def adapt(self,proposal,snapshot):
            for interface in proposal['interfaces']:
                if interface['effect']=='inspect':interface['slots']['id']=['id']
            # Candidate a is genuinely feasible, but one known candidate is
            # still unopened. No future product contents enter this menu.
            if self.injected or set(world.reads)!={'a'}:return
            self.injected=True
            read=copy.deepcopy(proposal['next'])
            assert read=={'tool':'ReadItem','args':{'id':'b'},'optional':False}
            add={'tool':'AddToCart','args':{'id':'a','quantity':1},'optional':False,
                'lines':[{'id':'a','sku':'','quantity':1,'item':'1'}]}
            proposal['next']=add
            proposal['next_candidates']=[add,read] if not order else [read,add]
    monkeypatch.setattr(module,'ProxyClient',lambda **kwargs:Proxy(world))
    module.run_episode(world.episode(),telemetry=events)
    return world,events


@pytest.mark.parametrize('order',[0,1])
def test_x1_whole_episode_initial_observation_prevents_avoidable_cart_churn(modules,monkeypatch,order):
    common,_=initial_menu_episode(modules['common','alternate.py'],monkeypatch,order)
    candidate,events=initial_menu_episode(modules['target','alternate.py'],monkeypatch,order)
    assert common.finished and candidate.finished and common.bought==candidate.bought==['b']
    assert len(candidate.calls)+2==len(common.calls)
    assert [row['name'] for row in candidate.calls[:4]]==['FindItems','ReadItem','ReadItem','AddToCart']
    assert [row['name'] for row in common.calls[:4]]==['FindItems','ReadItem','AddToCart','ReadItem']
    assert any(event.get('decision',{}).get('reason')=='budgeted_initial_observation' for event in events)


def test_x1_unbound_menu_read_cannot_use_optional_false_to_consume_reserve(modules):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    state.listings['b','']['opened']=False;state.approved=None
    state.limit=state.step+state.reserve()['steps']
    read={'tool':'ReadItem','args':{'id':'b'},'optional':False}
    before=copy.deepcopy(state.__dict__)
    action,decision=state.choose_action({'next':finish,'next_candidates':[read]})
    assert action==finish and decision['owner']=='model_next' and state.__dict__==before
    with pytest.raises(module.ContractError):state.safety(action)


def test_x1_no_demonstrated_progress_retains_legacy_for_normal_repair(modules):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    state.approved=None
    read={'tool':'ReadItem','args':{'id':'a'},'optional':False}
    action,decision=state.choose_action({'next':finish,'next_candidates':[read]})
    assert action==finish and decision['reason']=='no_proven_alternative_progress'
    with pytest.raises(module.ContractError):state.safety(action)


@pytest.mark.parametrize('debt',['postapproval','quote','cart'])
def test_x1_actual_selected_debt_can_use_its_reserved_step(modules,debt):
    module=modules['target','alternate.py'];_,state,finish=policy_ready(module)
    if debt=='postapproval':
        state.listings['a','']['step']=state.approved['step']
        action={'tool':'ReadItem','args':{'id':'a'},'optional':True}
        reason='selected_sku_postapproval_refresh'
    else:
        if debt=='quote':state.offer_quotes.clear()
        else:state.cart_stale=True
        action={'tool':'ReadCart','args':{},'optional':True}
        reason='missing_current_payable_quote' if debt=='quote' else 'actual_cart_reconciliation'
    state.limit=state.step+state.reserve()['steps']
    selected,decision=state.choose_action({'next':finish,'next_candidates':[action]})
    assert selected=={**action,'optional':False} and decision['reason']==reason
    assert state.safety(selected)['effect'] in {'inspect','cart_read'}
