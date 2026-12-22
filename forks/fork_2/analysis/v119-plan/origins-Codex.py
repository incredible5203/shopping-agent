"""Match each original load, qualified owner and full set of possible definition sites after insertion."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,re,sys
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'profile-diff-Codex.py'))
def collect(folder,old):
    line=T['line']if old else lambda n:n
    table=json.loads(lzma.open(folder/'flow-Codex.json.xz').read())
    found=Counter()
    for key,info in table.items():
        name=re.sub(r'@(\d+)',lambda m:'@'+str(line(int(m[1]))),key)
        def site(pos):
            if isinstance(pos,str):return pos
            n,_,op=info['locations'][str(pos)]
            return str(line(n))+' '+op
        for variable,reads in info['reads'].items():
            for pos,src in reads:found[name,variable,site(pos),tuple(sorted(map(site,src)))]+=1
    return found
def audit():
    x,y=collect(K.parent/'v118-build',True),collect(K/'final',False)
    assert x.total()==46157 and y.total()==46345
    assert not x-y,list((x-y).items())[:12]
    diff=y-x
    assert diff.total()==188
    assert diff['Interview.note_reply@7950','eligible','8269 LOAD_FAST_CHECK',('8259 STORE_FAST',)]==1
    assert sum(v for (_,_,site,_),v in diff.items()if site.endswith('LOAD_FAST_CHECK'))==1
    return dict(matched=x.total(),added=diff.total(),reads=[[*k,v]for k,v in sorted(diff.items())])
if __name__=='__main__':
    data=json.dumps(audit(),sort_keys=True,indent=1)+'\n'
    path=K/'origins-Codex.json'
    if '--write'in sys.argv:path.write_text(data)
    assert path.read_text()==data
    print('All original load origins reconciled.')
