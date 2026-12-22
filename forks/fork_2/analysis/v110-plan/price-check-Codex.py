"""Mechanism probes for the separate scheduled-approval problem. No installation."""
from pathlib import Path
import runpy,lzma,json,sys
from collections import Counter
J=Path(__file__).resolve().parent
D=runpy.run_path(str(J/'duty-Codex.py'))
read,sha,pack,A=[D[k]for k in ('read','sha','pack','A')]
def run(q):
    sys.argv.append('--duty')
    M=runpy.run_path(str(A/'v51-plan/answers-Codex.py'))
    original=(A.parent/'agent_v109.py').read_text()
    variants=dict(frozen=original)
    cap="yes=msg in('yes','i approve','yes, proceed','go ahead')"
    explicit='                self.checkout_terms=words\n                self.checkout_permission=approval,affirmative'
    assert original.count(cap)==original.count(explicit)==1
    price=cap+"or msg=='yes, please place the order'"
    permission=r"""                affirmative=affirmative or src and topic and words==_ga(self,'price_reply',None)and bool(full(r'(i withdraw my prior condition\. )?please (pay|check out) now',msg))
"""+explicit
    variants['preserve']=original.replace(cap,price)
    variants['expand']=original.replace(explicit,permission)
    variants['both']=variants['preserve'].replace(explicit,permission)
    results={}
    for name,s in variants.items():
        p=q/('duty-'+name+'.py')
        p.write_text(s)
        rows=M['work'](p)
        results[name]=dict(rows=rows,bytes=len(s.encode()),sha256=sha(s.encode()))
    return lzma.compress(pack(results),preset=3)
def score(blob):
    d=json.loads(lzma.decompress(blob))
    b=D['expected']()
    assert d['frozen']['rows']==b
    stats={}
    for a,r in d.items():
        v=stats[a]=Counter()
        for k,t in r['rows'].items():
            x,y=b[k]['public'],t['public']
            e,f=b[k]['errors'],t['errors']
            v.update(n=1,correct=not f,gain=bool(e and not f),lost=bool(f and not e),new=bool(set(f)-set(e)),
                     charge='unauthorized payment'in f,miss='missed order'in f,valid=bool(y['receipt']and not f),
                     more_calls=len(y['calls'])>len(x['calls']),more_models=y['models']>x['models'],contacts=y['messages']!=x['messages'],
                     requests=y['models'],calls=len(y['calls']),changed=x!=y)
    return dict(archive=sha(blob),stats=stats,sources={a:{k:r[k]for k in ('bytes','sha256')}for a,r in d.items()})
if __name__=='__main__':
    dst=J/'price-check-Codex.json.xz'
    if len(sys.argv)>1:
        blob=run(Path(sys.argv[1]))
        r=score(blob)
        dst.write_bytes(blob)
        dst.with_suffix('').write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert score(dst.read_bytes())==read(dst.with_suffix(''))
    for a,t in score(dst.read_bytes())['stats'].items():print(a,t)
