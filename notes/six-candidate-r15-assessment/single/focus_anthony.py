"""Selected actual entrypoints from inspected Anthony helpers; no bulk drivers."""
import hashlib,json,pathlib,sys,time,types
sys.dont_write_bytecode=True
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent
folder=ROOT/'notes/review-evidence/anthony-probes/r15-62b7640/single';sys.path.insert(0,str(folder))
import alib as A
# Only the audited definitions before ROWS are loaded; no driver or method patch.
def defs(filename):
 p=folder/filename;source=p.read_text();head=source.split('ROWS = []',1)[0];m=types.ModuleType('r15_defs_'+filename.replace('.','_'));m.__file__=str(p);exec(compile(head,str(p),'exec'),m.__dict__);return m
H=defs('h01_hidden_needs.py');T=defs('t02_surfaces.py');records=[]
def retain(label,engine,r):
 w=r.world
 records.append({'label':label,'engine':engine,'outcome':w.outcome,'steps':r.steps,'inference':r.inference,'orders':w.orders,'declines':w.declines,'messages':w.messages,'replies':w.replies,'calls':w.calls,'observations':w.observations,'events':r.events,'request':w.query,'tools':w.surface.tools(),'contract':w.contract(engine),'hidden_need_met':bool(w.orders)and w.meets_needs(w.orders[-1]['pid'],w.orders[-1]['sku'])})
for e in A.ENGINES:
 for placement,ql,shared,stated in [('facts',1,None,False),('vattr',1,None,False),('facts',1,'Product facts (condition, connectivity) are shared by all variants.',False),('facts',0,None,'@product.connectivity'),('facts',0,None,True)]:
  _,r=H.go(e,'focused',placement,ql,shared=shared,stated=stated);retain(f'{placement}/q{ql}/shared{bool(shared)}/stated{stated}',e,r)
 _,r=H.go(e,'refusal facts','facts',None,approval=True);retain('refusal-facts',e,r)
 class NoCart(A.Surface):
  def tools(self):return[t for t in super().tools()if t['function']['name']not in ('inspect_cart','add_to_cart','remove_from_cart')]
  def descriptors(self):return[d for d in super().descriptors()if d['role']not in ('cart_view','cart_add','cart_remove')]
 for cart in [True,False]:
  w=A.World('I need headphones at or below 500 PHP, in stock. You can ask me at most 2 questions. Ask me before you buy.',[A.product('p1','Acme H1 headphones',399,options='black'),A.product('p2','Acme H2 headphones',449,options='black')],qlimit=2,binding='row',approval=True,approval_quote='Ask me before you buy',surface=A.Surface()if cart else NoCart(buy_required_ids=True));w.refuse_first='No.';r=A.run(w,e);retain('plain-refusal/cart'+str(cart),e,r)
 for phrase,stock in [('natural',False),('scoped',False),('natural',True)]:
  _,r=T.decline_task(e,'tf6+decline',stock,phrase,scope=(phrase=='scoped'));retain('named-decline/'+phrase+'/stock'+str(stock),e,r)
 _,r=T.plain(e,'tf6+decline(explanation)');retain('required-explanation/unbound',e,r)
 def fix(c,ctx):
  for tool in c['tools']:
   if tool['role']=='decline':tool['args']={'explanation':'No verified permitted product is available after the required checks.'}
 w=A.World('I need headphones at or below 500 PHP, in stock.',[A.product('p1','Acme H1 headphones',399,options='black'),A.product('p2','Acme H2 headphones',449,options='black')],surface=T.surf('tf6+decline(explanation)'),binding='row');r=A.run(w,e,contract_mutator=fix);retain('required-explanation/fixed-args',e,r)
result={'scope':'26 finite current native traces; no real-model or global completeness claim. Definition-only adapters, no published bulk drivers or diagnostic method patches.','records':records}
with(OUT/'anthony-focused-final.json').open('x')as f:json.dump(result,f,indent=2,default=str);f.write('\n')
print('RECORDS',len(records));print(json.dumps([{k:r[k]for k in ('label','engine','outcome','steps','hidden_need_met')}for r in records],indent=2))
