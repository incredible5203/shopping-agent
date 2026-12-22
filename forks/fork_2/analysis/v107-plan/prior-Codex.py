"""Directly compare the revised candidate with archived observations for every prior focused buyer case."""
from pathlib import Path
from itertools import zip_longest
from multiprocessing import get_context
import sys,runpy,json,lzma
J=Path(__file__).resolve().parent
P=J.parent/'v106-plan'
X=runpy.run_path(str(P/'contrast-Codex.py'))
read,sha,pack,H,D=[X[k]for k in ('read','sha','pack','H','D')]
def run(job):
    n,order=job
    deck,expected=decks[n]
    lists=[[(k,v) for k,v in sorted(g.items())]for g in deck.values()]
    mixed=[r for row in zip_longest(*lists)for r in row if r]
    rows=([x for g in lists for x in g],mixed,mixed[::-1])[order]
    pair=H['load'](str(path))
    outputs={}
    for k,(m,c)in rows:
        t=H['visit'](m,pair,c)
        assert k not in outputs
        assert t==expected[k],(k,n,order,[i for i in t if t[i]!=expected[k][i]])
        outputs[k]=t
    assert len(outputs)==len(expected)
    result=dict(visits=len(outputs),digest=sha(pack(outputs)))
    print(n,order,result,flush=True)
    return n,order,result
def source(name):
    raw=(P/(name+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==read(P/(name+'-Codex.json'))['archive']
    d=json.loads(lzma.decompress(raw))
    v=runpy.run_path(str(P/(name+'-Codex.py')))
    if name in ('contrast','continuity'):
        deck=v['decks']()
        assert {k:{i:c for i,(_,c)in g.items()}for k,g in deck.items()}==d['inputs']
        rows={k:{k+'/'+i:z for i,z in g.items()}for k,g in deck.items()}
        expected={k+'/'+i:d['changes']['inscribed'][k].get(i,t)for k,g in d['base'].items()for i,t in g.items()}
        return rows,expected
    m,cs=v['cases']()
    target=d['rows']['inscribed']if name=='buyer'else d['results']['inscribed']['rows']
    assert cs==d['cases'if name=='buyer'else'inputs']
    return {name:{k:(m,c)for k,c in cs.items()}},target
if __name__=='__main__':
    dest=J/'prior-Codex.json'
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        path=q/'arms/reply.py'
        meta=read(q/'meta.json')['reply']
        assert sha(path.read_bytes())==meta['sha256']
        decks={n:source(n)for n in ('contrast','continuity','buyer','literal')}
        results={}
        jobs=[(n,i)for n in decks for i in ([0,1,2]if n=='contrast'else[2])]
        with get_context('fork').Pool(3) as pool:
            for n,i,r in pool.imap_unordered(run,jobs):
                if n in results:assert results[n]==r
                results[n]=r
        dest.write_text(json.dumps(dict(program=meta,results=results,orders=jobs),indent=1,sort_keys=True)+'\n')
    doc=read(dest)
    assert {n:r['visits']for n,r in doc['results'].items()}==dict(contrast=1522,continuity=1792,buyer=624,literal=576)
