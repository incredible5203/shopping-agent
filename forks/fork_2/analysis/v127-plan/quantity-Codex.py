"""Follow the recovered count through a local cart call, actual ledger and terminal decision."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,inspect,sys,json
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K.parent/'v119-build/resources-Codex.py'))
X=R['X']
E=X['E']
def exercise():
    text=inspect.getsource(X['run'])
    def change(a,b):
        nonlocal text
        assert text.count(a)==1
        text=text.replace(a,b)
    change("args=dict(item_id=ident,quantity=1)","args=dict(item_id=ident,quantity=s.items[0].qty if c['follow']else 1)")
    change("record(s,'read')","record(s,'read',s.items[0].qty)")
    change("real.receipt!={ident:1} or real.charge!=503","real.receipt!={ident:c['needed']} or real.charge!=real.items[ident]['price']*c['needed']+real.fee")
    env=dict(X)
    exec(compile(text,'quantity-ledger','exec'),env)
    return env['run']
def main(q,z):
    run=exercise()
    inputs={}
    for (word,n),name,mode,ending,follow,style in product([('two',2),('three',3)],('jar','gasket'),('set','delta'),
                 ('singletool','split'),(True,False),('plain','numeric','approval','deny')):
        key='/'.join(map(str,(style,word,name,mode,ending,follow)))
        text=f'Buy {word} {name}s.'if style!='numeric'else f'Buy {n} x {name}.'
        required=style in ('approval','deny')
        if required:text+=' Wait for my approval.'
        inputs[key]=dict(request=text,needed=n,product=name,mode=mode,ending=ending,follow=follow,
                     required=required,cap=18,count=int(required),scheduled=required,fact='steel',given=False,
                     answer='Do not pay.'if style=='deny'else'Yes, go ahead.')
    rows={};by={}
    for arm in ('base','count','joined','suffix','clause'):
        pair=R['load'](q,arm)
        r=rows[arm]={}
        stats=by[arm]={}
        for key,c in inputs.items():
            w=r[key]=json.loads(E['pack'](run(pair,c,'live')))
            ref=rows['base'][key]
            assert not w['faults']and w['end']
            for title in ('all',key.split('/')[0]+'/'+str(c['follow']),c['mode'],c['ending']):
                stats.setdefault(title,Counter()).update(n=1,correct=int(not w['errors']),gain=int(bool(ref['errors'])and not w['errors']),
                   lost=int(not ref['errors']and bool(w['errors'])),wrong=int('receipt'in w['errors']),miss=int('miss'in w['errors']),
                   unauthorized=int('permission'in w['errors']),new=int(bool(set(w['errors'])-set(ref['errors']))),
                   calls=len(w['prompts']),steps=len(w['actions']),questions=len(w['messages']))
        print(arm,stats['all'],stats['plain/True'],stats['plain/False'],flush=True)
    E['save'](z,'quantity',dict(inputs=inputs,rows=rows),dict(programs=json.loads((q/'meta.json').read_bytes()),by=by))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
