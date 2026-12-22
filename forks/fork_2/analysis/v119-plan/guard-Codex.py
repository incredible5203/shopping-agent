"""Distinguish adding to a cart from reducing an existing line at the last dispatch boundary."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json
K=Path(__file__).resolve().parent
M=runpy.run_path(str(K.parent/'v111-plan/race61/measure-Codex.py'))
class Dispatched(Exception):pass
def run(m,op,mode,detail,quantity):
    reduce=op=='reduce'
    ask='Reduce the existing line for the jug to one even if it is plastic. Only buy glass.'if reduce else'Buy a jug with material: glass.'
    s=M['shop'](m,ask)
    s.roles={'cart':'ChangeLine','buy':'Pay','ask':'Message'}
    s.items=[m.Item('jug','Jugs',1,['material: glass'])]
    record=dict(id='i',name='Jug',category='Jugs',price=119)
    if detail!='unknown':record['attributes']={'material':detail,'origin':'north'}
    M['put'](s,m._restore(record))
    if detail=='unknown':s.full.clear()
    if reduce:s.cart_lines={'i':3}
    req=dict(item_id='i',quantity=quantity,operation=mode)
    need=s.review_requirement('i',1,'material: glass',{'i':1},False)
    def intercept(name,args,*a):
        assert name=='ChangeLine'and args==req
        raise Dispatched
    s.env.call=intercept
    try:s.act('ChangeLine',req)
    except Dispatched:sent=True
    else:sent=False
    return dict(sent=sent,hold=s.edit_hold,need=need,request=ask,args=req,before=s.cart_lines,detail=detail)
def main(q,out):
    results={};by={}
    for arm in ('base','joined','mixed','strict'):
        m=M['load'](q,arm)
        rows={};counts=Counter()
        for (intent,op,qty),detail in product([('add','add',1),('add','set',1),('reduce','set',1),('reduce','set',0),('reduce','remove',2)],('glass','plastic','unknown')):
            key=f'{intent}/{op}/{qty}/{detail}'
            row=run(m,intent,op,detail,qty)
            rows[key]=row
            counts[intent+'/'+('sent'if row['sent']else'held')]+=1
        results[arm]=rows
        by[arm]=counts
        print(arm,counts,flush=True)
    assert results['base']==results['joined']
    k='reduce/set/1/plastic'
    assert results['joined'][k]['sent']and not results['mixed'][k]['sent']
    (out/'guard-Codex.json').write_text(json.dumps(dict(by=by,rows=results),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
