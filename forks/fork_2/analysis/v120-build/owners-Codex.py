"""Locate short-circuit variation by caller and visit. Check each observation against its original contract."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,os
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
def run(out):
    seed=os.environ['PYTHONHASHSEED']
    d=out/seed
    d.mkdir(exist_ok=True)
    sys.argv=[sys.argv[0],'--repeat',str(d),str(J.parents[1]/'dist/agent.py')]
    p=runpy.run_path(str(J/'profile-Codex.py'))
    deck=p['visits']()
    pair=p['get']()
    cls=pair[0].Loom
    f=cls.owner_of
    rows={};totals=Counter()
    def owner(s,label):
        frame=sys._getframe(1)
        if frame.f_code.co_name=='owns':frame=frame.f_back
        if label and label not in s.adopted:
            tag=f'{frame.f_code.co_qualname}@{frame.f_lineno}'
            totals[tag]+=1
            by[tag]+=1
        return f(s,label)
    cls.owner_of=owner
    for n,k,visit,c,expected in deck:
        by=Counter()
        assert json.loads(p['pack'](visit(pair,c)))==expected['selected'],(n,k)
        rows[n+'/'+k]=by
    data=dict(seed=seed,cases=len(rows),total=sum(totals.values()),calls=totals,rows=rows)
    (out/(seed+'.xz')).write_bytes(lzma.compress(p['pack'](data),preset=3))
    print(seed,len(rows),data['total'])
def compare(out):
    reports={p.stem:json.loads(lzma.decompress(p.read_bytes()))for p in sorted(out.glob('*.xz'))}
    initial=next(iter(reports.values()))
    by={k:{seed:v['calls'].get(k,0)for seed,v in reports.items()}for k in set().union(*(t['calls']for t in reports.values()))}
    different={k:v for k,v in by.items()if len(set(v.values()))>1}
    print(different)
    assert all(t['cases']==1222 and t['rows'].keys()==initial['rows'].keys()for t in reports.values())
    raw=lzma.compress(json.dumps(reports,sort_keys=True,separators=(',',':')).encode(),preset=3)
    (J/'owners-Codex.json.xz').write_bytes(raw)
    (J/'owners-Codex.json').write_text(json.dumps(dict(totals={k:v['total']for k,v in reports.items()},different=different),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':(compare if '--compare'in sys.argv else run)(Path(sys.argv[1]))
