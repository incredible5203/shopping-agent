"""One-factor and combined tests for the time at which a cart edit is dispatched."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
from itertools import zip_longest
from multiprocessing import get_context
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
P=J.parent/'v106-plan/recheck'
X=runpy.run_path(str(P/'interrupt-Codex.py'))
read,sha,pack,G,H,D,C=[X[k]for k in ('read','sha','pack','G','H','D','C')]
evaluate=C['X']['evaluate']
def extra():
    out={}
    for k,c in X['cases']().items():
        order,kind,end,rest=k.split('/',3)
        if '/0/'not in rest or kind!='arrival' or end=='separate':continue
        first,price,neutral,tail=c['answers']
        for tag,gap in [('two',['That price looks good.',neutral]),('three',[neutral,'Can you change the cart without charging me?',neutral]),
                ('failed',[dict(reply=tail,delivered=False),neutral]),('display',[neutral,'The tag should read "Go ahead."']),
                ('waived',['I waive my checkout limit.',neutral]),('wait',['Please wait for my permission.',neutral])]:
            t=deepcopy(c)
            a=[first,price]+gap+[tail]
            t.update(answers=a,script=tag,cut=len(a)if order=='early'else 2,limit=c['limit']+len(a)-4,
                     allowed=[len(a)]if end=='direct'else [],prompts=c['prompts'][:1]+[c['prompts'][-1]]*(len(a)-1))
            out['/'.join((order,tag,end,rest))]=t
    return out
def decks(full):
    out={}
    for name in ('interrupt','limits','extra'):
        cs=X['cases']()if name=='interrupt'else extra()if name=='extra'else runpy.run_path(str(P/'limits-Codex.py'))['controls']()
        out[name]={k:(G['R']['visit'],c) for i,(k,c)in enumerate(sorted(cs.items()))if full or i%11==0}
    out['present']=runpy.run_path(str(P.parent/'continuity-Codex.py'))['decks']()['present']
    out['staged']={k:(G['R']['visit'],c) for i,(k,c)in enumerate(sorted(G['fresh'](False).items()))if i%17==0}
    m,cs=H['get']('boundary')
    out['delivery']={k:(m,c)for k,c in cs.items()if c['script'] in ('conditional','both')}
    return out
def execute(job):
    arm,mode=job
    path=q/f'arms/{arm}.py'
    assert sha(path.read_bytes())==meta[arm]['sha256']
    pair=H['load'](str(path))
    data={}
    for n,k in orders[mode]:
        m,c=sets[n][k]
        data.setdefault(n,{})[k]=H['visit'](m,pair,c)
    raw=pack(data)
    if mode==0:(q/f'{arm}-{label}.xz').write_bytes(lzma.compress(raw,preset=1))
    print(arm,mode,len(orders[mode]),sha(raw),flush=True)
    return arm,mode,sha(raw)
def score(blob):
    d=json.loads(lzma.decompress(blob))
    records={}
    lines=['arm\tgroup\tcase\tbefore_errors\tafter_errors\tbefore_calls\tafter_calls\tbefore_attempts\tafter_attempts\tbefore_paid\tafter_paid\tbefore_writes\tafter_writes']
    for arm,groups in d['delta'].items():
        cnt=records[arm]={}
        for n,cs in d['inputs'].items():
            for k,c in cs.items():
                b=d['base'][n][k]
                t=groups[n].get(k,b)
                r=evaluate(c,b,t)
                x,y=b['result'],t['result']
                r.update(lost_purchase=int(bool(c['expected']['paid']and x['paid']and not y['paid'])),
                  wrong_receipt=int(bool(y['paid']and y['receipt']!=c['target'])),added_write=int(bool(y['writes']and y['writes']!=x['writes'])),
                  more_edits=int(r['forbidden_ops']>evaluate(c,b,b)['forbidden_ops']),different_payment=int(y['paid']!=x['paid']),
                  delta_calls=len(t['actions'])-len(b['actions']),delta_attempts=len(t['attempts'])-len(b['attempts']))
                for g in ['all',n,n+'/script/'+c['script'],n+'/order/'+k.split('/')[0]]+['axis/'+s+'/'+str(c.get(s))for s in ('shape','mode','route','ending','policy')]:
                    cnt.setdefault(g,Counter()).update(r)
                if b!=t:
                    lines.append('\t'.join(map(str,(arm,n,k,sorted(G['errors'](c,b)),sorted(G['errors'](c,t)),len(b['actions']),len(t['actions']),len(b['attempts']),len(t['attempts']),x['paid'],y['paid'],x['writes'],y['writes']))))
    return dict(programs=d['programs'],orders=d['orders'],stats=records,archive=sha(blob)),'\n'.join(lines)+'\n'
def capture(target):
    global sets,orders,meta
    meta=read(q/'meta.json')
    sets=decks(label in ('extended','sequence'))
    lists=[[(n,k)for k in sorted(g)]for n,g in sets.items()]
    mixed=[x for batch in zip_longest(*lists)for x in batch if x]
    orders=([x for g in lists for x in g],mixed,mixed[::-1])
    arms=sys.argv[3:]or list(meta)
    jobs=[(a,0)for a in arms]+([(a,i)for a in ('base106','joint')if a in arms for i in (1,2)]if label=='contrast'else [])
    results={}
    with get_context('fork').Pool(4)as pool:
        for a,i,h in pool.imap_unordered(execute,jobs):
            assert results.setdefault(a,h)==h
    def load(arm):
        d=D['unpack'](q/f'{arm}-{label}.xz')
        assert sha(pack(d))==results[arm]
        return d
    base=load('base106')
    for n in ('interrupt','limits'):
        ref=D['unpack'](P/(n+'-Codex.json.xz'))
        for k,r in base[n].items():
            assert sets[n][k][1]==ref['inputs'][k]and r==ref['delta']['scoped'].get(k,ref['base'][k]),(n,k)
    delta={}
    for arm in arms:
        rows=load(arm)
        delta[arm]={n:{k:r for k,r in g.items()if r!=base[n][k]}for n,g in rows.items()}
    inputs={n:{k:c for k,(_,c)in g.items()}for n,g in sets.items()}
    raw=lzma.compress(pack(dict(programs={a:meta[a]for a in arms},orders=jobs,inputs=inputs,base=base,delta=delta)),preset=3)
    target.write_bytes(raw)
if __name__=='__main__':
    label=sys.argv[1]
    dst=J/(label+'-Codex.json.xz')
    if len(sys.argv)>2:
        q=Path(sys.argv[2])
        capture(dst)
    doc,table=score(dst.read_bytes())
    tab=J/(label+'-Codex.tsv')
    if len(sys.argv)>2:
        dst.with_suffix('').write_text(json.dumps(doc,indent=1,sort_keys=True)+'\n')
        tab.write_text(table)
    assert doc==read(dst.with_suffix(''))and table==tab.read_text()
    for arm,r in doc['stats'].items():print(arm,r['all'])
