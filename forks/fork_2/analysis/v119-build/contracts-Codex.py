"""Recheck the retained frame differences while preserving all physical and independent seller checks."""
from pathlib import Path
import runpy,sys,json,lzma
from collections import Counter
K=Path(__file__).resolve().parent
J=K.parent/'v111-plan'
Q=K.parent/'v107-plan'
def retained(q,arm):
    path=Q/'retained-Codex.py'
    s=path.read_text().split("if __name__=='__main__'")[0]
    assert s.count("'arms/chain.py'")==s.count("['chain']")==1
    s=s.replace("'arms/chain.py'",repr('arms/'+arm+'.py')).replace("['chain']","["+repr(arm)+"]")
    from types import ModuleType
    m=ModuleType('v119_retained')
    sys.modules[m.__name__]=m
    m.__file__=str(path)
    exec(compile(s,str(path),'exec'),vars(m))
    b=m.collect(q)
    result=m.report(b)
    (q/(arm+'-retained-Codex.json.xz')).write_bytes(b)
    (q/(arm+'-retained-Codex.json')).write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    return result
def main(q):
    R=runpy.run_path(str(J/'contracts-Codex.py'))
    read=R['read']
    arm='selected'
    meta=read(q/'meta.json')
    assert R['sha']((q/'arms/selected.py').read_bytes())==meta[arm]['sha256']
    dialogue=read(q/'dialogue.json')
    assert len(set(dialogue))==1 and len(dialogue)==3
    d=R['D']['unpack'](q/'dialogue-Codex.json.xz')
    rows={n+'/'+k:t for n,h in d['base'].items()for k,t in (h|d['delta']['selected'][n]).items()}
    assert dialogue==[R['sha'](R['pack'](rows))]*3 and len(rows)==8597
    result=dict(program=meta[arm],dialogue=dialogue)
    check=R['check']
    check.__globals__.update(root=q,meta=meta,arm=arm)
    for n in ('scaled','scale-actors','scale-scope','wide','sellers'):
        k,t=check(n)
        result[k]=t
    result['retained']=retained(q,arm)
    ref=retained(q,'base')
    assert ref['results']==read(Q/'retained-Codex.json')['results']
    (q/'contracts-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
