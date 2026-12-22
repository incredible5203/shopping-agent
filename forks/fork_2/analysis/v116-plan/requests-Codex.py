"""Control brief omissions independently of the scripted cart. Score only extraction and seller review."""
from pathlib import Path
from collections import Counter
import runpy,json,sys
K=Path(__file__).resolve().parent
M=runpy.run_path(str(K.parent/'v111-plan/race61/measure-Codex.py'))
def evaluate(m):
    literal=[dict(case=c,outcome=M['request_result'](m,c))for c in M['literal_cases']()]
    rows={}
    for name,key,value in [('headlamp','finish','amber'),('canteen','material','steel'),('pencil','grade','soft')]:
        need=key+': '+value
        for label,request,qty,other in [
            ('simple',f'Buy a {name} with {need}.',1,False),
            ('extra clause',f'Buy a {name} with {need}. Wait for my approval.',1,False),
            ('two lines',f'Buy a {name} with {need} and a map with finish: matte.',1,True),
            ('numeric',f'Buy 3 x {name} with {need}.',3,False),
            ('words',f'Buy three {name}s with {need}.',3,False)]:
            modes=['complete','missing detail']
            if qty>1:modes+=['missing quantity','missing both']
            if other:modes+=['missing line','missing both']
            for mode in modes:
                items=[dict(name=name,shelf=name,quantity=1 if mode in ('missing quantity','missing both')else qty,
                            musts=[]if mode in ('missing detail','missing both')else [need])]
                if other and mode not in ('missing line','missing both'):items.append(dict(name='map',shelf='maps',quantity=1,musts=['finish: matte']))
                s=M['shop'](m,request)
                brief=dict(items=items,roles={'buy':'finish'})
                s.ask_brief=lambda:brief
                s.read_request()
                assert s.calls==s.step==s.msg_used==0
                needed=[list(r)for r in s.needs_now()]
                exact=(len(s.items)==1+other and s.items[0].qty==qty and [1,need]in needed and
                       (not other or [2,'finish: matte']in needed))
                rows['/'.join((name,label,mode))]=dict(request=request,mode=mode,brief=brief,active=needed,
                    actual=[[i.name,i.shelf,i.qty,i.musts]for i in s.items],correct=exact)
    return dict(literal=literal,rows=rows)
def main(q,out):
    base,trial=[evaluate(M['load'](q,a))for a in ('base','selected')]
    assert base==trial
    print(Counter(r['outcome']for r in base['literal']))
    print(Counter((r['mode'],r['correct'])for r in base['rows'].values()))
    (out/'requests-Codex.json').write_text(json.dumps(base,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
