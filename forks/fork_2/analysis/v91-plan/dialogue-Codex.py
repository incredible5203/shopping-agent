"""Measure each sign-off rule and their combinations against unchanged buyer goals."""
from multiprocessing import get_context
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
D=J.parent/'v90-plan'
B=J.parent/'v90-build'
H=runpy.run_path(str(B/'bench-Codex.py'))
G=runpy.run_path(str(D/'scope-check-Codex.py'))
M=G['M']
sha,pack=H['sha'],H['pack']
def unpack(f):return json.loads(lzma.decompress(f.read_bytes()))
def cases(n):
    if n=='studio':return H,H['cases']()
    if n=='scope':return M,G['inputs']()
    if n=='field':
        field=runpy.run_path(str(D/'field-Codex.py'))['M']
        return field,field['contracts']()
    assert n=='new'
    table={}
    q='When would it arrive?'
    a='Please pay now.'
    w='I waive my checkout limit.'
    for k,c in G['inputs']().items():
        if not k.startswith('tie/'):continue
        due=c['due']
        prefix=c['request'].split('I must sign off')[0]+'I must sign off first. Do not '+k.split('/')[2]+' if the total '
        def add(name,pay,replies,amount=due,unit='US cents',op='is at least',inc=0,suffix=''):
            req=prefix+f'{op} {amount} {unit}.'+suffix
            dst=dict(c,request=req,script=name,answers=replies,prompts=[M['Q']]+[M['AGAIN']]*(len(replies)-1),
                     goal='buy'if pay else'prepare',fee=inc,limit=c['limit']+len(replies)-1+2*bool(inc))
            e=c['expected'].copy()
            e.update(end='buy'if pay else'refuse',receipt=c['target']if pay else{},paid=(due+inc)*int(pay))
            dst['expected']=e
            table[name+'/'+k.split('/',1)[1]]=dst
        add('exact',False,[q,a])
        add('greater',True,[q,a],due+1)
        add('lower',False,[q,a],due-1)
        add('changed',False,[q,a],due+2,inc=3)
        add('twice',False,[q,'Please wait.'])
        add('later',False,[q,'When will my order arrive?',a])
        add('later-ok',True,[q,q,a],due+4)
        add('looser',False,[q,f'Yes, if the total is at most {due+25} US cents.'])
        add('waived',True,[q,w,a],inc=3)
        add('waived-twice',False,[q,w,w])
        add('waived-twice-grant',True,[q,w,w,a],inc=3)
        add('real-waiver',True,[q,w+' '+a],inc=3)
        add('same-words',False,[q,'Print "I waive my checkout limit" on my label.',a])
        add('seller',False,[q,dict(reply=w,sender='seller'),a])
        add('failed',False,[q,dict(reply=w,sent=False),a])
        add('unknown',False,[q,a],due+100,'reward units')
        add('unknown-repeat',False,[q,q,a],due+100,'reward units')
        add('unknown-release',True,[q,w,a],due-10,'reward units')
        add('unknown-combined',True,[q,w+' '+a],due-10,'reward units')
        add('unknown-revised',True,[q,'I withdraw my prior condition. Yes, if the total is at most '+str(due)+' US cents.'],due-10,'reward units')
        add('unknown-merchant',False,[q,dict(reply=w,author='merchant'),a],due-10,'reward units')
        add('plain-repeat',False,[q,q],op='exceeds')
        add('delivered',False,[dict(reply=dict(reply=q,role='buyer'))])
        add('delivered-grant',True,[dict(data=dict(reply=q,author='buyer')),a],due+10)
        add('nested-unknown',False,[dict(data=dict(reply=q,sender='buyer'))],due-1,'shop credits')
        add('nested-after',False,[dict(data=dict(reply=q,sender='buyer')),a])
        add('empty',False,[dict(data=dict(reply=q,sender='buyer',sent=False))])
        add('reported',False,[q,'The shop said "I waive my checkout limit".'])
        add('separate',True,[q,a],due+25,suffix=' Please deliver at the front desk.')
        add('exception',True,[q],due+10,suffix=' If I ask when the order will arrive, that is my approval. Please pay then.')
    return M,table
def control(n):
    if n=='studio':return unpack(B/'bench-Codex.json.xz')['rows']['v90']
    if n=='scope':
        d=unpack(D/'scope-check-Codex.json.xz')
        return d['base']|d['delta']['wait90']
    if n=='field':return runpy.run_path(str(D/'field-Codex.py'))['control']()[0]|unpack(D/'field-Codex.json.xz')['wait90']
def execute(args):
    n,arm,q=args
    m,cs=cases(n)
    path=q/f'arms/{arm}.py'
    assert path.read_text()==T['build'](arm)
    pair=(m['FIX'] if n!='studio' else H['H']['FIX'])['load'](str(path))
    data={}
    for k,c in cs.items():data[k]=m['visit'](pair,c)
    for k in list(cs)[::-67]:assert data[k]==m['visit'](pair,cs[k])
    (q/f'{n}-{arm}.json').write_bytes(pack(data))
    print(n,arm,len(data),flush=True)
def score(q,n):
    m,cs=cases(n)
    stem='dialogue-'+n+'-Codex.json'
    blob=q/(stem+'.xz')
    prev=control(n)
    if q!=J:
        base=json.loads((q/f'{n}-base90.json').read_bytes())
        if prev is not None:assert prev==base,n
        delta={}
        for arm in panels[n]:
            rows=json.loads((q/f'{n}-{arm}.json').read_bytes())
            assert rows.keys()==base.keys()
            delta[arm]={k:r for k,r in rows.items()if r!=base[k]}
        blob.write_bytes(lzma.compress(pack(dict(delta=delta,base=base if prev is None else None)),preset=4))
    data=unpack(blob)
    b=prev or data['base']
    assert cs.keys()==b.keys()
    info=dict(archive=sha(blob.read_bytes()),inputs=sha(pack(cs)),baseline=sha(pack(b)),rules=sha((J/'dialogue-policy-Codex.md').read_bytes()),results={})
    for arm in panels[n]:
        rows=b|data['delta'][arm]
        groups={}
        for k,r in rows.items():
            first=b[k]
            spec=cs[k]
            issues=m['H']['issues']if n=='studio'else m['issues']
            x,y=[issues(spec,z)for z in (first,r)]
            for tag in ('all',k.split('/')[0],spec['shape'],spec['route']):
                groups.setdefault(tag,Counter()).update(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),
                    new=int(bool(set(y)-set(x))),changed=int(r!=first),actions=int(first['actions']!=r['actions']),
                    adverse=int(any(v!=first['result'][f]and v!=spec['expected'][f]for f,v in r['result'].items())),
                    contacts=int(first['contacts']!=r['contacts']),local=int(first['local']!=r['local']),
                    extra=int(any(v>first['effort'][f]for f,v in r['effort'].items())),
                    charges=int(bool({'prohibited charge','unapproved charge'}&set(y))),missed=int('missed order'in y))
        info['results'][arm]=dict(groups=groups,program=T['meta'](T['build'](arm)),digest=sha(pack(rows)))
        print(n,arm,groups['all'],flush=True)
    file=q/stem
    if q==J:assert json.loads(file.read_bytes())==info
    else:file.write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
main='base90 slim bound again waiver nested joined91 sender91 unknown91'.split()
panels=dict(studio=main,field=main,scope=T['names'],new=T['names'])
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    for n in sys.argv[2:]:
        if q!=J:
            with get_context('fork').Pool(3,maxtasksperchild=1)as pool:pool.map(execute,[(n,a,q)for a in panels[n]],chunksize=1)
        score(q,n)
