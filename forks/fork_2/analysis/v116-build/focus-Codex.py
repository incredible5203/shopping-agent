"""Replay the scoped plan and the independent limits against one named artifact."""
from pathlib import Path
import runpy,sys,json,lzma,tempfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v116-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
R=runpy.run_path(str(P/'panels-Codex.py'))
def original(name):
    b=(P/(name+'-Codex.json.xz')).read_bytes()
    assert R['sha'](b)==json.loads((P/(name+'-Codex.json')).read_bytes())['archive']
    return json.loads(lzma.decompress(b))
def extra(source):
    with tempfile.TemporaryDirectory()as root:
        q=Path(root)
        (q/'arms').mkdir()
        for arm,p in [('base',I['F']/'agent_v115.py'),('selected',source)]:
            (q/f'arms/{arm}.py').symlink_to(p.resolve())
        (q/'meta.json').write_text(json.dumps(dict(base=I['I']['META'],selected=I['META'])))
        for task in ('boundary','interleave','requests','ownership'):
            runpy.run_path(str(P/(task+'-Codex.py')))['main'](q,q)
            for path in q.glob(task+'-Codex.json*'):assert path.read_bytes()==(P/path.name).read_bytes(),path
        d=lambda key:json.loads((q/(key+'-Codex.json')).read_bytes())
        return dict(boundary=d('boundary')['by']['selected']['all']['correct'],
                    interleave=sum(v['correct']for k,v in d('interleave')['by'].items()if k.startswith('selected')),
                    brief=sum(r['correct']for r in d('requests')['rows'].values()),
                    literal=sum(r['outcome']=='refuted/confirmed'for r in d('requests')['literal']),
                    ownership=len(d('ownership')['selected']))
def run(source,out):
    assert I['sha'](source.read_bytes())==I['PIN']
    stores,_=R['E']['groups']()
    old=original('base-visits')
    candidate=old['rows']|original('limited-visits')['rows']
    assert old['inputs']=={n:t for n,(_,t)in stores.items()}
    ids=sorted(candidate,key=lambda k:tuple(k.split('/')[1:])+tuple(k.split('/')[:1]))
    report={}
    for kind,order in [('interleaved',ids),('reverse',ids[::-1])]:
        pair=stores['trail'][0]['FIX']['load'](str(source))
        observed={}
        for key in order:
            n,k=key.split('/',1)
            world,cases=stores[n]
            v=json.loads(R['pack'](world['visit'](pair,cases[k])))
            row=dict(visit=v,errors=sorted(set(world['errors'](cases[k],v))))
            assert row==candidate[key],(kind,key)
            observed[key]=row
        by=R['R']['score'](stores,old['rows'],observed)
        report[kind]=R['sha'](R['pack'](observed))
        print(kind,by['all'],flush=True)
    assert len(set(report.values()))==1
    assert [by[k]['correct']for k in ('foil','ceramic','challenge','trail')]==[336,520,304,456]
    assert by['all']['lost']==by['all']['new_error']==0
    payload=dict(digests=report,program=I['META'],by=by,extra=extra(source))
    out.write_text(json.dumps(payload,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
