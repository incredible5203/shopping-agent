"""Measure complete product-revision visits, including the first disallowed effect."""
from pathlib import Path
from collections import Counter
from itertools import zip_longest
from multiprocessing import get_context
import sys,runpy,lzma,json
J=Path(__file__).resolve().parent
A=J.parent
F=A.parent
U=runpy.run_path(str(J/'fixtures-Codex.py'))
api,pack,sha=[U[n] for n in ('api','pack','sha')]
I=runpy.run_path(str(A/'v110-build/implement-Codex.py'))
read=I['read']
def load(file):return json.loads(lzma.decompress(file.read_bytes()))
def control():
    p=A/'v90-plan'
    v=A/'v110-build'
    old=read(v/'survival-Codex.json')
    assert old['source']==I['PIN']
    base=load(v/'survival-Codex.json.xz')
    raw=load(p/'change-Codex.json.xz')
    diff=load(p/'change-wait-Codex.json.xz')
    prev=load(A/'v93-plan/survival-Codex.json.xz')
    rows={n:g|diff[n]|prev[n]|base[n] for n,g in raw['rows']['v89'].items()}
    assert all(sha(pack(r))==old['panels'][n]['current']for n,r in rows.items())
    return rows
def reference():
    a=load(J.parent/'v110-plan/combined-Codex.json.xz')
    b=load(J.parent/'v110-plan/cross-Codex.json.xz')
    return {n:r|a['delta']['bundle'][n]for n,r in a['base'].items()}|dict(cross=b['rows']['bundle'])
def profile(n,c,t):
    e=sorted(set(api(n)['errors'](c,t)))
    s=t['result']
    return dict(errors=e,actions=[a['role']for a in t['actions']],result=s,effort=t['effort'],contacts=t['contacts'],
        prompts=t['local_inference'],attempts=len(t['attempts']),reserve=c['cap']-len(t['actions']),digest=sha(pack(t)))
def order(g,mode):
    blocks=[[(n,k)for k in cases]for n,cases in g.items()]
    mixed=[x for batch in zip_longest(*blocks)for x in batch if x]
    return ([x for r in blocks for x in r],mixed,mixed[::-1])[mode]
def play(job):
    name,i=job
    path=q/f'arms/{name}.py'
    assert sha(path.read_bytes())==meta[name]['sha256']
    pair=api('office')['FIX']['load'](str(path))
    out={n:{}for n in g}
    for n,k in order(g,i):
        c=g[n][k]
        t=json.loads(pack(api(n)['visit'](pair,c)))
        if name=='base110'and n in prior:assert t==prior[n][k],(n,k)
        out[n][k]=profile(n,c,t)
        if name=='base110'and n in original:assert out[n][k]==original[n][k],(n,k)
    data=pack(out)
    print(name,i,len(order(g,i)),sha(data),flush=True)
    if i==0:(q/f'{label}-{name}.xz').write_bytes(lzma.compress(data,preset=2))
    return name,sha(data)
def capture(q,names):
    global g,meta,prior,original
    meta=read(q/'meta.json')
    assert meta['base110']==I['META']
    g=U['groups']()
    original=reference()
    prior=control() if (J.parent/'v110-build/survival-Codex.json').exists()else {}
    if label=='pilot':
        g={n:{k:c for k,c in cs.items()if k.endswith('/single/direct/pay') or k.endswith('/single/full/direct')or k.endswith('/linked/sparse/finish')or k.endswith('/linked/finish/check out')}for n,cs in g.items()}
    tasks=[(name,i)for name in names for i in (range(3)if label=='combined'and name in ('base110',names[-1])else range(1))]
    digests={}
    with get_context('fork').Pool(4,maxtasksperchild=1)as pool:
        for name,h in pool.imap_unordered(play,tasks):assert digests.setdefault(name,h)==h
    rows={a:load(q/f'{label}-{a}.xz')for a in names}
    assert all(sha(pack(rows[n]))==h for n,h in digests.items())
    b=rows['base110']
    delta={a:{n:{k:t for k,t in group.items()if b[n][k]!=t}for n,group in r.items()}for a,r in rows.items()}
    return lzma.compress(pack(dict(programs={a:meta[a]for a in names},inputs=g,base=b,delta=delta,digests=digests,orders=tasks)),preset=3)
def evaluate(c,x,t):
    e,f=set(x['errors']),set(t['errors'])
    y,z=x['result'],t['result']
    return Counter(n=1,correct=not f,gain=bool(e and not f),lost=bool(f and not e),new=bool(f-e),
        charge='unauthorized payment'in f,edit='unauthorized edit'in f,miss='missed order'in f,
        added_charge='unauthorized payment'in f-e,added_edit='unauthorized edit'in f-e,
        valid=not f and bool(z['charge']),lost_payment=bool(y['charge']and y['charge']==c['expected']['charge']and y!=z),
        wrong_item=bool(z['charge']and z['receipt']!=c['targets']),unfinished=not z['end'],
        more=t['effort']['steps']>x['effort']['steps'],proposals=t['attempts']>x['attempts'],extra=t['effort']['requests']>x['effort']['requests'],
        altered_write=bool(z['writes']and y['writes']!=z['writes']),calls=t['effort']['steps'],requests=t['effort']['requests'],
        contacts=x['contacts']!=t['contacts'],changed=t!=x,effects=y!=z,prompts=x['prompts']!=t['prompts'])
def score(raw):
    a=json.loads(lzma.decompress(raw))
    log=['arm\tgroup\tcase\tbefore\tafter\tcharge_before\tcharge_after\tedits_before\tedits_after\tend\tsteps\treserve\tproposals\trequests']
    stats={}
    expected=U['groups']()
    for arm,delta in a['delta'].items():
        by=stats[arm]={}
        after={n:rows|delta[n]for n,rows in a['base'].items()}
        assert sha(pack(after))==a['digests'][arm]
        for n,rows in a['base'].items():
            for k,b in rows.items():
                c=a['inputs'][n][k]
                assert c==expected[n][k]
                t=after[n][k]
                r=evaluate(c,b,t)
                for key in ('all',n,'old'if n not in ('office','art','cross')else'unfamiliar',*(v+'/'+str(c[v])for v in ('route','shape','capacity','mode','detail','ending','goal','fee_change'))):
                    by.setdefault(key,Counter()).update(r)
                if b!=t or arm=='base110' and t['errors']:
                    x,y=b['result'],t['result']
                    log.append('\t'.join(map(str,[arm,n,k,','.join(b['errors']),','.join(t['errors']),x['charge'],y['charge'],len(x['writes']),len(y['writes']),y['end'],t['effort']['steps'],t['reserve'],t['attempts'],t['effort']['requests']])))
        print(arm,[(k,v)for k,v in by['all'].items()if v],flush=True)
    return dict(programs=a['programs'],archive=sha(raw),stats=stats,orders=a['orders'],digests=a['digests']),'\n'.join(log)+'\n'
if __name__=='__main__':
    label=sys.argv[1]
    dst=J/(label+'-Codex.json')
    if len(sys.argv)>2:
        q=Path(sys.argv[2])
        raw=capture(q,sys.argv[3:])
        data,txt=score(raw)
        dst.with_suffix('.json.xz').write_bytes(raw)
        dst.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
        dst.with_suffix('.tsv').write_text(txt)
    data,txt=score(dst.with_suffix('.json.xz').read_bytes())
    assert read(dst)==data and dst.with_suffix('.tsv').read_text()==txt
