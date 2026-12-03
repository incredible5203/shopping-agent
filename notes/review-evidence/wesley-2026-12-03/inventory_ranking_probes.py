"""Offline Wesley audit observations; current behavior is not a regression specification."""
import importlib.util
import json
from pathlib import Path
import sys
import types

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'mining_runtime.py').is_file())
stub=types.ModuleType('src.agent.proxy_client');stub.ProxyClient=object
sys.modules['src.agent.proxy_client']=stub
sys.path.insert(0,str(ROOT))

def tool(name,description,props=None,required=()):
 return {'type':'function','function':{'name':name,'description':description,'parameters':{'type':'object','properties':props or {},'required':list(required),'additionalProperties':False}}}
TOOLS=[tool('ReadItem','Read full product attributes',{'id':{'type':'string'}},['id']),tool('FindItems','Search products',{'query':{'type':'string'}},['query']),tool('Finish','Finish the episode by buying or declining',{'mode':{'type':'string','enum':['buy','decline']},'id':{'type':'string'},'quantity':{'type':'integer'}},['mode'])]
QUERY='Buy one red item, spend at most 200 credits.'
ROLES=[{'tool':'ReadItem','role':'detail'},{'tool':'FindItems','role':'search'},{'tool':'Finish','role':'buy','when_args':{'mode':'buy'},'id_path':['id'],'quantity_path':['quantity']},{'tool':'Finish','role':'decline','when_args':{'mode':'decline'}}]

def fresh(m, criteria=None, *, query=QUERY, **changes):
 p=m.LivePlan(query,TOOLS,m.BUILD_FAMILY)
 p.apply({'requirements_complete':True,'requirements':[{'id':'color','item':'1','field':'color','op':'eq','value':'red','hard':True,'source_id':'query','quote':'red'}],'expected_quantities':{'1':1},'budget':200,'money_unit':'credits','same_seller':False,'criteria':criteria or [],'pareto':False,'questions_limit':3,'procedures':[],'candidate_items':{'a':'1','b':'1'},'roles':ROLES,'record_bindings':{'price_path':['price'],'stock_path':['in_stock'],'seller_path':['seller'],'price_unit':'credits'},**changes},0)
 return p

def observe(p,value,name,args,step):p.observe(value,name,args,step,p.role(name,args),p.catalog)
def record(key,price,stock=True,**attrs):
 v={'id':key,'title':'Red widget','attributes':{'color':'red',**attrs},'price':price,'seller':'seller'}
 if stock is not None:v['in_stock']=stock
 return v

def coverage(p,ids,step=3):
 observe(p,{'items':[{'id':key,'title':'Red widget'} for key in ids],'total':len(ids),'has_more':False},'FindItems',{'query':'red widget'},step)
 proof={'source_id':str(step),'quote':'total','total_path':['total'],'has_more_path':['has_more'],'seen_ids':ids,'item':'1'}
 p.apply({'requirements_complete':True,'roles':ROLES,'coverage_complete':True,'coverage_evidence':proof},step)
 return proof

def emit(bundle,name,value):print(json.dumps({'bundle':bundle,'probe':name,'result':value},default=str))

for i,path in enumerate(sorted(ROOT.glob('miners/0*/agent.py'))):
 spec=importlib.util.spec_from_file_location(f'oro_wesley_probe_{i}',path);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 name=path.parent.name
 p=fresh(m)
 observe(p,{'items':[{'id':f'hit{n}','title':'Red widget'} for n in range(5)],'total':5,'has_more':False},'FindItems',{'query':'red widget'},1)
 observe(p,{'items':[],'total':0,'has_more':False},'FindItems',{'query':'crimson widget with gold trim'},2)
 proof={'source_id':'2','quote':'total','total_path':['total'],'has_more_path':['has_more'],'seen_ids':[],'item':'1'}
 p.apply({'requirements_complete':True,'roles':ROLES,'coverage_complete':True,'decline_evidence':proof},2)
 emit(name,'W2 unopened hits then narrower zero',{'known_products':len(p.profile.products),'opened':len(p.profile.opened),'engine_candidates':len(p.engine.candidates),'coverage':p.coverage_proven(proof),'decline':p.guard('Finish',{'mode':'decline'},steps_left=12)})

 p=fresh(m,[{'field':'@price','direction':'min'}])
 observe(p,record('a',90),'ReadItem',{'id':'a'},1)
 coverage(p,['a','b'],2)
 emit(name,'W2 unopened competitor ignored by optimality',{'known_products':len(p.profile.products),'opened':len(p.profile.opened),'engine_candidates':len(p.engine.candidates),'coverage':p.coverage_proven(p.plan['coverage_evidence']),'buy_a':p.guard('Finish',{'mode':'buy','id':'a','quantity':1},steps_left=12),'note':'Unopened b has no verified objective or feasibility; its possible cheaper price is not fabricated as an observation.'})

 for competitor_price in [95,90,85]:
  p=fresh(m,[{'field':'@price','direction':'min'}])
  observe(p,record('a',90),'ReadItem',{'id':'a'},1)
  observe(p,record('b',competitor_price,None),'ReadItem',{'id':'b'},2)
  coverage(p,['a','b'])
  assessments=p.item_assessments('1',1)
  ranked=p.engine.rank(p.active_keys('1'),[m.Criterion('@price')],eligibility=assessments)
  emit(name,f'W7 unknown stock competitor {competitor_price}',{'eligibility':{key[0]:assessment.status for key,assessment in assessments.items()},'ranking':ranked,'buy_a':p.guard('Finish',{'mode':'buy','id':'a','quantity':1},steps_left=12)})

 total_query='Buy one red item with the cheapest final total, spend at most 200 credits.'
 p=fresh(m,[{'field':'@price','direction':'min'}],query=total_query)
 observe(p,record('a',90),'ReadItem',{'id':'a'},1);observe(p,record('b',95),'ReadItem',{'id':'b'},2);coverage(p,['a','b'])
 for key,total in [('a',110),('b',95)]:
  lines=[m.CartLine(key)]
  evidence=p.engine.cost_evidence(lines,unit='credits',final_total=total,source_id='3')
  p.cost_quotes[p.engine._line_scope(lines)]={'step':3,'evidence':evidence,'signature':key,'validity':None}
 p.cost_required=True
 emit(name,'MO2 base-price ranking with different final totals',{'request':total_query,'manually_supplied_plan_criteria':p.plan['criteria'],'caveat':'No inference was run. This demonstrates that @price is unit price; the final-total request to @price mapping is manually supplied, not a measured model failure.','a_total':110,'b_total':95,'a_unit_price':90,'b_unit_price':95,'buy_a':p.guard('Finish',{'mode':'buy','id':'a','quantity':1},steps_left=12),'buy_b':p.guard('Finish',{'mode':'buy','id':'b','quantity':1},steps_left=12)})

 e=m.StrategyEngine('multi_optimizer');e.set_requirements([])
 for actual,expected in [('Jet Black','black'),('AB 12 Pro','AB 12'),('not black','black')]:
  emit(name,'W15 exact string operators',{'actual':actual,'expected':expected,'eq':e._compare(actual,expected,'eq'),'ne':e._compare(actual,expected,'ne'),'one_of_exact_second':e._compare(actual,[expected,actual],'one_of'),'explicit_unresolved':e._compare(actual,None,'eq')})
