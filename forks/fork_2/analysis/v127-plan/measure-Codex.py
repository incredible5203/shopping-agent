"""Compare the actual entry extractors and product decisions with independent buyer and seller oracles."""
from pathlib import Path
import runpy,sys,json,lzma
from collections import Counter
from itertools import product
K=Path(__file__).resolve().parent
A=K.parent
E=runpy.run_path(str(A/'v119-plan/conditions-Codex.py'))
H=runpy.run_path(str(A/'v119-architecture/boundaries-Codex.py'))
M=H['M']
def extra(m):
    for op,(value,need),form,key in product(('under','over','at least','at most'),[(6,7),(7,7),(8,7)],
          ('literal','equal','other','reversed','rate','untyped','range','alternatives','case','old','conflict'),('output','reserve')):
        bound=f'{op} {need} zT'
        expected={'under':value<need,'over':value>need,'at least':value>=need,'at most':value<=need}[op]
        fact=f'{value} zT'
        props={'literal':fact,'equal':f'{value*10} vp = {fact}','other':f'{value*10} vp','reversed':f'{fact} = {value*10} vp',
               'rate':fact+'/s','untyped':str(value),'range':f'{value}-12 zT','alternatives':fact+' or 12 zT',
               'case':f'{value} zt','old':fact,'conflict':fact+' = 12 zT'}
        if form not in ('literal','equal','reversed','old'):expected=None
        s=H['episode'](m,'Buy a jug with '+key+' '+bound+'.')
        s.items=[]
        s.read_items(dict(items=[dict(name='jug',shelf='Jugs',musts=[])]))
        line=key+': '+bound
        active=(1,line)in s.needs_now()
        def add(text):s.absorb(m._restore(H['card'](attributes={key:text,'surface':'plain'})))
        if form=='old':add('19 zT')
        add(props[form])
        match=s.need_holds(H['I'],line,True)
        full=s.review_requirement(H['I'],1,line,{H['I']:1},False)
        yield '/'.join(map(str,(op,value,form,key))),dict(active=active,accepted=match,expected=expected,
                correct=active and match==(expected is True),need=line,seen=props[form],state=full['state'])
def panel(m,raw):
    requests=list(M['literal_cases']())
    lost,inventory=M['products'](m,raw)
    return dict(requests={str(i):dict(case=c,answer=(v:=M['request_result'](m,c)),correct=v=='refuted/confirmed')for i,c in enumerate(requests)},
        catalog={str(i):dict(row=k,observed=r,correct=k[-1]==r)for i,(k,r)in enumerate(inventory.items())},
        hostile={v[0]:dict(row=v,correct=v[3]==v[4])for v in M['stress'](m)},
        blind={v[0]:dict(row=v,correct=v[2])for v in M['blind'](m)},
        dimensions={v['group']+'/'+v['key']:dict(row=v,correct=v['baseline']==v['expected'])for v in H['dimensions'](m)},
        novel=dict(extra(m)),control=M['controls'](m),lost=lost)
def main(q,z):
    p=M['R']/'products.jsonl.xz'
    with lzma.open(p,'rt')as f:raw=[json.loads(line)['product']for line in f]
    meta=json.loads((q/'meta.json').read_bytes())
    rows={};summary={}
    for arm in ('base','drop','parse','scalar','typed','combined','proof'):
        m=M['load'](q,arm)
        r=rows[arm]=json.loads(E['pack'](panel(m,raw)))
        ref=rows['base']
        by=summary[arm]={}
        for name,data in r.items():
            if name in ('control','lost'):
                assert ref[name]==data
                continue
            assert data.keys()==ref[name].keys()
            c=by[name]=Counter()
            for k,v in data.items():
                a=ref[name][k]['correct']
                b=v['correct']
                c.update(n=1,correct=int(b),gain=int(b and not a),lost=int(a and not b),changed=int(v!=ref[name][k]))
        print(arm,' '.join(k+'='+str((v['correct'],v['n'],v['gain'],v['lost']))for k,v in by.items()),flush=True)
    E['save'](z,'measure',rows,dict(programs=meta,by=summary,products=len(raw),source=E['sha'](p.read_bytes())))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
