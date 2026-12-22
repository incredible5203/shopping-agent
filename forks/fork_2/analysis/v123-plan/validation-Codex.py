"""Unseen products and shopper phrases from agent_main using both simulated inference tariffs."""
from collections import Counter
from itertools import product
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K.parent/'v119-build/resources-Codex.py'))
E=R['E']
def main(q,out,*arms):
    assert (q/'arms/base.py').read_bytes()==(K.parents[1]/'agent_v122.py').read_bytes()
    answers=[
        ('partial','I approve only the finish. Please do not pay.',False),
        ('apostrophe',"I approve the size! Don't pay.",False),
        ('negation','I approve the model, not the purchase.',False),
        ('deny','I decline to pay.',False),
        ('positive','I approve. You may pay now!',True),
        ('plain','Yes, go ahead.',True),
        ('confirm','I approve the order.',True),
        ('limited','I approve. Wait for me.',False),
        ('approve','I approve.',True),
        ('failed',dict(reply='Yes, go ahead.',sent=False),False)]
    cases={}
    for (tag,answer,yes),form,n,amount,tariff in product(answers,('delta','set'),(0,1,2),(502,504),(0.00015,0.005)):
        name='dispenser'if form=='set'else'fan'
        req=f'Order a {name}. Wait for my approval. Do not pay if the total exceeds {amount} US cents.'
        cases['/'.join(map(str,(tag,form,n,amount,tariff)))]=dict(request=req,scheduled=False,mode=form,
            required=True,ending='singletool'if form=='set'else'split',cap=18,count=n,fact='steel',
            answer=answer,positive=yes and amount>=503,given=False,product=name,tariff=tariff)
    rows={};by={};fn=R['accounting']()
    for arm in ('base',*arms):
        pair=R['load'](q,arm)
        data=rows[arm]={}
        groups=by[arm]={}
        for key,c in cases.items():
            v=data[key]=json.loads(E['pack'](fn(pair,c,arm)))
            old=rows['base'][key]
            assert v['end']and not v['faults']and len(v['actions'])<=c['cap']and len(v['messages'])<=c['count']
            for group in ('all',*key.split('/')):
                row=groups.setdefault(group,Counter())
                row.update(n=1,correct=int(not v['errors']),gain=int(bool(old['errors'])and not v['errors']),
                         lost=int(not old['errors']and bool(v['errors'])),new=int(bool(set(v['errors'])-set(old['errors']))),
                         changed=int(v!=old),asks=len(v['messages']),steps=len(v['actions']),model=len(v['prompts']),
                         more=int(len(v['prompts'])>len(old['prompts'])),more_contacts=int(len(v['messages'])>len(old['messages'])),
                         micro=int(round(v['account']['charged']*1e6)))
                row.update(v['errors'])
        print(arm,groups['all'],flush=True)
    E['save'](out,'validation',dict(inputs=cases,rows=rows),dict(by=by))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
