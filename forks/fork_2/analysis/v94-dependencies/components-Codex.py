"""Close indirect references such as item.qty outside Item itself using actual receiver types."""
from collections import Counter
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'trace-Codex.py'))
def collect(q,deck,graph,arm):
    pair=R['G']['pair'](R['B']['W'],q,arm)
    mod=pair[0]
    source=mod.Loom.note_reply.__code__.co_filename
    hits=Counter()
    def observe(name):
        cls=getattr(mod,name)
        get,put=cls.__getattribute__,cls.__setattr__
        names={k.split('.',1)[1]for k in graph['fields']if k.startswith(name+'.')}
        def log(f,key,op):
            if key in names and f.f_code.co_filename==source:hits[name+'.'+key,op,f.f_code.co_qualname,f.f_lineno]+=1
        def read(self,key):
            log(sys._getframe(1),key,'get')
            return get(self,key)
        def write(self,key,v):
            log(sys._getframe(1),key,'set')
            return put(self,key,v)
        cls.__getattribute__,cls.__setattr__=read,write
    for name in sorted(set(graph['mro'])-set(graph['mro']['Loom'])):observe(name)
    for n,k,visit,c,expected in deck:
        assert json.loads(R['pack'](visit(pair,c)))==expected[arm],(arm,n,k)
    return [[*k,v]for k,v in sorted(hits.items())]
def summarize(sites):
    external=[v for v in sites if v[0].split('.')[0]!=v[2].split('.')[0]]
    return dict(sites=len(sites),events=sum(t[-1]for t in sites),fields=len({t[0]for t in sites}),
                external_sites=len(external),external_fields=len({t[0]for t in external}),external_functions=len({t[2]for t in external}))
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    f=q/'components-Codex.json'
    if q!=J:
        deck=R['sample']()
        graph=R['graph']['read']()
        data={}
        for arm in ('base93','linked94'):
            rows=collect(q,deck,graph,arm)
            data[arm]=dict(summary=summarize(rows),rows=rows)
        f.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
    for arm,r in json.loads(f.read_bytes()).items():
        assert summarize(r['rows'])==r['summary']
        print(arm,r['summary'])
