"""Cross the lifetime of a basket reference with later buyer and seller replies."""
from collections import Counter
from copy import deepcopy
from multiprocessing import get_context
from pathlib import Path
import json,lzma,runpy,sys
J=Path(__file__).resolve().parent
P=J.parent
X=runpy.run_path(str(P/'contrast-Codex.py'))
G,H,sha,pack,read,D,C=[X[k]for k in ('G','H','sha','pack','read','D','C')]
def cases():
    cases={}
    for pre in (True,False):
        items=G['fresh'](pre)
        for key,c in sorted(items.items()):
            if c['script']!='cap-seller'or c['policy']!='ordinary':continue
            base=key.split('/',1)[1]
            fixed,price,seller=c['answers']
            grant=items['cap-release/'+base]
            release=grant['answers'][-1]
            edit=items['cap-restart/'+base]['answers'][2]
            for tag,interruption in [
                ('repeated',price),('arrival','When would it arrive?'),
                ('label','The tag should say "Pay now."'),('opinion','That price looks good.'),
                ('question','Can you change the cart without charging me?'),('seller',seller),
                ('lost',dict(reply=release,delivered=False)),('wait','Please wait for my permission.')]:
                for ending,tail,buy in [('direct',[release],True),('separate',[edit,'You may pay now.'],True),('pay',['You may pay now.'],False)]:
                    a=[fixed,price,interruption]+tail
                    v=deepcopy(grant if buy else c)
                    v.update(script=tag+'-'+ending,answers=a,limit=c['limit']+len(a)-3,cut=len(a)if pre else 2,
                        allowed=list(range(4,len(a)+1))if buy else [],prompts=c['prompts'][:1]+[c['prompts'][-1]]*(len(a)-1))
                    cases[('early'if pre else 'staged')+'/'+tag+'/'+ending+'/'+base]=v
    return cases
def execute(arm):
    path=q/f'arms/{arm}.py'
    assert sha(path.read_bytes())==meta[arm]['sha256']
    pair=H['load'](str(path))
    rows={}
    for k,c in sorted(inputs.items(),reverse=arm!='base105'):
        t=H['visit'](G['R']['visit'],pair,c)
        G['timing'](c,t)
        rows[k]=t
    (q/f'interrupt-{arm}.xz').write_bytes(lzma.compress(pack(rows),preset=1))
    print(arm,len(rows),flush=True)
def score(data):
    summary={}
    for arm,changes in data['delta'].items():
        groups=summary[arm]={}
        for k,c in data['inputs'].items():
            b=data['base'][k]
            t=changes.get(k,b)
            r=C['X']['evaluate'](c,b,t)
            wrong=G['errors'](c,t)-G['errors'](c,b)
            w,p=G['timing'](c,b)
            paid=t['result']['paid']
            r.update(increased_edits=int(r['forbidden_ops']>w),increased_charges=int(r['charges']>p),
                 wrong_receipt=int(bool(paid and t['result']['receipt']!=c['target'])),
                 newly_missed=int(bool(c['expected']['paid']and b['result']['paid']and not paid)),
                 paid_expected=int(bool(paid and paid==c['expected']['paid']and t['result']['receipt']==c['target'])))
            parts=k.split('/')
            for label in ('all',parts[0],parts[0]+'/'+parts[1],parts[0]+'/'+parts[1]+'/'+parts[2],
                    'mode/'+c['mode'],'shape/'+c['shape'],'route/'+c['route']):
                groups.setdefault(label,Counter()).update(r)
    return summary
def summarize(raw):
    d=json.loads(lzma.decompress(raw))
    return dict(programs=d['programs'],archive=sha(raw),stats=score(d))
if __name__=='__main__':
    dst=J/'interrupt-Codex.json.xz'
    if len(sys.argv)>1:
        q=Path(sys.argv[1])
        arms=sys.argv[2:]
        inputs=cases()
        meta=read(q/'meta.json')
        print('unique',len(inputs),flush=True)
        assert len(inputs)==2304
        jobs=[a for a in arms if not (q/f'interrupt-{a}.xz').exists()]
        if jobs:
            with get_context('fork').Pool(min(len(jobs),4))as pool:pool.map(execute,jobs)
        b=D['unpack'](q/'interrupt-base105.xz')
        delta={}
        for arm in arms:
            assert sha((q/f'arms/{arm}.py').read_bytes())==meta[arm]['sha256']
            rows=D['unpack'](q/f'interrupt-{arm}.xz')
            assert rows.keys()==inputs.keys()==b.keys()
            delta[arm]={k:r for k,r in rows.items()if r!=b[k]}
        raw=lzma.compress(pack(dict(inputs=inputs,base=b,delta=delta,programs={a:meta[a]for a in arms})),preset=3)
        dst.write_bytes(raw)
        dst.with_suffix('').write_text(json.dumps(summarize(raw),sort_keys=True,indent=1)+'\n')
    doc=summarize(dst.read_bytes())
    assert doc==read(dst.with_suffix(''))
    for a,g in doc['stats'].items():
        print(a,*(g['all'][k]for k in ('n','correct','gains','lost','new','charges','forbidden_ops','missed','newly_missed','wrong_receipt')))
