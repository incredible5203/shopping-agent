"""Vary the number of repeated bad suggestions before a valid alternative appears. The seller grades each line."""
from pathlib import Path
from collections import Counter
import inspect,json,runpy,sys
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K.parent/'v119-build/resources-Codex.py'))
E=R['E']
def build():
    source=inspect.getsource(R['X']['run'])
    source=source.replace("    serve=real.respond","""    alternate=list(real.items)[1]
    real.items[alternate]['attributes']['material']='steel'
    real.items[alternate]['price']=real.items[ident]['price']
    proposed=0
    serve=real.respond""")
    source=source.replace("            request(kind,[messages,tools])","""            nonlocal proposed
            request(kind,[messages,tools])""")
    source=source.replace("                args=dict(item_id=ident,quantity=1)","""                if arm=='cut'and proposed>=2:return dict(content='stop')
                proposed+=1
                args=dict(item_id=ident if proposed<=c['repeat']else alternate,quantity=1)""")
    source=source.replace('if bought and not good:', 'if bought and ident in real.receipt:')
    source=source.replace("if not good and any(a['role']=='cart' and not a['refused']", "if any(a['role']=='cart' and a['args']['item_id']==ident and not a['refused']")
    source=source.replace('if good and (not required', 'if (not required')
    source=source.replace('real.receipt!={ident:1}','real.receipt!={alternate:1}')
    env=dict(R['X'])
    exec(compile(source,'next-offer','exec'),env)
    return env['run']
def main(q,out):
    fn=build()
    data=E['raw'](R['J']/'resource-Codex.json.xz')['episodes']['inputs']
    inputs={k+'/'+str(n):dict(c,repeat=n)for k,c in data.items()if c['fact']=='plastic'and c['mode']=='delta'
             for n in (0,1,2,4)}
    rows={};summary={}
    for arm in ('base','combined','cut'):
        pair=R['load'](q,'combined'if arm=='cut'else arm)
        obs=rows[arm]={}
        totals=summary[arm]={}
        for k,c in inputs.items():
            value=obs[k]=json.loads(E['pack'](fn(pair,c,arm)))
            ref=rows['combined'if arm=='cut'else'base'][k]
            assert value['end']and not value['faults']
            for g in ('all',str(c['repeat'])):
                x=totals.setdefault(g,Counter())
                x.update(n=1,correct=int(not value['errors']),lost=int(not ref['errors']and bool(value['errors'])),
                         new=int(bool(set(value['errors'])-set(ref['errors']))),paid=int(bool(value['receipt'])),
                         more=int(len(value['prompts'])>len(ref['prompts'])))
                x.update(value['errors'])
        print(arm,totals['all'],flush=True)
    E['save'](out,'retry',dict(inputs=inputs,rows=rows),dict(by=summary))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
