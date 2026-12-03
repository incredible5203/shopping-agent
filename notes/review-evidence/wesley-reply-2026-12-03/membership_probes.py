"""Read-only C1/C2 observations on current private bundles; no inference/network."""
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
QUERY='Buy the cheapest red widget, spend at most 100 credits.'
ROLES=[{'tool':'ReadItem','role':'detail'},{'tool':'FindItems','role':'search'},{'tool':'Finish','role':'buy','when_args':{'mode':'buy'},'id_path':['id'],'quantity_path':['quantity']},{'tool':'Finish','role':'decline','when_args':{'mode':'decline'}}]

def fresh(m):
 p=m.LivePlan(QUERY,TOOLS,m.BUILD_FAMILY)
 p.apply({'requirements_complete':True,'requirements':[{'id':'color','item':'1','field':'color','op':'eq','value':'red','hard':True,'source_id':'query','quote':'red'}],'expected_quantities':{'1':1},'budget':100,'money_unit':'credits','same_seller':False,'criteria':[{'field':'@price','direction':'min'}],'pareto':False,'questions_limit':3,'procedures':[],'candidate_items':{},'roles':ROLES,'record_bindings':{'price_path':['price'],'stock_path':['in_stock'],'seller_path':['seller'],'price_unit':'credits'}},0)
 return p

def observe(p,value,name,args,step):p.observe(value,name,args,step,p.role(name,args),p.catalog)
def record(key,title,price,*,category='',color='red'):
 return {'id':key,'title':title,'category':category,'attributes':{'color':color},'price':price,'in_stock':True,'seller':'seller'}
def proof(source_id,ids):return {'source_id':str(source_id),'quote':'total','total_path':['total'],'has_more_path':['has_more'],'seen_ids':ids,'item':'1'}
def buy(p,key):return p.guard('Finish',{'mode':'buy','id':key,'quantity':1},steps_left=12)
def emit(bundle,name,value):print(json.dumps({'bundle':bundle,'probe':name,'result':value},default=str))

for i,path in enumerate(sorted(ROOT.glob('miners/0*/agent.py'))):
 spec=importlib.util.spec_from_file_location(f'oro_reply_probe_{i}',path);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 name=path.parent.name
 p=fresh(m)
 observe(p,record('a','Red widget',90,category='Widgets'),'ReadItem',{'id':'a'},1)
 observe(p,record('c','Red widget carrying case',5,category='Carrying cases'),'ReadItem',{'id':'c'},2)
 observe(p,{'items':[{'id':'a','title':'Red widget'},{'id':'c','title':'Red widget carrying case'}],'total':2,'has_more':False},'FindItems',{'query':'red widget'},3)
 p.apply({'requirements_complete':True,'roles':ROLES,'coverage_complete':True,'coverage_evidence':proof(3,['a','c'])},3)
 emit(name,'C1 default item membership',{'request':QUERY,'manual_plan_hard_fields':[r.field for r in p.engine.requirements],'note':'The manually compiled plan omits product-kind membership despite the request naming widget. No model mapping failure is measured.','titles':{k:v.title for k,v in p.profile.products.items()},'active_keys':p.active_keys('1'),'buy_widget_a':buy(p,'a'),'buy_case_c':buy(p,'c')})
 p.apply({'requirements_complete':True,'roles':ROLES,'candidate_items':{'a':'1','c':'invented-unrequested-item'}},3)
 emit(name,'C1 ungrounded remapping',{'mapping':p.plan['candidate_items'],'diagnostics':p.constraint_diagnostics,'active_keys':p.active_keys('1'),'buy_widget_a':buy(p,'a'),'buy_case_c':buy(p,'c')})
 emit(name,'C2 finish phase is not a hard discovery cutoff',{'max_steps':20,'configured_reserve':max(3,(20+2)//3),'read_guard_with_seven_steps_left':p.guard('ReadItem',{'id':'a'},steps_left=7),'minimum_actions_search_25_opens_terminal':1+25+1,'minimum_with_one_approval':1+25+1+1})
 p=fresh(m)
 rows=[record('a','Blue widget A',10,category='Widgets',color='blue'),record('b','Blue widget B',20,category='Widgets',color='blue')]
 observe(p,{'items':[{'id':r['id'],'title':r['title']} for r in rows],'total':2,'has_more':False},'FindItems',{'query':'widgets'},1)
 for step,row in enumerate(rows,2):observe(p,row,'ReadItem',{'id':row['id']},step)
 p.apply({'requirements_complete':True,'roles':ROLES,'coverage_complete':True,'decline_evidence':proof(1,['a','b'])},3)
 emit(name,'C2 existing small fully opened negative-set positive decline',{'actions_before_finish':3,'assessments':{k[0]:v.status for k,v in p.item_assessments('1',1).items()},'decline':p.guard('Finish',{'mode':'decline'},steps_left=17),'caveat':'The currently accepted count/flag proof is manually declared; this does not establish semantic scope for arbitrary keyword search.'})
