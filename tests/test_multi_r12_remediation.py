"""R12 native MULTI source authority, intervals and receipt regressions."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import pytest
from test_multi_r11_remediation import target, run_selection
from test_multi_r4_remediation import h, execute, interpreted, compiled, QUERY

@pytest.mark.parametrize('first',['Teal — that one, please.','Glass, go ahead with that one.'])
@pytest.mark.parametrize('mode',['whole','split','neutral','omitted'])
def test_verbless_and_progress_act_keep_preposed_argument(target,first,mode):
    world,_=run_selection(target,first,label=mode)
    assert not world.purchases
    yes,_=run_selection(target,first,label=mode,withdraw=True)
    assert yes.purchases and len(yes.messages)==3

LOWERS=['Nothing under 500 PHP',"I won't buy anything under 500 PHP",'It must not be under 500 PHP','no cheaper than 500 PHP',"Don't get me anything cheaper than 500 PHP",'Nothing below 500 PHP']
@pytest.mark.parametrize('source',LOWERS)
def test_source_lower_denial_cannot_be_compiled_as_a_cap(target,source):
    c=h.contract(items=[h.item('1','widget')],budget={'value':500,'unit':'PHP','strict':True,'quote':'500 PHP'})
    w=h.World([h.product('a','Widget A',300,currency='PHP')],'Buy one widget. '+source+'.')
    execute(target,w,c)
    assert not w.purchases

@pytest.mark.parametrize('source',LOWERS+['at least 500 PHP','between 500 PHP and 700 PHP'])
@pytest.mark.parametrize('price',[300,500,600,800])
def test_native_total_floor_and_range_select_actual_eligible_price(target,source,price):
    interval={'lower':{'value':'500','strict':False}}
    if source.startswith('between'):interval['upper']={'value':'700','strict':False}
    c=h.contract(items=[h.item('1','widget')]);c['money_bounds']=[{'scope':'basket','unit':'PHP','quote':source,**interval}]
    w=h.World([h.product('a','Widget A',price,currency='PHP')],'Buy one widget. '+source+'.')
    execute(target,w,c)
    assert bool(w.purchases)==(price>=500 and (not source.startswith('between') or price<=700))

@pytest.mark.parametrize('desc',['Sends a message to the shopper.','Use this tool to send a message to the shopper.','Lets you ask the shopper a question.','Post a message to the user and get their response.'])
def test_complete_message_description_binds_actual_reply_effect(target,desc):
    tools=h.plain_tools();tools[2]['function']['description']=desc
    w=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    assert w.purchases and len(w.messages)==1

@pytest.mark.parametrize('malformed',['```json\n{not valid JSON}\n```', [{'type':'thinking','thinking':'must reject'}]])
def test_malformed_content_cannot_skip_pinned_reasoning_quarantine(target,malformed):
    calls=[]
    def reject(n,p,proxy):
        calls.append(p['model'])
        if n!=1:return NotImplemented
        return {'model':p['model'],'choices':[{'finish_reason':'stop','message':{'content':malformed}}],'usage':{'cost':0.001,'completion_tokens_details':{'reasoning_tokens':1}}}
    w=h.World([h.product('a','Widget A',30)],QUERY)
    result=execute(target,w,compiled(),reject=reject,env={'ORO_MINER_MODEL_PIN':'anthropic/claude-haiku-5.5'})
    assert not w.purchases and len(result.proxy.requests)==1

@pytest.mark.parametrize('source',['a 30 credits upper limit','my max is 30 credits','a top price of 30 credits','our 30 credits payment allowance','the spending allocation is 30 credits','around 30 credits'])
@pytest.mark.parametrize('answer',['At most 30 credits.','At least 20 credits.','Between 20 credits and 40 credits.','Yes.'])
def test_registered_money_interval_keeps_source_authority(target,source,answer):
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'}
    w=h.World([h.product('a','Widget A',30)],QUERY.replace('within 100 credits',source),shopper=lambda q,w:'Yes.' if q.startswith('May I buy') else answer)
    def reject(n,p,proxy):
        if proxy.purpose(p)!='compile':return NotImplemented
        repair=json.loads(p['messages'][-1]['content']).get('repair',{})
        if not (repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')):return NotImplemented
        out=copy.deepcopy(c);out['money_uncertainty']={'quote':source}
        return {'model':p['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001}}
    execute(target,w,c,reject=reject,interpret=lambda q,k,v:interpreted(target,q,v))
    allowed=answer!='Yes.' and (source.startswith('around') or answer.startswith('At most'))
    assert bool(w.purchases)==allowed
    if w.purchases:assert len(w.messages)==2 and w.messages[-1].startswith('May I buy')

@pytest.mark.parametrize('reply',['Colour must be green.','No, I need it in green.'])
def test_informative_no_is_not_withdrawal_but_can_commit_property(target,reply):
    first='Green, get that one.'
    def shopper(q,w):
        if len(w.messages)==1:return first
        if not q.startswith('May I buy'):
            if len(w.products)==1:w.products.append(h.product('b','Widget B',40,colour='green'))
            return reply
        return 'Yes.'
    w=h.World([h.product('a','Widget A',30,colour='red')],QUERY,shopper=shopper)
    def interpret(q,k,v):
        out=interpreted(target,q,v,vote='no' if h.reply_text(v).startswith('No,') else 'yes')
        if h.reply_text(v)==reply:
            out['revisions']=[{'target':'predicate:colour','op':'add','new_value':{'item':'1','field':'colour','op':'eq','value':'green','unit':'','hard':True},'quote':reply,'explicit':True}]
        return out
    execute(target,w,compiled(),interpret=interpret)
    assert w.purchases==[{'product_id':'b','quantity':1}]
    assert len(w.messages)==3 and w.messages[-1].startswith('May I buy')

@pytest.mark.parametrize('source',['Nothing over 500 PHP',"Don't spend more than 500 PHP",'no more than 500 PHP'])
@pytest.mark.parametrize('price',[300,500,600])
def test_positive_upper_prohibitions_preserve_equality(target,source,price):
    c=h.contract(items=[h.item('1','widget')],budget={'value':500,'unit':'PHP','quote':'500 PHP'})
    w=h.World([h.product('a','Widget A',price,currency='PHP')],'Buy one widget. '+source+'.')
    execute(target,w,c)
    assert bool(w.purchases)==(price<=500)

@pytest.mark.parametrize('pin',['','anthropic/claude-haiku-5.5'])
def test_unrelated_missing_search_row_is_not_a_pinned_model_policy_failure(target,pin):
    query='Buy one widget within 100 credits.'
    products=[h.product('a','Widget A',30),h.product('b','Widget B',40)]
    w=h.World(products,query)
    original_search=w.search
    def search(q):
        rows=original_search(q);rows['results'][1].pop('in_stock');return rows
    w.search=search
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    execute(target,w,c,env={'ORO_MINER_MODEL_PIN':pin})
    assert w.purchases==[{'product_id':'a','quantity':1}]

@pytest.mark.parametrize('limit',[2,3])
def test_compact_withdrawal_reserves_actual_fresh_approval(target,limit):
    c=compiled();c['question_limit']['value']=limit;c['question_limit']['quote']=f'Total of {limit} messages'
    query=QUERY.replace('Total of 3 messages',f'Total of {limit} messages')
    tools=h.plain_tools();tools[2]['function']['parameters']['properties']['content']['maxLength']=300
    w=h.World([h.product('a','Widget A',30)],query,tools=tools,shopper=lambda q,w:'Awesome, place the order.' if len(w.messages)==1 else 'Yes.')
    execute(target,w,c,interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(w.purchases)==(limit==3)
    assert len(w.messages)==(3 if limit==3 else 1)
    if limit==3:assert max(map(len,w.messages))<=300 and w.messages[-1].startswith('May I buy')


def test_only_current_consecutive_preapproval_certificate_is_reused(target):
    w=h.World([h.product('a','Widget A',30)],QUERY)
    execute(target,w,compiled(),interpret=lambda q,k,v:interpreted(target,q,v))
    names=[row[0] if isinstance(row,tuple) else row.get('name') for row in w.calls]
    assert w.purchases
    # The post-approval physical view is still required.  The consecutive
    # pre-approval duplicate used to make this six world calls.
    assert len(w.calls)==5

@pytest.mark.parametrize('requested',[False,True])
def test_terminal_structured_reason_is_request_dependent_and_fact_grounded(target,requested):
    tools=h.plain_tools();schema=tools[3]['function']['parameters']
    schema['properties']['justification']={'type':'object','properties':{'claims':{'type':'array','minItems':1,'items':{'type':'object','properties':{'field':{'type':'string'},'value':{'type':'string'},'evidence':{'type':'string'}},'required':['field','value']}}},'required':['claims']}
    q='Buy one widget within 100 credits.'+(' Explain your reason.' if requested else '')
    c=h.contract(items=[h.item('1','widget')],budget={'value':100,'unit':'credits','quote':'100 credits'})
    w=h.World([h.product('a','Widget A',30,material='steel')],q,tools=tools)
    execute(target,w,c)
    assert w.purchases
    if requested:assert w.purchases[0]['justification']['claims']==[{'field':'material','value':'steel','evidence':'steel'}]
    else:assert 'justification' not in w.purchases[0]

@pytest.mark.parametrize('bad',[False,True])
def test_faithful_item_scope_cannot_be_substituted_for_basket_total(target,bad):
    source='at least 500 PHP';item=h.item('1','widget',quote='widget '+source)
    c=h.contract(items=[item]);c['money_bounds']=[{'scope':'item','item':'1','unit':'PHP','quote':source,'lower':{'value':'500','strict':False}}]
    if bad:c['money_bounds'][0]['lower']['value']='200'
    w=h.World([h.product('a','Widget A',300,currency='PHP'),h.product('b','Widget B',600,currency='PHP')],'Buy one widget '+source+'.')
    execute(target,w,c)
    assert w.purchases==([] if bad else [{'product_id':'b','quantity':1}])

@pytest.mark.parametrize('total',[500,700,900])
def test_multi_line_range_applies_to_verified_total_not_each_item(target,total):
    quote='total between 600 PHP and 800 PHP';q='Buy one widget and one gadget; '+quote+'.'
    c=h.contract(items=[h.item('1','widget'),h.item('2','gadget')],lines_buy=True)
    c['money_bounds']=[{'scope':'basket','unit':'PHP','quote':quote,'lower':{'value':'600','strict':False},'upper':{'value':'800','strict':False}}]
    w=h.World([h.product('a','Widget A',250,currency='PHP'),h.product('b','Gadget B',total-250,category='gadgets',currency='PHP')],q,tools=h.plain_tools(lines_buy=True))
    execute(target,w,c)
    assert bool(w.purchases)==(total==700)
    if w.purchases:assert len(w.purchases[0]['lines'])==2

@pytest.mark.parametrize('answer',['At most 40 credits.','Between 20 credits and 40 credits.'])
@pytest.mark.parametrize('price',[20,30,45])
def test_approximate_target_can_receive_precise_new_amount_without_erasing_floor(target,answer,price):
    source='around 30 credits';hard='at least 25 credits'
    c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'};c['money_uncertainty']={'quote':source}
    c['money_bounds']=[{'scope':'basket','unit':'credits','quote':hard,'lower':{'value':'25','strict':False}}]
    q=QUERY.replace('within 100 credits',source+' and '+hard)
    w=h.World([h.product('a','Widget A',price)],q,shopper=lambda q,w:'Yes.' if q.startswith('May I buy') else answer)
    execute(target,w,c,interpret=lambda q,k,v:interpreted(target,q,v))
    assert bool(w.purchases)==(price==30)
    if w.purchases:assert len(w.messages)==2

@pytest.mark.parametrize('control',['proper','global','wrong_target','stale','visible_preferred','global_objective'])
def test_selected_offer_loss_is_local_contingency_not_global_coverage(target,control):
    trigger='If the selected offer becomes unavailable, use the next tier instead.'
    if control=='global':trigger='If no red widget is available anywhere, use the next tier instead.'
    query='Buy one widget. Prefer red over blue. '+trigger+' Ask for my approval before buying.'
    c=h.contract(items=[h.item('1','widget')],predicates=[
        {'key':'red','item':'1','field':'colour','op':'eq','value':'red','unit':'','hard':True,'quote':'red'},
        {'key':'blue','item':'1','field':'colour','op':'eq','value':'blue','unit':'','hard':True,'quote':'blue'}],duties=[h.approval_duty('Ask for my approval before buying')])
    c['fallbacks']=[{'item':'1','quote':'Prefer red over blue','tiers':[{'conditions':['red']},{'conditions':['blue']}],
        'trigger':{'kind':'selected_offer_loss','quote':trigger,'from_tier':0,'to_tier':1}}]
    if control=='global_objective':
        query+=' Choose the cheapest widget.';c['objective']={'mode':'lexicographic','scope':'item','criteria':[{'field':'@price','direction':'min'}],'quote':'Choose the cheapest widget'}
    products=[h.product('a','Widget A',30,colour='red'),h.product('b','Widget B',40,colour='blue')]
    if control=='visible_preferred':products.append(h.product('c','Widget C',50,colour='red'))
    def shopper(q,w):
        if len(w.messages)==1:
            if control not in ('wrong_target','stale'):w.products[0]['in_stock']=False
            if control=='wrong_target':w.products[1]['in_stock']=False
        return 'Yes.'
    w=h.World(products,query,shopper=shopper)
    if control=='stale':w.products[0]['in_stock']=False
    execute(target,w,c,interpret=lambda q,k,v:interpreted(target,q,v))
    if control=='proper':assert w.purchases==[{'product_id':'b','quantity':1}]
    elif control=='visible_preferred':assert w.purchases==[{'product_id':'c','quantity':1}]
    elif control=='wrong_target':assert w.purchases==[{'product_id':'a','quantity':1}]
    else:assert not w.purchases

@pytest.mark.parametrize('message',[None,'not an object',[]])
def test_malformed_message_still_checks_served_model_and_reasoning(target,message):
    def reject(n,p,proxy):
        if n!=1:return NotImplemented
        return {'model':p['model'],'choices':[{'finish_reason':'stop','message':message}],'usage':{'reasoning_tokens':2,'cost':0.001}}
    w=h.World([h.product('a','Widget A',30)],QUERY)
    result=execute(target,w,compiled(),reject=reject,env={'ORO_MINER_MODEL_PIN':'anthropic/claude-haiku-5.5'})
    assert not w.purchases and len(result.proxy.requests)==1

@pytest.mark.parametrize('first',['Teal — that one, please.','Glass, go ahead with that one.'])
def test_exact_old_delivery_control_reproduces_fixed_nominal_wrong_purchase(target,first,tmp_path):
    root=Path(__file__).resolve().parents[1];name='alternate.py' if target.name in ('alternate.py','agent_v1.py') else 'agent.py'
    raw=subprocess.check_output(['git','show','690fe2a:implementations/multi_optimizer/'+name],cwd=root)
    path=tmp_path/name;path.write_bytes(raw)
    old,_=run_selection(path,first);new,_=run_selection(target,first)
    assert old.purchases and not new.purchases

@pytest.mark.parametrize('first',['Teal, This emboldens me considerably.','Glass, This reassures me greatly.'])
def test_source_argument_beside_native_speaker_act_is_not_a_particle(target,first):
    world,_=run_selection(target,first)
    assert not world.purchases
    yes,_=run_selection(target,first,withdraw=True)
    assert yes.purchases and len(yes.messages)==3
