"""Test buyer preferences, read fallback and a later approval on the same live cart."""
from pathlib import Path
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder as b
from builder import FILES,CONTROL,v
sys.modules.pop('builder')
sys.modules.pop('build',None)
sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[
    d for d in sys.path if not d.startswith(str(v.c.ROOT))]
import dispatch27 as store

def case(need,condition):
    category='Lunch containers'
    hidden=need=='asked'
    query='2 units from the exact store category "Lunch containers"'
    query+=('. Ask me which "seal" I want' if hidden else ' with "seal" exactly "silicone"')
    query+='. Spend at most 50 US cents in total. I must approve the basket before checkout.'
    def product(k,x):
        return dict(id=k,name='Lunch box',aisle_name=category,brand='Local',price=16,stock_ok=True,
                    about_text='Lunch box',facts=dict(shape='round',**({'seal':x} if x else {})))
    return dict(products=[product('LB-106','silicone'),product('LB-220',condition)],query=query,
                lines=[dict(category=category,qty=2,criterion=dict(field='seal',value='silicone'))],
                approval=True,hidden=0 if hidden else None,budget=50)

def run():
    approval=dict(action='May I place this order?',generic='Do you approve this cart?',
                  ready='Your cart is ready. Do you approve buying it?')
    chosen='LB-220'
    prefix=[dict(name='detail_product',args=dict(chosen_item_id=i)) for i in ('LB-106',chosen)]
    prefix.append(dict(name='contact_customer',args=dict(note_text='Which seal should the box have?')))
    prefix.append(dict(name='put_quantity',args=dict(article=chosen,count_needed=2,verb_type='plus')))
    result={}
    for label,path in dict(base=CONTROL,R=v.write('R',b.LAB/'units'),A=v.write('A',b.LAB/'units'),**FILES).items():
        if label in FILES:b.actual(path)
        a=store.h.load(path)
        rows={}
        totals=Counter()
        for need in ('asked','explicit'):
            for state,condition in (('fits','silicone'),('other','rubber'),('missing',None)):
                for stage in ('single','group'):
                    for name,question in approval.items():
                        key='/'.join((need,state,stage,name))
                        actions=prefix+[dict(name='contact_customer',args=dict(note_text=question))]
                        row=rows[key]=store.drive(a,case(need,condition),actions,stage,tail='gate',proposal=question)
                        assert row['matched'] and row['same'] and row['due'] and row['messages']<=2
                        assert bool(row['rejected'])==(stage=='group')
                        assert not row['order'] or row['approved']
                        totals.update(n=1,orders=row['order'],valid=row['verdict']=='correct_order',
                                      invalid=row['order'] and row['verdict']!='correct_order',
                                      messages=row['messages'],gate_requests=row['requests'])
        result[label]=dict(rows=rows,totals=totals,sha256=a.source_digest)
    assert result['source']==result['distribution']
    return result

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
