"""Vary the source of a stock label and the ambiguity of an absolute contract without changing the seller oracle."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,inspect,sys,json
K=Path(__file__).resolve().parent
D=runpy.run_path(str(K.parent/'v126-plan/direction-Codex.py'))
E=D['E']
def fixture():
    body=inspect.getsource(D['visit']).replace('def visit(pair,c):','def visit(pair,c,variant):')
    # This alternative seller clamps excessive removals to zero.
    assert body.count('=have-want')==1
    body=body.replace('=have-want','=max(0,have-want)')
    def insert(text,block):
        nonlocal body
        assert body.count(text)==1
        body=body.replace(text,block+'\n'+text)
    insert('    s=m.Loom(','''    if variant in ('shadow','shadow-last','same'):
        other=deepcopy(next(t for t in tools if t['function']['name']==op))
        if variant!='same':
            other['function']['description']='Set the quantity of pieces for an item.' if mode=='decrement' else 'Remove the specified quantity from this line.'
        if variant=='shadow':tools.insert(0,other)
        else:tools.append(other)''')
    insert('    shop.items[i]=deepcopy(r)',"""    if variant in ('wrong-key','correct-key','missing-key','key-replaced'):
        r['featured']=False
        candidate='featured' if variant=='wrong-key'else'not_in_record'if variant=='missing-key'else'in_stock'
        s.stock_key=s.shape_named({'products':[r]},'products',op,{m.STK:candidate})[m.STK]
    if variant=='zero':r['in_stock']=0
    if variant=='revoked':s.absorb(m._restore(dict(r,in_stock=False)))""")
    insert("    if absolute and view!='absent':","""    if variant=='key-replaced':s.stock_key='featured'
    if variant=='other-row':s.absorb(m._restore(dict(r,id='foreign',item_id='foreign',in_stock=False)))
    if variant=='foreign-key':s.stock_key=None""")
    insert('    s.act(op,args)',"""    snapshot['declarations']=[t['function'].get('description')for t in tools if t['function']['name']==op]
    snapshot['inferred']=s.stock_key
    snapshot['direct']=r.get(s.stock_key)""")
    g=dict(D)
    exec(compile(body,'seller-controls','exec'),g)
    return g['visit']
def main(q,z):
    visit=fixture()
    arms=json.loads((q/'meta.json').read_bytes())
    inputs={}
    for variant,source,(op,have,want)in product(('correct-key','wrong-key','missing-key','key-replaced','foreign-key','zero','revoked','other-row'),
                ('right','off','revived'),(('set',1,2),('set',3,2),('ADD',1,1),('Remove',3,1))):
        if variant=='revoked'and source!='right':continue
        inputs[f'{variant}/{source}/{op}/{have}']=[variant,[op,have,want,source,'fresh']]
    for variant,op in product(('shadow','shadow-last','same'),('set','decrement')):
        inputs[f'{variant}/wrong/{op}']=[variant,[op,1,2,'wrong','fresh']]
    rows={};summ={}
    for a in ('base','unique','stock','both'):
        pair=D['A']['FIX']['load'](str(q/'arms'/(a+'.py')))
        data=rows[a]={}
        stats=summ[a]={}
        for k,(variant,c)in inputs.items():
            w=data[k]=json.loads(E['pack'](visit(pair,c,variant)))
            r=rows['base'][k]
            assert w['before']==r['before']
            for title in ('all',variant):
                stats.setdefault(title,Counter()).update(n=1,correct=int(w['correct']),lost=int(r['correct']and not w['correct']),
                   gain=int(not r['correct']and w['correct']),changed=int(w!=r),blocked=int(not w['dispatched']and w['expected']))
        print(a,stats['all'],[k for k in data if data[k]!=rows['base'][k]],flush=True)
    E['save'](z,'challenge',dict(rows=rows,inputs=inputs),dict(by=summ,programs=arms))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
