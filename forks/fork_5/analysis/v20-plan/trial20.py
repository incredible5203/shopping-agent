"""Reversible plans, exercised without writing a release artifact."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core20 import *
import profile20, products20, refresh20, evolution20, layout20
import last19, scope20, matrix4
from functools import lru_cache

@lru_cache(None)
def variant(arm):
    if arm=='v19':return SOURCE.decode()
    code=layout20.layout(arm.startswith('short'))[0] if arm.startswith(('layout','short')) else space()[0]
    for part in arm.split('-'):
        if part in ('space','layout','short'):continue
        if part in ('axis','separate','multi','scoped'):code=profile20.change(code,part)
        elif part in ('focus','guard','observe','rich','covered','payonly','local','allfacts','contradiction','native'):code=scope20.variant(code,part)
        elif part=='wide':code=profile20.change(code,'wide')
        elif part=='pair':code=products20.patch(code)
        elif part=='safe':code=products20.patch(code,'safe')
        elif part=='bound':
            mark='                    observation[new] = observation.pop(old)'
            assert code.count(mark)==1
            code=code.replace(mark,"                    if old == 'available_quantity' and observation[old] != row[new]:\n                        continue\n"+mark)
        elif part=='single':
            mark='category = self.category_key(len(self.items)==1)'
            assert code.count(mark)==1
            code=code.replace(mark,'category = self.category_key(True) if len(self.items)==1 else self.category_key()')
        elif part=='fee':
            import fee20
            code=fee20.apply(code)
        elif part in ('verified','goods'):
            import paircheck20
            code=paircheck20.apply(code,*(['evidence'] if part=='goods' else []))
        elif part=='charge':code=refresh20.charge(code)
        elif part.startswith('cash'):code=refresh20.variant(code,part[4:])
        else:
            assert set(part)<=set('QPSLVE')
            with patch.object(language,'SOURCE',code.encode()):code=language.variant(part)
        assert len(code.encode())<900000
    compile(code,'<trial>','exec')
    return code

def identity(arm):
    raw=variant(arm).encode()
    return dict(bytes=len(raw),sha256=sha(raw))

def get(arm,key):
    return read('data/'+arm+'/'+key+'.json.xz')

def endpoint(arm,key):
    code=variant(arm)
    if key=='older':return matrix4.multi(ex.load(code))
    if key=='profile':return profile20.run(code)
    if key=='products':return products20.run(code)
    if key=='challenge':return products20.challenges(code)
    if key=='bill':return refresh20.billrun(code)
    if key=='evolve':return evolution20.run(code)
    if key=='refresh':return refresh20.run(code)
    if key=='quotes':
        import stores7
        a=ex.load(code)
        return normalize({k:stores7.entry(a,k) for k in stores7.CASES})
    if key=='fees':
        import fee20
        return fee20.run(code)
    if key=='pairs':
        import paircheck20
        return paircheck20.run(code)
    if key=='combined':
        import combined20
        return combined20.run(code)
    if key=='last':
        with patch.object(last19,'SHA',sha(code.encode())):return last19.run(code)
    if key in tests.DIRECT or key in ('prices','reasons','oldstores','traces'):
        return tests.replay(key,code)
    if key=='compare':
        c=language.base.plan.compare10
        with patch.object(c.t,'trial',variant),patch.object(c,'FINAL',arm),patch.object(
                c.o,'pin',pin),patch.object(c.o,'SOURCE',SOURCE),patch.object(c.o,'SHA',SHA),patch.object(
                c.o,'read',lambda _:read('../v19/audit.json')):
            return c.compare()
    if key=='proof':
        import proof19
        label='QPSLVE' if 'QPSLVE' in arm else 'v18'
        with patch.object(proof19,'variant',lambda _:code),patch.object(
                proof19,'saved',lambda name:get(arm,name.split('-')[-1])):
            return proof19.execute(label)
    with patch.object(language,'variant',lambda _:code):
        return language.collect(key,arm)

def run(arm,keys,record):
    print(arm,identity(arm),flush=True)
    for k in keys:
        data=normalize(endpoint(arm,k))
        if record:
            save('data/'+arm+'/'+k+'.json.xz',data)
        assert get(arm,k)==data
        print(arm,k,sha(encode(data).encode())[:12],flush=True)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    args=sys.argv[1:]
    record=args[:1]==['--record']
    if record:args=args[1:]
    arms,keys=args[0].split(','),args[1:]
    if 'paired' in keys:keys=[k for k in keys if k!='paired']+list(score.PAIRED)+['last']
    for arm in arms:run(arm,keys,record)
