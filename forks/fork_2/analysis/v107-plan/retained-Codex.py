"""Measure changed internal evidence as well as seller and buyer effects in the earlier focused groups."""
from pathlib import Path
from itertools import zip_longest
from multiprocessing import get_context
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
P=runpy.run_path(str(J/'prior-Codex.py'))
read,sha,pack,H,X=[P[k]for k in ('read','sha','pack','H','X')]
def run(job):
    n,order=job
    deck,expected=decks[n]
    lists=[sorted(g.items())for g in deck.values()]
    mixed=[x for batch in zip_longest(*lists)for x in batch if x]
    rows=([x for g in lists for x in g],mixed,mixed[::-1])[order]
    pair=H['load'](str(path))
    changes={}
    obs={}
    for k,(m,c)in rows:
        t=obs[k]=H['visit'](m,pair,c)
        if expected[k]!=t:changes[k]=[c,expected[k],t]
    assert obs.keys()==expected.keys()
    print(n,order,len(obs),len(changes),flush=True)
    return n,dict(total=len(obs),before=sha(pack(expected)),after=sha(pack(obs)),delta=changes)
def collect(q):
    global decks,path
    path=q/'arms/chain.py'
    meta=read(q/'meta.json')['chain']
    assert sha(path.read_bytes())==meta['sha256']
    ref=read(J/'prior-Codex.json')
    jobs=ref['orders']
    decks={n:P['source'](n)for n in ref['results']}
    out={}
    with get_context('fork').Pool(3) as pool:
        for n,r in pool.imap_unordered(run,jobs):
            assert out.setdefault(n,r)==r
            assert r['before']==ref['results'][n]['digest']
    return lzma.compress(pack(dict(program=meta,results=out,orders=jobs)),preset=3)
def report(raw):
    d=json.loads(lzma.decompress(raw))
    result={}
    for n,r in d['results'].items():
        fields=Counter()
        stats=Counter()
        for k,(c,b,t)in r['delta'].items():
            fields.update([u for u in t if t[u]!=b[u]])
            stats.update(X['X']['evaluate'](c,b,t))
        result[n]=dict(total=r['total'],digest=r['after'],changed=len(r['delta']),fields=fields,stats=stats)
    return dict(program=d['program'],archive=sha(raw),results=result)
if __name__=='__main__':
    dst=J/'retained-Codex.json.xz'
    if len(sys.argv)>1:
        dst.write_bytes(collect(Path(sys.argv[1])))
        dst.with_suffix('').write_text(json.dumps(report(dst.read_bytes()),indent=1,sort_keys=True)+'\n')
    assert report(dst.read_bytes())==read(dst.with_suffix(''))
