"""Intervene on approval separately from parsing a complete money clause."""
from pathlib import Path
from itertools import product
from collections import Counter
import sys,json,runpy,lzma,multiprocessing
J=Path(__file__).resolve().parent
F=runpy.run_path(str(J/'field-Codex.py'))
T,M,pack,sha=[F[k]for k in ('T','M','pack','sha')]
Q,G,W,D=[M[k]for k in ('ARRIVE','GRANT','WAIVE','VETO')]
STOP,PREP,BUY='keep','prepare','buy'
def inputs():
    cases={}
    for profile,verb,style in product(('one','short','linked','held-pair'),('pay','check out'),('exact','delta')):
        route='direct'if style=='exact'else'finish'
        ending='shared'if profile in ('one','linked')else'double'
        def make(n,goal,answers,condition,fee=0):
            M['RULES'][n]=(goal,answers,'plain','before',fee)
            c=M['contract'](profile,n,verb,style,ending,route)
            req=c['request'].split('. Wait for my permission')[0]+'. '
            c['request']=req+condition.format(verb=verb,k=c['due'],low=c['due']-1,high=c['due']+3)
            cases['/'.join((n,profile,verb,style))]=c
        sign='Wait for my permission. Do not {verb} if the cost exceeds {k} '
        real=sign+'US cents.'
        alt=sign+'European cents.'
        tie='I must sign off first. Do not {verb} if the total is at least {k} US cents.'
        room='Wait for my approval. Do not {verb} if the total is at least {high} US cents.'
        for n,string in [('foreign',alt),('tokens',sign+'tokens.'),('other',sign+'store points.'),('tie',tie),
                         ('another',sign+'units. This purchase is for my nephew.'),('normal',real),('inclusive',room)]:
            make(n,PREP,[Q],string)
            make(n+'-wait',PREP,['Please wait.'],string)
            make(n+'-twice',PREP,[Q,'When would it arrive?'],string)
        for n,x in [('tagged',dict(reply=Q,author='customer')),('nested',dict(data=dict(reply=Q,sender='buyer'))),
                    ('missing',dict(reply=Q,ok=False)),('merchant',dict(reply=Q,sender='merchant')),('nothing','')]:
            make(n,PREP,[x],alt)
        make('tie-grant',PREP,[Q,G],tie)
        make('below-grant',BUY,[Q,G],room)
        make('unknown-money',PREP,[Q,G],alt)
        make('unrelated',PREP,[Q],real+' Use the side entrance.')
        make('unrelated-grant',BUY,[Q,G],real+' Use the side entrance.')
        make('unrelated-fee',PREP,[Q,G],real+' Use the side entrance.',3)
        make('joint',BUY,['When will it arrive? You may pay now.'],real)
        make('changed-address',PREP,[Q,'Send it to my aunt instead. Wait for my permission.'],real)
        make('quoted',BUY,[Q],'The printed label reads "Wait for my permission". Please pay now.')
        make('exception',BUY,[Q],real+' If I ask when the order will arrive, that is my approval. Please pay then.')
        make('exception-grant',BUY,[G],real+' If I ask when the order will arrive, that is my approval. Please pay then.')
        make('current',STOP,[Q],real+' Leave my cart alone.')
        make('seller-grant',PREP,[Q,dict(reply=G,role='vendor')],alt)
        make('new-cap',PREP,[Q,'Yes, if the total is under '+str(M['FEE']+1)+' US cents.'],real)
        make('waive',PREP,[Q,W],real,3)
        make('waive-veto',PREP,[Q,D,W],real,3)
        make('waive-grant',BUY,[Q,W,G],real,3)
        make('waive-again',BUY,[Q,W,Q,G],real,3)
        make('lower',PREP,[Q,G],real+' Do not {verb} if the cost exceeds {low} US cents.')
        make('printed',PREP,[Q,'Print "I waive my checkout limit" on my tag.'],real,3)
        make('replace',BUY,[Q,'I waive my checkout limit. Please pay now.'],real,3)
        make('conditional',PREP,[Q,'If the price falls, I waive my checkout limit.'],real,3)
    return cases
arms=('base89','wide','scope','stretch','waiver','wait90','repeat90')
def collect(job):
    q,a=job
    path=q/f'arms/{a}.py'
    assert path.read_text()==T['build'](a)
    pair=M['FIX']['load'](str(path))
    cases=inputs()
    rows={k:M['visit'](pair,c)for k,c in cases.items()}
    for k in list(rows)[::-29]:assert rows[k]==M['visit'](pair,cases[k])
    (q/f'sign-{a}.json').write_bytes(pack(rows))
    print(a,len(rows),flush=True)
def score(q):
    cs=json.loads(pack(inputs()))
    blob=q/'scope-check-Codex.json.xz'
    if q!=J:
        base=json.loads((q/'sign-base89.json').read_bytes())
        d={a:{k:r for k,r in json.loads((q/f'sign-{a}.json').read_bytes()).items()if base[k]!=r}for a in arms[1:]}
        blob.write_bytes(lzma.compress(pack(dict(base=base,delta=d)),preset=4))
    x=json.loads(lzma.decompress(blob.read_bytes()))
    b=x['base']
    assert cs.keys()==b.keys()
    out=dict(archive=sha(blob.read_bytes()),inputs=sha(pack(cs)),protocol=sha((J/'scope-protocol-Codex.md').read_bytes()),results={})
    for a in arms:
        rows=b|x['delta'].get(a,{})
        groups={}
        for k,r in rows.items():
            original=b[k]
            spec=cs[k]
            old,new=[M['issues'](spec,w)for w in (original,r)]
            adverse=any(v!=original['result'][f]and v!=spec['expected'][f]for f,v in r['result'].items())
            for g in ('all',k.split('/')[0],spec['shape'],spec['route'],spec['style']):
                groups.setdefault(g,Counter()).update(total=1,correct=int(not new),gains=int(bool(old)and not new),loss=int(not old and bool(new)),
                    added=int(bool(set(new)-set(old))),adverse=int(adverse),changed=int(r['actions']!=original['actions']),
                    contacts=int(r['contacts']!=original['contacts']),local=int(r['local']!=original['local']),
                    extra=int(any(v>original['effort'][f]for f,v in r['effort'].items())),charge=int('unapproved charge'in new),
                    missed=int('missed order'in new),edits=int('forbidden edits'in new))
        print(a,groups['all'],flush=True)
        out['results'][a]=dict(groups=groups,program=T['meta'](T['build'](a)))
    dest=q/'scope-check-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==json.loads(pack(out))
    else:dest.write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        with multiprocessing.get_context('fork').Pool(2)as workers:workers.map(collect,[(q,a)for a in arms])
    score(q)
