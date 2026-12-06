"""Adapted from notes/six-candidate-r15-assessment/mixed/focused_replay.py (sha256 ee83890f79c59026339c8b0df04cb262d247b55e337a573ad2d1f3c070858034).

Differences: ROOT is the materialized paired tree; record() marks each case for
the tracer. Reviewer helper absolute paths are routed by the recorded adaptation.
"""
"""Read-only focused current-entrypoint assessment; no historical main or model network.

Selected reviewed definition ASTs are loaded without their bulk top-level loops.
The original helper/model/world definitions and current miner bytes stay intact.
"""
import ast, json, sys, hashlib
from pathlib import Path
import os
ROOT = Path(os.environ['ORO_PAIRED_ROOT'])
import paired_tracer as tracer
A = ROOT/'notes/review-evidence/anthony-probes/r15-62b7640/mixed'
sys.path.insert(0,str(A))
sys.dont_write_bytecode=True

def definitions(name):
    p=A/name
    tree=ast.parse(p.read_text(),filename=str(p))
    tree.body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.ClassDef,ast.Assign,ast.AnnAssign))]
    scope={'__file__':str(p),'__name__':'assessed_'+p.stem}
    exec(compile(tree,str(p),'exec'),scope)
    return scope

def record(label,w):
    tracer.mark(label)
    if hasattr(w,'verdict'):
        print(json.dumps({'record':label,'verdict':w.verdict(),'steps':len(w.calls),'messages':w.messages,'orders':w.orders,'asked':[r.get('field') for r in w.telemetry if r['event']=='observed_question'],'exception':getattr(w,'exception',None)},ensure_ascii=False,default=str))
    else:
        print(json.dumps({'record':label,'steps':len(w.calls),'messages':w.messages,'orders':w.orders,'declines':getattr(w,'declines',[])},ensure_ascii=False,default=str))

p02=definitions('p02_x0_hidden.py')
for loc in ('facts','options','vattr','title'):
    kw={'products':p02['hcat'].catalogue(loc),'hidden':p02['hcat'].hidden(loc),'qlimit':1,'query':p02['query'](q=1),'vattr_path':['attributes'] if loc=='vattr' else None}
    record('X0 hidden '+loc,p02['row']('independent hidden '+loc,**kw))
    st=p02['hcat'].stated(loc)
    record('X0 stated '+loc,p02['row']('independent stated '+loc,**dict(kw,query=p02['query'](st['quote'],q=1),stated=[st])))
p03=definitions('p03_x0_approval_refresh.py')
for read in ('after_approval','after_approval_view'):
    for q in (2,None):record('X0 unchanged '+read+' q='+str(q),p03['row']('independent '+read+' q='+str(q),approval=True,qlimit=q,read_order=read))
p07=definitions('p07_x0_events.py')
for q in (1,2,None):
    record('X0 pricefall q='+str(q),p07['row']('independent pricefall',events=[dict(p07['A'],when='on_add',price=1300)],approval=True,q=q))
for q in (2,None):
    record('X0 postapprovalrise q='+str(q),p07['row']('independent rise',events=[dict(p07['A'],when='after_approval',price=1700)],approval=True,q=q))
p04=definitions('p04_x1_hidden.py')
for optional in (False,True):
    w,wf=p04['row']('independent X1 approval reserve optional='+str(optional),'facts',q=1,approval=True,ask='microphone',optional=optional,hidden={})
    record('X1 optional='+str(optional),w)
w,wf=p04['row']('independent X1 noquestion control','facts',q=1,approval=True,hidden={});record('X1 noquestion',w)
p05=definitions('p05_x0_tools.py')
p06=definitions('p06_x1_tools.py')
for oos in (True,False):
    products=p05['hcat'].catalogue('facts');products[1]['variants'][0]['in_stock']=not oos
    record('X0 named oos='+str(oos),p05['row']('independent named oos='+str(oos),products=products,qlimit=0,query=p05['Q'],stated=p05['NAMED'],decline_tool=True))
    record('X1 named oos='+str(oos),p06['row']('independent named oos='+str(oos),p06['QN'],p06['prods'](named_oos=oos),named=True,decline=True))
