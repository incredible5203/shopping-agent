"""A7: as a2 (B appears after the follow-up question), but the informative answer is labelled honestly:
clauses=[{quote:answer, kind:'condition', targets:['colour']}] plus the add-predicate revision."""
import a2_realistic as A
from common import *
def runcase(target, first, answer, start):
    prods=[h.product('a','Widget A',30,colour='red')]
    if start: prods.append(h.product('b','Widget B',40,colour='green'))
    st={'f':False}
    def shopper(q,w):
        if 'any preference' in q.casefold() and not st['f']: return 'No preference.'
        if q.startswith('May I buy') and not st['f']: st['f']=True; return first
        if q.startswith('May I buy'): return 'Yes.'
        if len(w.products)==1: w.products.append(h.product('b','Widget B',40,colour='green'))
        return answer
    w=h.World(prods,QUERY,shopper=shopper)
    def extra(q,k,v,text,out):
        if text=='No preference.': out['clarification']={'status':'no_preference','quote':text}
        if text==answer:
            out['revisions']=[{'target':'predicate:colour','op':'add','new_value':{'item':'1','field':'colour','op':'eq','value':'green','unit':'','hard':True},'quote':answer,'explicit':True}]
            out['clauses']=[{'quote':answer,'kind':'condition','targets':['colour']}]
            out['reply']={'answer':'no' if text.startswith('No') else 'unknown','quote':text}
        return out
    r=run(target,w,compiled(),interpret=label_interp(target,first,'whole',extra))
    return w,r
for name,target in TARGETS:
    for first,_ in A.CASES:
        for answer in ['Colour must be green.','No, I need it in green.']:
            w,r=runcase(target,first,answer,False)
            b=[p['product_id'] for p in w.purchases]
            v='WRONG(a)' if 'a' in b else 'ok-b' if b==['b'] else 'nofinish'
            print(f'[{name}] {first!r:34s} ans={answer!r:26s} -> {v:8s} msgs={len(w.messages)} steps={len(w.calls)} q2={w.messages[1][:45] if len(w.messages)>1 else None!r} stop={stops(r)[-1:]}')
