"""Narrow current-native R12 witnesses and contrary controls; no source mutation."""
import copy,hashlib,importlib.util,json,os,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
from test_multi_r4_remediation import h,interpreted,compiled,QUERY
TARGETS=[('M0',ROOT/'miners/02_multi_optimizer/agent.py'),('M1',ROOT/'miners/02_multi_optimizer/agent_v1.py')]
ROWS=[]
def record(group,name,w,r,**kw):
 row={'group':group,'target':name,**kw,'purchases':copy.deepcopy(w.purchases),'finished':w.finished,'messages':copy.deepcopy(w.messages),'replies':copy.deepcopy(w.replies),'calls':copy.deepcopy(w.calls),'events':copy.deepcopy(r.events),'error':r.error,'hung':r.hung,'inferences':[{'model':p['model'],'context':json.loads(p['messages'][-1]['content'])} for p in r.proxy.requests]}
 ROWS.append(row);print(json.dumps({k:v for k,v in row.items() if k not in ('events','inferences','calls')},ensure_ascii=False),flush=True)
def run(path,w,c,**kwargs):return h.run(path,w,c,fake_clock=True,watchdog=20,**kwargs)
for name,path in TARGETS:
 for first in ['Teal — that one, please.','Glass, go ahead with that one.','Copper, order that one.']:
  for labels in ['whole','split','neutral','omitted']:
   for insist in [False,True]:
    def shopper(q,w,first=first,insist=insist):return first if len(w.messages)==1 else 'No.' if insist and not q.startswith('May I buy') else 'Yes.'
    def interpret(q,k,v,first=first,labels=labels,path=path):
     text=h.reply_text(v);out=interpreted(path,q,v,'no' if text=='No.' else 'yes')
     if text==first:
      if labels=='split':out=interpreted(path,q,v,pieces=[(x.strip(),'answer') for x in re.split('[,—–]',first) if x.strip()])
      if labels=='neutral':out=interpreted(path,q,v,label='neutral')
      if labels=='omitted':out['clauses']=[]
     return out
    w=h.World([h.product('a','Widget A',30)],QUERY,shopper=shopper);r=run(path,w,compiled(),interpret=interpret)
    record('preposed',name,w,r,first=first,labels=labels,insist=insist)
 for source in ['a 30 credits upper limit','my max is 30 credits','a top price of 30 credits','unclassified relation to 30 credits','at least 30 credits']:
  for mode in ['minimal','replace','yes']:
   answer='At most 30 credits.' if mode=='minimal' else 'Replace "'+source+'" with at most 30 credits.' if mode=='replace' else 'Yes.'
   c=compiled();c['budget']={'value':30,'unit':'credits','quote':'30 credits'}
   w=h.World([h.product('a','Widget A',30)],QUERY.replace('within 100 credits',source),shopper=lambda q,w,a=answer:'Yes.' if q.startswith('May I buy') else a)
   def retry(n,p,proxy,c=c,source=source):
    if proxy.purpose(p)!='compile':return NotImplemented
    repair=json.loads(p['messages'][-1]['content']).get('repair',{})
    if not(repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')):return NotImplemented
    value=copy.deepcopy(c);value['money_uncertainty']={'quote':source}
    return {'model':p['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(value)}}],'usage':{'cost':0.001}}
   r=run(path,w,c,reject=retry);record('money',name,w,r,source=source,mode=mode,answer=answer)
 for first in ['Green, get that one.','Okay, the green model, buy it.']:
  for answer in ['No, I need it in green.','Colour must be green.','I need it in green.','No.']:
   def shopper(q,w,f=first,a=answer):
    if len(w.messages)==1:return f
    if q.startswith('May I buy'):return 'Yes.'
    if len(w.products)==1:w.products.append(h.product('b','Widget B',40,colour='green'))
    return a
   def interpret(q,k,v,a=answer,path=path):
    text=h.reply_text(v);out=interpreted(path,q,v,'no' if text.startswith('No') else 'yes')
    if text==a and a!='No.':
     out['revisions']=[{'target':'predicate:colour','op':'add','new_value':{'item':'1','field':'colour','op':'eq','value':'green','unit':'','hard':True},'quote':a,'explicit':True}]
     out['clauses']=[{'quote':a,'kind':'represented' if path.name=='agent.py' else 'condition','targets':['colour']}]
    return out
   w=h.World([h.product('a','Widget A',30,colour='red')],QUERY,shopper=shopper);r=run(path,w,compiled(),interpret=interpret)
   record('informative',name,w,r,first=first,answer=answer,native_clause_kind='represented' if name=='M0' else 'condition')
 for declared in [False,True]:
  c=compiled();tools=h.plain_tools()
  if declared:
   quote='Returns the shopper reply in reply and delivery metadata timestamp.'
   tools[2]['function']['description']+=' '+quote
   next(a for a in c['actions'] if a['role']=='message')['reply_contract']={'quote':quote,'path':['reply'],'metadata':[['timestamp']]}
  w=h.World([h.product('a','Widget A',30)],QUERY,tools=tools)
  def on_call(w,name,args):
   if name=='message':
    w.messages.append(args['content']);w.replies.append('Yes.');return {'reply':'Yes.','timestamp':'2026-12-05T10:00:00Z'}
  w.on_call=on_call;r=run(path,w,c,interpret=lambda q,k,v:interpreted(path,q,v))
  record('metadata',name,w,r,declared=declared)
(OUT/'focused-results.json').write_text(json.dumps(ROWS,indent=2,ensure_ascii=False)+'\n')
print('TOTAL',len(ROWS))
