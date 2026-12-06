"""Native MULTI policy trials against the accepted C-common Git checkpoint.

The scripted stores expose ordinary declared contracts; no paid inference,
reviewer labels, race identity or runtime ablation switch chooses a policy.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest
import test_independent_family_contracts as f
from test_multi_v2_remediation import EvidenceProxy

ROOT=Path(__file__).resolve().parents[1]
COMMON='d90ceede6513bab0a37c72b6f77636b3f3343eef'
COMMON_HASHES={'agent.py':'e203f5f3b778db4b0a34b1e214d148dec4d616e260e874aaa79184d64783eafe',
               'alternate.py':'f3697b2a76960f8ea69ff2bab4a1217f737bd0522c2274518fc8000aac71379e'}


def load(path,label):
    spec=importlib.util.spec_from_file_location('oro_multi_policy_'+label,path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module


@pytest.fixture(scope='module')
def policies(tmp_path_factory):
    directory=tmp_path_factory.mktemp('multi-common-control');out={}
    for name in COMMON_HASHES:
        raw=subprocess.check_output(['git','show',COMMON+':implementations/multi_optimizer/'+name],cwd=ROOT)
        assert hashlib.sha256(raw).hexdigest()==COMMON_HASHES[name]
        path=directory/name;path.write_bytes(raw)
        candidate=ROOT/'implementations/multi_optimizer'/name
        if os.getenv('ORO_PARITY_ARTIFACTS')=='1':candidate=ROOT/'miners/02_multi_optimizer'/('agent.py' if name=='agent.py' else 'agent_v1.py')
        out[name]=(load(path,'common_'+name.replace('.','_')),load(candidate,'trial_'+name.replace('.','_')))
    return out


def emit(case,**value):
    print('ORO_MULTI_POLICY '+json.dumps({'case':case,'common_commit':COMMON,**value},sort_keys=True,default=str))


RANK='First maximize capacity, then minimize the final payable total.'


def ordered_world(maximum,*,hidden=False,hinted=False,ordered=True):
    rows=[f.product(chr(97+i),price=10+i,attributes={'color':'red','capacity':12,
        'finish':['matte','gloss'][i%2],'texture':['smooth','rough'][i%2],
        'format':['wide','narrow'][i%2],'pattern':['plain','dotted'][i%2]}) for i in range(4)]
    world=f.World(products=rows,quote=True,query_extra='Require capacity at least 12. '+(RANK if ordered else '')+(' Ask me about finish.' if hinted else ''))
    world.quote_extra={'valid_through_step':1000}
    world.final_total=lambda w:{'a':50,'b':40,'c':30,'d':20}[w.calls[-1]['args']['lines'][0]['id']]
    def shopper(message):
        if hidden and 'preference for finish' in message:
            # The later source-grounded RELATE adapter must interpret the new
            # committed predicate as well as the initial conditions.
            if not any(row['field']=='finish' for row in world.constraints):world.constraints.append({'id':'finish','field':'finish','op':'eq','value':'matte','unit':'','hard':True,'quote':'Finish must be matte'})
            return 'Finish must be matte.'
        return 'No preference.' if 'preference' in message else 'Yes.'
    world.shopper=shopper
    original=world.episode
    def episode():
        value=original();value['environment']['policy_view']['max_steps']=maximum;return value
    world.episode=episode
    return world


def run_ordered(module,maximum,**options):
    world=ordered_world(maximum,**options)
    def compile(c):
        c['predicates'].append({'key':'capacity','item':'1','field':'capacity','op':'ge','value':12,'unit':'','hard':True,'quote':'capacity at least 12'})
        if options.get('ordered',True):c['objective']={'mode':'lexicographic','scope':'item','criteria':[{'field':'capacity','direction':'max'},{'field':'@payable_total','direction':'min'}],'quote':RANK}
        if options.get('hinted'):c['clarifications']=[{'key':'finish','item':'1','field':'finish','quote':'Ask me about finish'}]
    def reply(context,value,system):
        if context.get('reply')=='Finish must be matte.':value['clarification']={'status':'answered','op':'eq','value':'matte','unit':'','hard':True,'quote':context['reply']}
        return value
    proxy=EvidenceProxy('multi_optimizer',world,compiled_mutator=compile,respond=reply)
    module.ProxyClient=lambda **kwargs:proxy
    events=[];module.run_episode(world.episode(),telemetry=events)
    assert len(world.calls)<=maximum
    assert len(proxy.requests)<=80 and all(row['model'] in f.APPROVED for row in proxy.requests)
    return {'purchases':world.purchases,'steps':len(world.calls),'questions':sum(c['name']=='AskShopper' for c in world.calls),
            'inferences':len(proxy.requests),'calls':world.calls,'events':events}


def bought(result):
    return result['purchases'][0]['lines'][0]['id'] if result['purchases'] else None


@pytest.mark.parametrize('maximum',[11,12,16,28])
def test_ordered_native_priority_has_matched_budget_benefit_without_ample_discovery_loss(policies,maximum):
    common,trial=policies['agent.py'];a=run_ordered(common,maximum);b=run_ordered(trial,maximum)
    emit('ordered-explicit',maximum=maximum,common=a,trial=b)
    assert bought(b)=='d'
    if maximum==11:assert not a['purchases'] and b['questions']==0
    if maximum==12:assert bought(a)=='d' and b['steps']<a['steps']
    if maximum==28:assert bought(a)=='d' and a['questions']==b['questions']==4
    quote=next(i for i,c in enumerate(b['calls']) if c['name']=='QuoteCart')
    optional=next((i for i,c in enumerate(b['calls']) if c['name']=='AskShopper'),len(b['calls']))
    assert quote<optional


@pytest.mark.parametrize('maximum,hinted',[(12,True),(28,False)])
def test_real_hint_and_ample_unhinted_hidden_need_remain_eligible(policies,maximum,hinted):
    common,trial=policies['agent.py'];a=run_ordered(common,maximum,hidden=True,hinted=hinted);b=run_ordered(trial,maximum,hidden=True,hinted=hinted)
    emit('ordered-hidden-protected',maximum=maximum,hinted=hinted,common=a,trial=b)
    assert bought(a)==bought(b)=='c'
    assert any('finish' in c['args'].get('message','') for c in b['calls'])


def test_tight_unhinted_hidden_need_is_a_disclosed_outside_target_loss(policies):
    common,trial=policies['agent.py'];a=run_ordered(common,12,hidden=True);b=run_ordered(trial,12,hidden=True)
    emit('ordered-hidden-adverse',maximum=12,hidden_correct_id='c',common=a,trial=b)
    assert bought(a)=='c' and bought(b)=='d' and b['questions']==0


def test_no_ordered_objective_keeps_the_existing_discovery_policy(policies):
    common,trial=policies['agent.py'];a=run_ordered(common,28,ordered=False);b=run_ordered(trial,28,ordered=False)
    emit('unordered-policy-control',common=a,trial=b)
    # R15 M0-A1: a dispatched property-local no-preference answer is discovery
    # progress, not assent. C-common fell through to QuoteCart mid-discovery;
    # its pre-discovery reads, question order and purchase stay preserved.
    names=lambda r:[c['name'] for c in r['calls']]
    asked=lambda r:[c['args'] for c in r['calls'] if c['name']=='AskShopper']
    first=names(a).index('AskShopper')
    assert a['calls'][:first]==b['calls'][:first]
    assert len(asked(b))>=len(asked(a)) and asked(b)[:len(asked(a))]==asked(a)
    assert bought(a)==bought(b)=='a'
    assert 'AskShopper' not in names(b)[names(b).index('QuoteCart'):]


DESCRIPTION='Returns current full complete product records for the entire catalog.'
RECORD={'rows':['items'],'id':['id'],'sku':['sku'],'title':['title'],'category':['category'],'attributes':['attributes'],
        'units':['units'],'price':['price'],'unit':['currency'],'stock':['stock'],'seller':['seller']}


def joint_fixture(count,width,*,missing=False,independent=False):
    words=['Buy one product in slot '+str(i) for i in range(count)];relations=[]
    if not independent:
        for i in range(count-1):
            quote='join of slot '+str(i)+' must match join of slot '+str(i+1);words.append(quote)
            relations.append({'id':'r'+str(i),'left':{'item':str(i),'field':'join'},'op':'eq','right':{'item':str(i+1),'field':'join'},'hard':True,'quote':quote})
    quote='join of final slot is '+str(width-1);words.append(quote);query='. '.join(words)+'.'
    predicates=[{'key':'slot'+str(i),'item':str(i),'field':'slot','op':'eq','value':i,'unit':'','hard':True,'quote':'slot '+str(i)} for i in range(count)]
    predicates.append({'key':'anchor','item':str(count-1),'field':'join','op':'eq','value':width-1,'unit':'','hard':True,'quote':quote})
    tools=[f.tool('List',DESCRIPTION,{'query':{'type':'string'}},['query']),
           f.tool('Buy','Buy the exact selected products.',{'lines':{'type':'array','items':f.LINE}},['lines'])]
    contract={'complete':True,'unresolved':[],'items':[{'key':str(i),'kind':'product','quote':'product','quantity':1,'generic':True} for i in range(count)],
        'predicates':predicates,'relations':relations,'objective':{'mode':'none','scope':'basket','criteria':[]},'duties':[],
        'actions':[{'role':'search','tool':'List','args':{'query':''},'item':'*','records':RECORD,'current_records':{'quote':DESCRIPTION},
                    'scope':{'description_quote':DESCRIPTION,'total':['total'],'has_more':['has_more']}},
                   {'role':'purchase','tool':'Buy','args':{},'slots':{'lines':['lines']}}]}
    goods=[{'id':f'p{i}-{v}','sku':'','title':'Observed product','category':'ordinary','attributes':{'slot':i,'join':None if missing and i==1 and v==width-1 else v},
            'units':{},'price':v+1,'currency':'credits','stock':5,'seller':'S'} for i in range(count) for v in range(width)]
    return query,tools,contract,goods


def joint_ledger(module,count,width,**options):
    query,tools,contract,goods=joint_fixture(count,width,**options)
    state=module.FrontierLedger(query,tools,contract)
    state.ingest(state.action('search'),{'items':goods,'total':len(goods),'has_more':False},1)
    return state


def run_frontier(module,count,width,limit=20000,**options):
    state=joint_ledger(module,count,width,**options);start=time.perf_counter();out=state.frontier(1,limit)
    return out,time.perf_counter()-start


@pytest.mark.parametrize('count,width',[(4,8),(4,64),(5,64),(4,100)])
def test_joint_support_has_native_total_work_benefit_over_static_mrv(policies,count,width):
    common,trial=policies['alternate.py'];a,ta=run_frontier(common,count,width);b,tb=run_frontier(trial,count,width)
    emit('joint-anchored-chain',count=count,width=width,common=a,trial=b,common_seconds=ta,trial_seconds=tb)
    assert b['state']=='ready' and all(line['id'].endswith('-'+str(width-1)) for line in b['lines'])
    assert b['work']<=20000 and b['support']['pruned']>0
    assert b['work']<a['visited']
    if width==100:assert a['state']=='unknown'
    else:assert {line['id'] for line in a['lines']}=={line['id'] for line in b['lines']}


@pytest.mark.parametrize('limit',[1,8,32])
def test_support_and_heap_share_one_actual_work_cap(policies,limit):
    _,trial=policies['alternate.py'];out,_=run_frontier(trial,4,100,limit)
    emit('joint-work-cap',limit=limit,trial=out)
    assert out['state']=='unknown' and out['work']<=limit
    assert out['support']['work']==out['support']['arcs']+out['support']['probes']
    assert out['support']['probes']==out['support']['evaluations']+out['support']['cache_hits']


def test_independent_domains_take_no_pair_propagation_work(policies):
    common,trial=policies['alternate.py'];a,ta=run_frontier(common,4,8,independent=True);b,tb=run_frontier(trial,4,8,independent=True)
    emit('joint-independent-adverse',common=a,trial=b,common_seconds=ta,trial_seconds=tb)
    assert a['state']==b['state']=='ready' and a['lines']==b['lines']
    assert b['support']['work']==0 and b['work']==a['visited']


def test_unknown_relation_support_cannot_turn_into_proven_infeasibility(policies):
    common,trial=policies['alternate.py'];a,_=run_frontier(common,4,8,missing=True);b,_=run_frontier(trial,4,8,missing=True)
    emit('joint-unknown-support',common=a,trial=b)
    assert a['state']==b['state']=='unknown' and b['support']['pruned']>0
    assert b['pending']


def near_width_ledger(module):
    query,tools,contract,goods=joint_fixture(10,100,independent=True)
    contract['predicates']=[row for row in contract['predicates'] if row['key']!='anchor']
    words=['Buy one product in slot '+str(i) for i in range(10)]
    for i in range(0,10,2):
        quote='join of slot '+str(i)+' must match join of slot '+str(i+1);words.append(quote)
        contract['relations'].append({'id':'pair'+str(i),'left':{'item':str(i),'field':'join'},'op':'eq','right':{'item':str(i+1),'field':'join'},'hard':True,'quote':quote})
    goods=[row for row in goods if row['attributes']['slot']%2==0 or row['attributes']['join']<99]
    for row in goods:row['price']=0 if row['attributes']['join']==0 else 1000+row['attributes']['join']
    quote='Choose the cheapest final payable total';words.append(quote)
    contract['objective']={'mode':'lexicographic','scope':'basket','criteria':[{'field':'@payable_total','direction':'min'}],'quote':quote}
    state=module.FrontierLedger('. '.join(words)+'.',tools,contract)
    state.ingest(state.action('search'),{'items':goods,'total':len(goods),'has_more':False},1)
    return state


def test_nearly_equal_width_pairs_do_not_consume_a_cheap_native_optimum(policies):
    common,trial=policies['alternate.py'];a=near_width_ledger(common).frontier(1);b=near_width_ledger(trial).frontier(1)
    emit('joint-near-width-adverse',common=a,trial=b)
    assert a['state']==b['state']=='ready'
    assert {line['id'] for line in a['lines']}=={line['id'] for line in b['lines']}
    assert b['work']<=a['visited']
    assert b['support']['relation_cache_hits']>0


@pytest.mark.parametrize('case',['foreign_units','optional_endpoint','reversed_relation','pareto'])
def test_joint_propagation_preserves_native_relation_and_selection_contract(policies,case):
    results=[]
    for module in policies['alternate.py']:
        query,tools,contract,goods=joint_fixture(4,4)
        if case=='foreign_units':
            for row in goods:row['units']['join']='left-unit' if row['attributes']['slot']%2==0 else 'right-unit'
        elif case=='optional_endpoint':
            query=query.replace('Buy one product in slot 2. ','').replace('Buy one product in slot 3. ','')
            query+=' Choose exactly one of slots 2 and 3.'
            contract['choice_groups']=[{'id':'optional','items':['2','3'],'min':1,'max':1,'quote':'Choose exactly one of slots 2 and 3'}]
            for row in goods:
                if row['attributes']['slot']==3:row['price']=0
        elif case=='reversed_relation':
            query=query.replace('must match','must be less than')
            for row in contract['relations']:row.update(op='lt',quote=row['quote'].replace('must match','must be less than'))
        else:
            quote='Any Pareto non-dominated choice minimizing price and maximizing join is acceptable';query+=' '+quote+'.'
            contract['objective']={'mode':'pareto','scope':'item','criteria':[{'field':'@price','direction':'min'},{'field':'join','direction':'max'}],'quote':quote}
        state=module.FrontierLedger(query,tools,contract);state.ingest(state.action('search'),{'items':goods,'total':len(goods),'has_more':False},1)
        out=state.frontier(1);results.append((out,state))
    (a,sa),(b,sb)=results
    emit('joint-contract-'+case,common_state=a['state'],trial_state=b['state'],common_visited=a['visited'],trial_work=b['work'],support=b['support'])
    assert a['state']==b['state']==('unknown' if case=='foreign_units' else 'ready')
    if b['state']=='ready':assert sb.basket(b['lines'],1)[0]==1 and sa.basket(a['lines'],1)[0]==1
    if case=='optional_endpoint':assert all(line['item']!='2' for line in b['lines'])


def test_pair_support_never_replaces_three_way_numeric_stock_proof(policies):
    results=[]
    for module in policies['alternate.py']:
        query,tools,contract,goods=joint_fixture(3,2,independent=True)
        contract['predicates']=[{'key':'anchor','item':'2','field':'anchor','op':'eq','value':True,'unit':'','hard':True,'quote':'last item must have anchor'}]
        query='Buy three products. The last item must have anchor.'
        goods=[{'id':'a','sku':'','title':'Observed product','category':'ordinary','attributes':{'anchor':True},'price':1,'currency':'credits','stock':2,'seller':'S'},
               {'id':'b','sku':'','title':'Observed product','category':'ordinary','attributes':{'anchor':False},'price':2,'currency':'credits','stock':2,'seller':'S'}]
        state=module.FrontierLedger(query,tools,contract);state.ingest(state.action('search'),{'items':goods,'total':2,'has_more':False},1)
        results.append(state.frontier(1))
    a,b=results;emit('joint-three-way-stock',common=a,trial=b)
    assert a['state']==b['state']=='ready'
    assert sum(line['quantity'] for line in b['lines'] if line['id']=='a')<=2
    assert any(line['id']=='b' for line in b['lines'])


def test_pair_memo_is_discarded_before_fresh_changed_source(policies):
    results=[]
    for module in policies['alternate.py']:
        query,tools,contract,goods=joint_fixture(4,8)
        state=module.FrontierLedger(query,tools,contract);state.ingest(state.action('search'),{'items':goods,'total':len(goods),'has_more':False},1)
        before=state.frontier(1);assert before['state']=='ready'
        next(row for row in goods if row['id']=='p1-7')['attributes']['join']=None
        state.ingest(state.action('search'),{'items':goods,'total':len(goods),'has_more':False},2)
        after=state.frontier(2);results.append(after)
        if hasattr(state,'_frontier_pairs'):assert state._frontier_pairs is None
    a,b=results;emit('joint-fresh-cache',common_state=a['state'],trial_state=b['state'],support=b['support'])
    assert a['state']==b['state']=='unknown'


class JointWorld:
    def __init__(self):
        self.query,self.tools,self.contract,self.goods=joint_fixture(4,100)
        self.calls=[];self.finished=False;self.purchases=[];self.observations=[];self.products=self.goods;self.opened=set();self.unknown_membership=set();self.detail_sources={}
    def episode(self):
        return {'environment':{'binding':{'opaque_episode':'offline-independent'},'policy_view':{'query':self.query,'tools':copy.deepcopy(self.tools),'max_steps':8,'finished':False}}}
    def respond(self,envelope):
        assert not self.finished and envelope['step']==len(self.calls)+1
        action=copy.deepcopy(envelope['action']);self.calls.append(action)
        if action['name']=='List':observation={'items':copy.deepcopy(self.goods),'total':len(self.goods),'has_more':False}
        elif action['name']=='Buy':
            self.purchases.append(action['args']);self.finished=True;observation={'finished':True}
        else:raise AssertionError(action)
        self.observations.append(observation)
        return {'observation':observation,'finished':self.finished}


class JointProxy(f.TraceProxy):
    def output(self,payload):
        if 'Extract a shopping constraint-table contract' in payload['messages'][0]['content']:return copy.deepcopy(self.world.contract)
        if 'actually opened listing' in payload['messages'][0]['content']:return {'meanings':[],'values':[],'bindings':[]}
        return super().output(payload)


def test_joint_target_completes_through_actual_native_entrypoint(policies):
    results=[]
    for module in policies['alternate.py']:
        world=JointWorld();proxy=JointProxy('multi_optimizer',world);module.ProxyClient=lambda **kwargs:proxy
        events=[];module.run_episode(world.episode(),telemetry=events)
        assert all(event.get('delivered') is True for event in events if event['event']=='inference')
        results.append({'purchases':world.purchases,'calls':world.calls,'inferences':len(proxy.requests),'events':events})
    a,b=results;emit('joint-native-entrypoint',common=a,trial=b)
    assert not a['purchases'] and len(b['purchases'])==1
    assert {line['id'] for line in b['purchases'][0]['lines']}=={'p'+str(i)+'-99' for i in range(4)}
