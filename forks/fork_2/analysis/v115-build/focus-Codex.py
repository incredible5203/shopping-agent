"""Replay both stores and additional conversations in two orders on a named build."""
from pathlib import Path
import runpy,sys,json,lzma
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v115-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(P/'panels-Codex.py'))
def original(name):
    b=(P/(name+'-Codex.json.xz')).read_bytes()
    assert R['sha'](b)==json.loads((P/(name+'-Codex.json')).read_bytes())['archive']
    return json.loads(lzma.decompress(b))
def run(source,out):
    assert I['sha'](source.read_bytes())==I['PIN']
    stores=R['cases']()
    old=original('base-panels')
    candidate=old['rows']|original('letter-panels')['rows']
    assert old['inputs']=={n:t for n,(_,t)in stores.items()}
    E=R['E']
    E['workshop'].__globals__['examples']=runpy.run_path(str(P/'challenge-Codex.py'))['examples']
    api,deck=E['workshop']()
    challenge=original('challenge')
    assert deck==challenge['inputs']
    stores['challenge']=(api,deck)
    for k,v in challenge['rows']['base'].items():
        name='challenge/'+k.split('/',1)[1]
        old['rows'][name]=v
        candidate[name]=challenge['rows']['letter'].get(k,v)
    ids=sorted(candidate,key=lambda k:tuple(k.split('/')[1:])+tuple(k.split('/')[:1]))
    report={}
    for kind,order in [('interleaved',ids),('reverse',ids[::-1])]:
        pair=api['FIX']['load'](str(source))
        observed={}
        for key in order:
            n,k=key.split('/',1)
            world,cases=stores[n]
            v=json.loads(R['pack'](world['visit'](pair,cases[k])))
            row=dict(visit=v,errors=sorted(set(world['errors'](cases[k],v))))
            assert row==candidate[key],(kind,key)
            observed[key]=row
        by=R['score'](stores,old['rows'],observed)
        report[kind]=R['sha'](R['pack'](observed))
        print(kind,by['all'],flush=True)
    assert len(set(report.values()))==1
    assert [by[k]['correct']for k in ('foil','ceramic','challenge')]==[304,432,264]
    assert by['all']['lost']==by['all']['new_error']==0
    payload=dict(digests=report,program=I['META'],by=by)
    out.write_text(json.dumps(payload,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
