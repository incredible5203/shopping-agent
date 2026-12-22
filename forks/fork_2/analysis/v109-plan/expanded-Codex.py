"""Cross quantity spellings with the original contracts, independent of the selected parser."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
from multiprocessing import get_context
J=Path(__file__).resolve().parent
A=J.parent
R=runpy.run_path(str(A/'v87-build/pressroom-Codex.py'))
pack,sha=R['pack'],R['sha']
def cases():
    out={}
    original=R['SHAPES']['linked']
    try:
        items=list(enumerate('five six seven eight nine ten eleven'.split(),5))
        if wide:
            items=list(enumerate('six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split(),6))
            items.extend(zip(range(30,101,10),'thirty forty fifty sixty seventy eighty ninety hundred'.split()))
            stock=R['STOCK']
            i=R['DIE']
            stock[i]=(*stock[i][:2],11,stock[i][3])
        for i,w in items:
            for form,num in (('word',w),('digit',str(i))):
                R['SHAPES']['linked']=(f'one ticket embosser and {num} relief dies',[1,i])
                for tag in R['SCRIPTS']:
                    for route,mode,ending,detail,capacity in [('direct','set','split','sparse','tight'),('finish','delta','singletool','full','room')]:
                        k=f'{form}/{i}/{tag}/{route}'
                        c=R['contract']('linked',detail,capacity,tag,route,mode,ending)
                        out[k]=c
    finally:R['SHAPES']['linked']=original
    return out
def run(a):
    p=q/f'arms/{a}.py'
    assert sha(p.read_bytes())==meta[a]['sha256']
    pair=R['FIX']['load'](str(p))
    r={}
    for k,c in deck.items():
        t=R['visit'](pair,c)
        r[k]=dict(errors=sorted(R['errors'](c,t)),contacts=t['contacts'],result=t['result'],actions=[v['role']for v in t['actions']],effort=t['effort'])
    print(a,len(r),flush=True)
    return a,r
def summarize(raw):
    t=json.loads(lzma.decompress(raw))
    result={}
    b=t['rows']['base108']
    assert t['rows']['ready']==b
    x=t['rows']['scale' if wide else 'complete']
    assert t['rows']['words' if wide else 'numbers']==x
    diff=[]
    for k,r in b.items():
        form,n,script,route=k.split('/')
        y=x[k]
        e,f=set(r['errors']),set(y['errors'])
        if r!=y:diff.append([k,sorted(e),sorted(f),r['actions'],y['actions']])
        for name in ('all',form,form+'/'+n,'script/'+script,route):
            result.setdefault(name,Counter()).update(n=1,correct=not e,after=not f,gain=bool(e and not f),lost=bool(f and not e),new=bool(f-e),
                charges='unauthorized payment'in e,remaining_charges='unauthorized payment'in f,edits='unauthorized edit'in e,remaining_edits='unauthorized edit'in f,
                more=len(y['actions'])>len(r['actions']),effort=y['effort']['requests']>r['effort']['requests'],contacts=r['contacts']!=y['contacts'],changed=r!=y)
    return dict(archive=sha(raw),groups=result,programs=t['programs']),'\n'.join(['case\tbefore\tafter\tprior_calls\ttrial_calls']+['\t'.join(map(str,row))for row in diff])+'\n'
if __name__=='__main__':
    wide='--wide'in sys.argv
    dst=J/('wide-Codex.json'if wide else'expanded-Codex.json')
    if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
        q=Path(sys.argv[1])
        meta=json.loads((q/'meta.json').read_bytes())
        deck=cases()
        with get_context('fork').Pool(3)as pool:rows=dict(pool.imap_unordered(run,['base108','ready','words','scale']if wide else ['base108','ready','numbers','complete']))
        raw=lzma.compress(pack(dict(inputs=deck,rows=rows,programs={a:meta[a]for a in rows})),preset=3)
        info,table=summarize(raw)
        dst.with_suffix('.json.xz').write_bytes(raw)
        dst.write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
        dst.with_suffix('.tsv').write_text(table)
    info,table=summarize(dst.with_suffix('.json.xz').read_bytes())
    assert info==json.loads(dst.read_bytes())and table==dst.with_suffix('.tsv').read_text()
    print(info['groups']['all'])
