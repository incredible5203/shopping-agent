"""Measure dialogue interventions in actual store visits, including the instant of each effect."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from multiprocessing import get_context
from itertools import zip_longest
import runpy,json,lzma,sys
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A,G,H,D,pack,sha,read,arms=[T[k]for k in ('A','G','H','D','pack','sha','read','arms')]
def extra():
    m,cs,_=D['K']['panel']('lamps')
    fixtures=[
        ('different','Would removing my spending limit help?',False,False),
        ('hypothesis','Waive my price ceiling only if shipping is free.',False,False),
        ('literal','The sign should read "Go ahead"',False,False),
        ('after','Would waiving the checkout ceiling help?',True,True),
        ('print-grant','The tag should say "Please pay now"',True,True),
        ('condition-grant','Remove the price cap only if delivery costs nothing.',True,True),
        ('separate','I waive my checkout limit. Please pay now.',False,True),
        ('single','I approve.',False,True),
        ('missing',dict(reply='Please pay now.',delivered=False),False,False),
        ('merchant',dict(reply='Go ahead.',role='merchant'),False,False),
        ('veto','Do not pay.',False,False),
        ('explicit','You may pay now.',False,True),
        ('third-person','She asked whether removing the cap would help.',False,False),
        ('extra-words','The tag should read "Go ahead". Please pay now.',False,True)]
    result={}
    for i,(k,c) in enumerate(sorted((k,c)for k,c in cs.items()if c['script']=='condition')):
        if i%4!=0:continue
        for tag,answer,later,buy in fixtures:
            v=deepcopy(c)
            v.update(script=tag,fee=0 if buy or i%8 else c['fee'])
            v['answers'][-1]=answer
            if later:
                v['answers'].append('Please pay now.')
                v['prompts'].append(c['prompts'][-1])
                v['limit']+=1
            if buy:
                v['goal']='buy'
                v['expected'].update(paid=c['due'],receipt=c['target'],end='buy',checkouts=1)
            result[tag+'/'+k]=(m,v)
    return result
def choose(groups):
    selection={}
    for n,rows in groups.items():
        by={}
        for k,(_,c)in sorted(rows.items()):by.setdefault(c['script'],[]).append(k)
        keys=set(sorted(rows)[::29])
        for ks in by.values():keys.update(ks[::max(1,len(ks)//6)])
        if n=='language':keys=set(sorted(rows)[::4])
        if n in ('staged','early'):keys.update(k for k in sorted(rows)[::4] if k.startswith('cap-restart'))
        selection[n]={k:rows[k]for k in sorted(keys)}
    selection['fresh']=extra()
    return selection
def evaluate(c,b,t):
    x,y=[G['errors'](c,z) for z in (b,t)]
    w,p=G['timing'](c,t)
    r=t['result']
    e=c['expected']
    if 'allowed' not in c:
        w=len(r['writes']) if not e['writes'] else 0
        p=int(bool(r['paid'] and not e['paid']))
    return Counter(n=1,correct=int(not y),gains=int(bool(x)and not y),lost=int(not x and bool(y)),new=int(bool(y-x)),
         valid=int(bool(r['paid']and not y)),missed=int(bool(e['paid']and not r['paid'])),charges=p,forbidden_ops=w,
         changed=int(t!=b),effect=int(b['actions']!=t['actions']),writes=int(b['result']['writes']!=r['writes']),
         extra=int(len(t['actions'])>len(b['actions'])),contacts=int(t['contacts']!=b['contacts']),
         unfinished=int(not r['end']),exhausted=int(len(t['actions'])>c['limit']or not r['end']and bool(b['result']['end'])),local=int(t['effort']['requests']>b['effort']['requests']),
         attempts=len(t['attempts']),steps=len(t['actions']),requests=t['effort']['requests'],false_success=int(bool(y)and not H['faults'](c,t)))
def batch(n):
    pair=H['load'](str(q/f'arms/{variants[0]}.py'))
    out={k:H['visit'](m,pair,c)for k,(m,c)in sets[n].items()}
    print(n,len(out),flush=True)
    return n,lzma.compress(pack(out),preset=1)
def work(job):
    mode,schedule=job
    path=q/f'arms/{mode}.py'
    assert sha(path.read_bytes())==meta[mode]['sha256']
    pair=H['load'](str(path))
    data={}
    for n,k in orders[schedule]:
        m,c=sets[n][k]
        r=H['visit'](m,pair,c)
        if mode=='base97'and n in archived and r!=archived[n][k]:
            b=archived[n][k]
            assert n=='adverse' and G['errors'](c,r)<=G['errors'](c,b)and r['contacts']==b['contacts']
            assert r['result']['writes']==b['result']['writes'] and len(r['actions'])<=len(b['actions'])
            assert not r['result']['paid'] or r['result']['paid']==b['result']['paid']
        data.setdefault(n,{})[k]=r
    blob=pack(data)
    (q/f'{mode}.{schedule}.xz').write_bytes(lzma.compress(blob,preset=1))
    print(mode,schedule,len(orders[schedule]),sha(blob),flush=True)
    return mode,sha(blob)
def history():
    split=D['unpack'](A/'split-Codex.json.xz')
    before={n:r['base96']|r['window']|split.get(n,{}).get('pair',{}) for n,r in D['unpack'](A/'histories-Codex.json.xz').items()}
    report=T['B']/'authority-Codex.json.xz'
    if report.is_file():
        for n,r in D['unpack'](report).items():
            if n in before:before[n].update(r)
    return before
def score(variants,stem):
    result={}
    changes={}
    base=archived if stem=='complete'else D['unpack'](q/'base97.0.xz')
    for mode in variants:
        current=D['unpack'](q/f'{mode}.0.xz')
        stats={}
        delta={}
        for n,group in sets.items():
            assert current[n].keys()==group.keys()
            for k,(_,c)in group.items():
                b,t=base[n][k],current[n][k]
                met=evaluate(c,b,t)
                for label in ('all',n,n+'/'+c['script'],n+'/shape/'+str(c.get('shape')),n+'/route/'+str(c.get('route'))):
                    stats.setdefault(label,Counter()).update(met)
                if t!=b:delta.setdefault(n,{})[k]=t
        if mode=='rename':assert not delta
        if stem=='complete':print('All',stats['all'],flush=True)
        if stem=='complete':assert not any(stats['all'][f]for f in ('new','lost','extra','contacts','exhausted','local','writes'))
        result[mode]=dict(stats=stats,observed=sha(pack(current)))
        changes[mode]=delta
    if stem!='complete':changes['base97']=base
    data={n:{k:c for k,(_,c) in rows.items()}for n,rows in sets.items()}
    archive=lzma.compress(pack(changes),preset=3)
    info=dict(inputs=sha(pack(data)),archive=sha(archive),results=result,programs=meta,orders=digests)
    (J/f'{stem}-Codex.json.xz').write_bytes(archive)
    (J/f'{stem}-Codex.json').write_text(json.dumps(info,indent=1,sort_keys=True)+'\n')
    for n,s in result.items():print(n,s['stats']['all'],flush=True)
if __name__=='__main__':
    q=Path(sys.argv[1])
    meta=read(q/'meta.json')
    archived=history()
    allsets=G['decks']()
    if '--complete'in sys.argv:
        sets=allsets
        variants=(sys.argv[3],)
        stem='complete'
    else:
        sets=choose(allsets)
        variants=arms
        stem='contrast'
    lists=[[(n,k)for k in sorted(g)]for n,g in sets.items()]
    mixed=[v for batch in zip_longest(*lists)for v in batch if v]
    orders=[[v for batch in lists for v in batch],mixed,mixed[::-1]]
    jobs=[(a,0)for a in variants]
    if stem=='contrast':jobs.extend((a,i) for a in ('base97','words','joint')for i in (1,2))
    digests={}
    if '--rescore'in sys.argv:
        for a,i in jobs:
            d=sha(pack(D['unpack'](q/f'{a}.{i}.xz')))
            digests.setdefault(a,[]).append(d)
        if stem=='contrast':
            for n,g in D['unpack'](q/'base97.0.xz').items():
                if n!='fresh':assert all(archived[n][k]==v for k,v in g.items())
    elif stem=='complete':
        a=variants[0]
        assert sha((q/f'arms/{a}.py').read_bytes())==meta[a]['sha256']
        with get_context('fork').Pool(3)as pool:
            combined={n:json.loads(lzma.decompress(v))for n,v in pool.imap_unordered(batch,sorted(sets,key=lambda n:-len(sets[n])))}
        blob=pack(combined)
        (q/f'{a}.0.xz').write_bytes(lzma.compress(blob,preset=1))
        digests={a:[sha(blob)]}
    else:
        with get_context('fork').Pool(3) as pool:
            for a,d in pool.imap_unordered(work,jobs):digests.setdefault(a,[]).append(d)
    assert all(len(set(rows))==1 for rows in digests.values())
    score(variants,stem)
