"""Paired physical effects, actual buyer replies and costs in two stores. No policy modifications."""
from pathlib import Path
import runpy,lzma,sys,json
from itertools import zip_longest
from collections import Counter
J=Path(__file__).resolve().parent
E=runpy.run_path(str(J/'fixtures-Codex.py'))
pack,sha=E['pack'],E['sha']
def raw(p):return json.loads(lzma.decompress(p.read_bytes()))
def cases():
    return E['groups']()
def save(out,name,content,summary):
    b=lzma.compress(pack(content),preset=3)
    (out/(name+'-Codex.json.xz')).write_bytes(b)
    (out/(name+'-Codex.json')).write_text(json.dumps(dict(summary,archive=sha(b)),sort_keys=True,indent=1)+'\n')
def observations(q,arm,shops,reverse=False):
    path=q/f'arms/{arm}.py'
    meta=json.loads((q/'meta.json').read_bytes())[arm]
    assert sha(path.read_bytes())==meta['sha256']
    pair=shops['foil'][0]['FIX']['load'](str(path))
    order=[[(n,k)for k in values]for n,(_,values)in shops.items()]
    order=[v for sub in zip_longest(*order)for v in sub if v]
    if reverse:order=order[::-1]
    result={}
    for n,key in order:
        api,deck=shops[n]
        c=deck[key]
        v=json.loads(pack(api['visit'](pair,c)))
        err=sorted(set(api['errors'](c,v)))
        result[n+'/'+key]=dict(errors=err,visit=v)
    return result
def score(shops,b,t):
    by={}
    for key,x in b.items():
        n,script=key.split('/',1)
        c=shops[n][1][script]
        y=t[key]
        e,f=set(x['errors']),set(y['errors'])
        a,r=x['visit'],y['visit']
        h,j=a['effort'],r['effort']
        z=Counter(n=1,correct=int(not f),charged=int('unauthorized payment'in f),miss=int('missed order'in f),
            edits=int('unauthorized edit'in f),lost=int(not e and bool(f)),gain=int(bool(e)and not f),
            new_error=int(bool(f-e)),new_charge=int('unauthorized payment'in f-e),new_edit=int('unauthorized edit'in f-e),
            changed=int(x!=y),outcome=int(a['result']!=r['result']),unfinished=int(not r['result']['end']),
            altered_contacts=int(a['contacts']!=r['contacts']),altered_model=int(a['local_inference']!=r['local_inference']),
            extra_step=int(j['steps']>h['steps']),extra_read=int(j['reads']>h['reads']),
            extra_edit=int(j['edits']>h['edits']),over=int(j['steps']>c['cap']),
            higher_cost=int(j['cost']>h['cost']),steps=j['steps'],requests=j['requests'])
        for name in ('all',n,n+'/'+script.split('/')[0],*[n+'/'+k+'/'+str(c[k])for k in ('shape','detail','route','capacity','ending','mode','goal','fee_change')]):
            by.setdefault(name,Counter()).update(z)
    return by
def run(q,out,arm,reverse=False):
    shops=cases()
    inputs={n:g for n,(_,g)in shops.items()}
    meta=json.loads((q/'meta.json').read_bytes())[arm]
    t=observations(q,arm,shops,reverse)
    if arm=='base':
        a=raw(J.parent/'v114-plan/engraving-Codex.json.xz')
        assert inputs['foil']==a['inputs']
        assert all(t['foil/'+k]==v['selected']for k,v in a['rows'].items())
        b=t
    else:
        original=raw(out/'base-panels-Codex.json.xz')
        assert inputs==original['inputs']
        b=original['rows']
    by=score(shops,b,t)
    if reverse:
        assert t==b|raw(out/(arm+'-panels-Codex.json.xz'))['rows']
        print('reverse',arm,sha(pack(t)),flush=True)
        return
    body=dict(inputs=inputs,rows=b)if arm=='base'else dict(rows={k:v for k,v in t.items()if b[k]!=v})
    save(out,arm+'-panels',body,dict(program=meta,by=by,digest=sha(pack(t))))
    print(arm,by['all'],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],'--reverse'in sys.argv)
