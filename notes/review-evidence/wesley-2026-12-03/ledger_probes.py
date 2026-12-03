"""Read-only offline Wesley W1/W3/W4/W5/W6/W14 probes. Imports only own current bundles."""
import copy, hashlib, importlib.util, json, pickle, sys, traceback
from pathlib import Path
from types import SimpleNamespace
PRIVATE = next(p for p in Path(__file__).resolve().parents if (p / 'mining_runtime.py').is_file())
ROOT = PRIVATE.parents[1]
sys.path[:0]=[str(ROOT/'private/oro/tests'),str(ROOT/'private/oro'),str(ROOT/'public/oro')]
from test_mining_runtime import QUERY, TOOLS, plan, requirement, approval, observe, record, buy, projection, episode
from test_review_runner import ScriptedProxy, Clock

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
prepare=load('wesley_prepare',ROOT/'private/oro/prepare_miners.py')

def state(B,query=QUERY,**kw):
 s=B.LivePlan(query,copy.deepcopy(TOOLS),B.BUILD_FAMILY);s.apply(plan(**kw),0);return s

def snapshot(s):
 return {'requirements':copy.deepcopy(s.requirements),'diagnostics':s.constraint_diagnostics[:],'approval_floor':s.approval_floor,'completed':sorted(s.engine.completed),'requirement_revision':s.engine.requirement_revision,'buy':list(buy(s)),'facts':{str(k):v for k,v in s.fact_floors.items()},'offers':{str(k):v for k,v in s.offer_floors.items()}}

def ready_approval(B):
 s=state(B,procedures=[approval(applies_to='buy')]);observe(s,record(),step=1)
 observe(s,{'cart':[{'id':'a','quantity':1}]},name='ReadCart',args={},step=2)
 s.apply({'requirements_complete':True,'cart_projection':projection(2)},2)
 s.apply({'requirements_complete':True,'procedure_actions':[{'identifier':'approval','tool_name':'AskShopper','args':{'message':'May I buy this exact cart?'}}]},3)
 observe(s,{'approved':True,'value':'Yes the red one is fine'},name='AskShopper',args={'message':'May I buy this exact cart?'},step=4,role={'role':'message','procedure_id':'approval'})
 return s

out={'scope':'Offline read-only own current bundles; no live/network/winner execution','families':{}}
for family,cfg in prepare.FAMILIES.items():
 path=ROOT/'private/oro/miners'/cfg['directory']/'agent.py'; data=path.read_bytes();B=load('wesley_'+family,path)
 r={'artifact':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'shared_bundle_exact':prepare.bundle(family)==data}
 malformed=[{'money_unit':None},{'expected_quantities':None},{'budget':'100'},{'requirements':[requirement(op='contains')]},{'criteria':[{'field':'@price','direction':'asc'}]},{'voucher':{}},{'voucher':{'kind':'fixed','discount':1,'source_id':'query'}}]
 r['W1_schema']=[]
 for patch in malformed:
  s=state(B); before=pickle.dumps(s)
  try:s.apply(patch,1); exc=None
  except Exception as e:exc=type(e).__name__+': '+str(e)
  r['W1_schema'].append({'patch':patch,'exception':exc,'atomic':before==pickle.dumps(s)})
 clock=Clock();proxy=ScriptedProxy(lambda n,c:plan(money_unit=None),lambda n,c:(_ for _ in ()).throw(AssertionError('unexpected environment call')))
 B.ProxyClient=lambda **kw:proxy; B.time=SimpleNamespace(monotonic=clock.monotonic,sleep=clock.sleep)
 dialogue=B.run_episode(episode(),family)
 r['W1_runner']={'planner_calls':len(proxy.planners),'environment_calls':len(proxy.environment_calls),'dialogue_len':len(dialogue),'second_context_feedback':proxy.planners[1][0].get('recent_diagnostics'), 'second_context':proxy.planners[1][0]}
 r['W3']={}
 for mode in ('same_id','new_id','query_drop'):
  s=state(B,requirements=[requirement(field='colour')]);observe(s,record(),step=1)
  p={'requirements_complete':True}
  if mode=='same_id':p['requirements']=[requirement()]
  elif mode=='new_id':p['requirements']=[requirement(id='correct-color')]
  else:p['drops']=[{'id':'requested-color','source_id':'query','quote':'red'}];p['requirements']=[requirement(id='correct-color')]
  s.apply(p,1);r['W3'][mode]=snapshot(s)
 r['W4']={}
 s=ready_approval(B)
 # Actual fresh approval reply may contain a genuine revision without the internal field key.
 s.sources['4']['value']={'approved':True,'value':'Actually make it blue instead'}
 s.apply({'requirements_complete':True,'requirements':[requirement(value='blue',source_id='4',quote='blue')],'completed_procedures':[{'identifier':'approval','source_id':'4','path':['approved']}]},4)
 r['W4']['approval_reply_revision']=snapshot(s)
 q='Buy one item for age 18, spend at most 100 credits.'
 s=state(B,query=q,requirements=[requirement(field='age',value=18,op='ge',quote='age 18')])
 observe(s,record(attributes={'age':8}),step=1)
 observe(s,{'value':'Thanks for your message'},name='AskShopper',args={'message':'Anything else?'},step=2,role={'role':'message'})
 before=snapshot(s)
 drop={'id':'requested-color','field':'age','item':'1','source_id':'2','quote':'message','action':'withdraw'}
 s.apply({'requirements_complete':True,'drops':[drop],'requirement_updates':[drop]},2)
 r['W4']['substring_withdraw']={'before':before,'after':snapshot(s)}
 s=state(B);observe(s,record(),step=1)
 observe(s,{'value':'Actually blue'},name='AskShopper',args={'message':'Anything else?'},step=2,role={'role':'message'})
 s.apply({'requirements_complete':True,'requirements':[requirement(value='blue',source_id='2',quote='blue')]},2)
 blocked=snapshot(s);s.apply({'requirements_complete':True},3)
 r['W4']['revision_diagnostic_not_persistent']={'blocked':blocked,'after_omission':snapshot(s)}
 r['W5']={}
 for mode in ('control','requirement_quote','procedure_quote','requirement_new_source'):
  s=ready_approval(B);rev=s.engine.requirement_revision
  p={'requirements_complete':True,'completed_procedures':[{'identifier':'approval','source_id':'4','path':['approved']}]}
  if mode=='requirement_quote':p['requirements']=[requirement(quote='one red item')]
  if mode=='procedure_quote':p['procedures']=[approval(quote='approval before buying',applies_to='buy')]
  if mode=='requirement_new_source':p['requirements']=[requirement(source_id='4',quote='red')]
  s.apply(p,4);r['W5'][mode]={**snapshot(s),'engine_revision_before':rev}
 r['W6']={}
 for key,value,initial in [('budget',100.0,{}),('money_unit','Credits',{}),('criteria',[{'field':'@price','direction':'min','order':[]}],{'criteria':[{'field':'@price'}]})]:
  s=state(B,**initial);observe(s,record(),step=1);s.apply({'requirements_complete':True,key:value},2)
  blocked=snapshot(s);s.apply({'requirements_complete':True},3)
  r['W6'][key]={'blocked':blocked,'after_omission':snapshot(s)}
 r['W14']={}
 for fields in (None,'color',['color'],'@seller',['@seller'],'@price',['@price']):
  s=state(B,same_seller=True);observe(s,record(),step=1)
  observe(s,{'notice':'changed'},name='FindItems',args={'query':'status'},step=2,role={'role':'search'})
  before=pickle.dumps(s);err=None
  try:s.apply({'requirements_complete':True,'changes':[{'source_id':'2','quote':'changed','keys':[['a','']],'fields':fields}]},2)
  except Exception as e:err=type(e).__name__+': '+str(e)
  c=s.engine.candidates[('a','')]
  r['W14'][json.dumps(fields)]={'exception':err,'atomic_if_exception':before==pickle.dumps(s) if err else None,**snapshot(s),'candidate':repr(c)}
 # Context feedback contains only test synthetic data but is bulky; retain exact local feedback list.
 context=r['W1_runner'].pop('second_context');r['W1_runner']['feedback_fields']={k:v for k,v in context.items() if 'note' in k or 'diagnos' in k or 'feedback' in k}
 out['families'][family]=r
print(json.dumps(out,ensure_ascii=False,indent=2,default=str))
