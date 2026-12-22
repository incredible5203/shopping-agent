"""Replay v110 contracts with an independent trial, including the complete model and seller observations."""
from pathlib import Path
from multiprocessing import get_context
from itertools import zip_longest
import sys,runpy,json,lzma
J=Path(__file__).resolve().parent
P=J.parent/'v109-plan'
B=J.parent/'v109-build'
C=runpy.run_path(str(B/'contracts-Codex.py'))
X,D,H,pack,sha,read=[C[k] for k in ('X','D','H','pack','sha','read')]
def dialog(i):
    pair=H['load'](str(path))
    out={}
    delta={n:{} for n in groups}
    control={}
    for n,k in orders[i]:
        m,c=groups[n][k]
        t=H['visit'](m,pair,c)
        ref=d['delta']['bundle'][n].get(k,d['base'][n][k])
        if t!=ref:delta[n][k]=t
        control[n+"/"+k]=ref
        out[n+'/'+k]=t
    assert len(out)==8597 and sha(pack(control))==read(J.parent/'v110-plan/contracts-Codex.json')['dialogue'][i]
    if not i:
        base={n:r|d['delta']['bundle'][n]for n,r in d['base'].items()}
        raw=lzma.compress(pack(dict(programs={a:meta[a]for a in ('base110',arm)},orders=[0,1,2],base=base,delta={arm:delta},inputs=d['inputs'])),preset=3)
        info,table=X['score'](raw)
        print(info['stats'][arm]['all'],flush=True)
        (J/'dialogue-Codex.json.xz').write_bytes(raw)
        (J/'dialogue-Codex.json').write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
        (J/'dialogue-Codex.tsv').write_text(table)
    print('dialogue',i,len(out),flush=True)
    return sha(pack(out))
def check(name):
    sys.argv[1]=name
    if name=='scaled':
        p=runpy.run_path(str(P/'price-Codex.py'))
        p['trial'].__globals__.update(root=root,meta=meta)
        rows=p['trial'](arm)[1]
        cases=D['unpack'](P/'scaled-Codex.json.xz')
        assert len(rows)==844 and rows==cases['base']|cases['delta']['scale']
    elif name.startswith('scale-'):
        ctx=runpy.run_path(str(P/'context-Codex.py'))
        rows=ctx['study'](root,[arm])['rows'][arm]
        assert rows==D['unpack'](P/(name+'-Codex.json.xz'))['rows']['scale']
    elif name=='wide':
        numeric=runpy.run_path(str(P/'expanded-Codex.py'))
        env=numeric['run'].__globals__
        env.update(wide=True,q=root,meta=meta)
        env['deck']=numeric['cases']()
        ref=D['unpack'](P/'wide-Codex.json.xz')
        assert json.loads(pack(env['deck']))==ref['inputs']
        rows=json.loads(pack(numeric['run'](arm)[1]))
        assert rows==ref['rows']['scale']
    else:
        test=runpy.run_path(str(P/'retention-Codex.py'))
        test['check'].__globals__['arm']=arm
        return name,test['check'](root,name)
    return name,dict(count=len(rows),digest=sha(pack(rows)))
if __name__=='__main__':
    root,arm=Path(sys.argv[1]),sys.argv[2]
    path=root/f'arms/{arm}.py'
    meta=read(root/'meta.json')
    assert sha(path.read_bytes())==meta[arm]['sha256']
    groups,_=X['get']('scale')
    d=D['unpack'](J.parent/'v110-plan/dialogue-Codex.json.xz')
    assert d['inputs']=={n:{k:c for k,(m,c)in g.items()}for n,g in groups.items()}
    blocks=[[(n,k)for k in sorted(g,reverse=True)]for n,g in reversed(list(groups.items()))]
    mixed=[x for r in zip_longest(*blocks)for x in r if x]
    orders=([x for r in blocks for x in r],mixed,mixed[::-1])
    with get_context('fork').Pool(3)as pool:
        if '--extras'not in sys.argv:(root/'dialogue.json').write_bytes(pack(pool.map(dialog,range(3))))
    assert len(set(read(root/'dialogue.json')))==1 and len(read(root/'dialogue.json'))==3
    result=dict(program=meta[arm],dialogue=read(root/'dialogue.json'))
    for n in ('scaled','scale-actors','scale-scope','wide','retained','sellers'):
        k,t=check(n)
        result[k]=t
    (J/'contracts-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
