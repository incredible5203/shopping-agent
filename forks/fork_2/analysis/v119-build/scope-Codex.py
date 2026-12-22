"""Repeat historical controls with the new bytes. Keep the fixture implementations and insertion order."""
from pathlib import Path
import runpy,sys,json,inspect
from itertools import product
J=Path(__file__).resolve().parent
P=J.parent/'v119-plan'
U=J.parent/'v119-architecture'
X=runpy.run_path(str(J/'resources-Codex.py'))
E=X['E']
def entry(q,out):
    for name in ('separate','trace'):
        M=runpy.run_path(str(P/(name+'-Codex.py')))
        if name=='separate':M['main'].__globals__['K']=out
        else:M['load'].__globals__['J']=out
        M['main'](q,out)
def properties(q,out):
    for flag in (False,True):
        for rev in (False,True):
            E['study'](q,out,['selected'],flag,reverse=rev)
    runpy.run_path(str(U/'ceiling-Codex.py'))['main'](q,out)
    m=runpy.run_path(str(P/'extraction-Codex.py'))
    module=m['M']['load'](q,'selected')
    baseline=m['M']['load'](q,'base')
    y=m['R']['evaluate'](module)
    z=m['probe'](module)
    assert z==m['probe'](baseline)and len(z)==36
    assert sum(v['correct']for v in y['rows'].values())==24
    assert sum(v['outcome']=='refuted/confirmed'for v in y['literal'])==144
    assert y==m['R']['evaluate'](m['M']['load'](q,'joined'))
    g=runpy.run_path(str(P/'guard-Codex.py'))
    actions={}
    for (intent,op,n),key in product([('add','add',1),('add','set',1),('reduce','set',1),('reduce','set',0),('reduce','remove',2)],('glass','plastic','unknown')):
        r=g['run'](module,intent,op,key,n)
        assert r==g['run'](baseline,intent,op,key,n)
        actions[f'{intent}/{op}/{n}/{key}']=r
    E['save'](out,'brief',dict(rows=y,controls=z,guard=actions),dict(brief=24,controls=36,literal=144,dispatch=len(actions)))
def boundary_records():
    import zipfile,lzma
    with zipfile.ZipFile(U/'observations-Codex.zip')as z:
        h=json.loads(z.read('data/boundaries-Codex.json'))['archive']
        return json.loads(lzma.decompress(z.read('rows/'+h+'.json.xz')))
def sellers(q,out):
    s=runpy.run_path(str(U/'sellers-Codex.py'))
    old=X['archived']('sellers')['local_explicit_pause']
    pair=s['A']['FIX']['load'](str(q/'arms/selected.py'))
    obs={k:s['run'](pair,(*k.split('/'),1))for k in old['cases']}
    t=dict(cases=obs,cache=s['cache'](pair),carry=s['carry'](pair))
    assert json.loads(E['pack'](t))==old
    E['save'](out,'sellers',dict(local_explicit_pause=t),dict(tested=len(obs),correct=sum(v['correct']for v in obs.values())))
    runpy.run_path(str(U/'increase-Codex.py'))['main'](q,out)
    assert E['raw'](out/'increase-Codex.json.xz')==X['archived']('increase')
    B=runpy.run_path(str(U/'boundaries-Codex.py'))
    m=B['load'](q,'selected')
    rows=[r for fn in ('price','dimensions','revisions','items','cart')for r in B[fn](m)]
    assert json.loads(E['pack'](rows))==boundary_records()['rows']
    assert len(rows)==1288
def quantity(q,out):
    g=runpy.run_path(str(P/'states-Codex.py'))
    env=dict(g)
    src=inspect.getsource(g['main']).replace('assert len(keys)==96','assert len(keys)==1568')
    exec(src,env)
    env['main'](q,out)
if __name__=='__main__':globals()[sys.argv[3]](*map(Path,sys.argv[1:3]))
