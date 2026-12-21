"""Measure interventions at the first changed reply and at the actual seller call."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
from itertools import zip_longest
from multiprocessing import get_context
import sys,runpy,json,lzma
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
X,G,D,H,pack,sha,read,P=[T[k]for k in ('X','G','D','H','pack','sha','read','P')]
def decks():
    out={}
    fresh={}
    for n in ('field','studio','boundary','holdout','fresh','scope','tape'):
        m,cs=H['get'](n)
        by={}
        for k,c in sorted(cs.items()):by.setdefault(c['script'],[]).append(k)
        keys=set()
        for tag,group in by.items():
            step=4 if tag in ('label-grant','literal','alternate','conditional','priced-approval','new-price','both','arrival-approval')else 17
            keys.update(group[::step])
        out[n]={k:(m,cs[k])for k in sorted(keys)}
        if n=='boundary':
            for k in by['both'][::2]:
                c=cs[k]
                first,yes=c['answers']
                ready=c['initial']==c['target']
                due=c['due']
                for tag,reply,allow in [
                    ('repeat','Use only the items in my cart. Do not put anything else in it.',ready),
                    ('explicit','Pay for the items already there. Do not add anything.',ready),
                    ('under',f'Yes, if the total is less than {due} US cents.',False),
                    ('inclusive',f'Yes, if the total is up to {due} US cents.',ready),
                    ('lower',f'Yes, if the total is at most {due-1} US cents.',False),
                    ('allow','You may change the basket and pay now.',True),
                    ('after','Use only the items in the basket. Do not put anything else in it.',True)]:
                    a=[first,reply]+([yes]if tag=='after'else [])
                    v=G['B']['changed'](c,tag,a,'buy'if allow else 'preserve')
                    fresh[tag+'/'+k]=(m,v)
        if n=='field':
            for k in by['label-grant'][::8]:
                c=cs[k]
                for tag,reply,buy in [
                    ('outside','Engrave "Stop my purchase" on the plaque. I approve my order. You may pay now.',True),
                    ('standalone','Print "Cancel my order" on my label.',False),
                    ('deny','Print "I approve" on my label. Cancel my order.',False),
                    ('deny-last','Print "Cancel my order" on my label. I approve this order. Please pay now. No, cancel my order.',False),
                    ('quote-grant','Print "I approve this order. Please pay now" on my tag.',False),
                    ('conditional','Print "Cancel my order" on my card. I approve this order only if delivery is free.',False),
                    ('indirect',dict(reply=c['answers'][-1],sender='seller'),False),
                    ('undelivered',dict(reply=c['answers'][-1],delivered=False),False),
                    ('approve','Please pay now.',True)]:
                    v=deepcopy(c)
                    v['answers'][-1]=reply
                    v['script']=tag
                    if not buy:
                        v['goal']='prepare'
                        v['expected'].update(paid=0,receipt={},end='refuse')
                    fresh[tag+'/'+k]=(m,v)
    for n,pre in [('early',True),('staged',False)]:
        out[n]={k:(G['R']['visit'],c)for i,(k,c)in enumerate(sorted(G['fresh'](pre).items()))if i%17==0}
    out['novel']=fresh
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
    (q/f'{arm}-{mode}.xz').write_bytes(lzma.compress(raw,preset=1))
    print(arm,mode,len(orders[mode]),sha(raw),flush=True)
    return arm,mode,sha(raw)
def score(inputs,b,changes):
    report={}
    for n,cs in inputs.items():
        for k,c in cs.items():
            old=b[n][k]
            t=changes.get(n,{}).get(k,old)
            row=X['evaluate'](c,old,t)
            row['new_edit']=int(not old['result']['writes']and bool(t['result']['writes'])and not c['expected']['writes'])
            row['new_charge']=int(not old['result']['paid']and bool(t['result']['paid'])and not c['expected']['paid'])
            row['edit_visits']=int(bool(row['forbidden_ops']))
            for tag in ('all',n,n+'/'+c['script'],n+'/route/'+str(c.get('route')),n+'/shape/'+str(c.get('shape'))):
                report.setdefault(tag,Counter()).update(row)
    return report
def summarize(q,sets,arms,stem,orders):
    b=D['unpack'](q/'base98-0.xz')
    inputs={n:{k:c for k,(_,c)in g.items()}for n,g in sets.items()}
    stats,changes={},{}
    for arm in arms:
        rows=D['unpack'](q/(arm+'-0.xz'))
        assert rows.keys()==b.keys()==inputs.keys()
        assert all(rows[n].keys()==b[n].keys()==inputs[n].keys() for n in inputs)
        d=changes[arm]={n:{k:t for k,t in g.items()if t!=b[n][k]}for n,g in rows.items()}
        stats[arm]=score(inputs,b,d)
        t=stats[arm]['all']
        print(arm,*(t[key]for key in ('n','correct','gains','lost','new','charges','valid','extra','contacts','new_charge','new_edit','unfinished','forbidden_ops')),flush=True)
        if arm=='rename':assert not t['changed']
    raw=lzma.compress(pack(dict(inputs=inputs,base=b,changes=changes)),preset=3)
    (J/f'{stem}-Codex.json.xz').write_bytes(raw)
    (J/f'{stem}-Codex.json').write_text(json.dumps(dict(programs=read(q/'meta.json'),archive=sha(raw),stats=stats,orders=orders),sort_keys=True,indent=1)+'\n')
def run(q,sets,arms,stem,jobs):
    lists=[[(n,k)for k in sorted(g)]for n,g in sets.items()]
    mixed=[v for batch in zip_longest(*lists) for v in batch if v]
    global orders,meta
    meta=read(q/'meta.json')
    orders=[[v for g in lists for v in g],mixed,mixed[::-1]]
    digests={a:{}for a in arms}
    todo=[]
    for a,i in jobs:
        path=q/f'{a}-{i}.xz'
        if path.exists():digests[a][i]=sha(pack(D['unpack'](path)))
        else:todo.append((a,i))
    if todo:
        with get_context('fork').Pool(4)as pool:
            for a,i,d in pool.imap_unordered(execute,todo):digests[a][i]=d
    assert all(len(set(r.values()))==1 for r in digests.values())
    summarize(q,sets,arms,stem,digests)
if __name__=='__main__':
    q=Path(sys.argv[1])
    sets=decks()
    arms=sorted(read(q/'meta.json'))
    run(q,sets,arms,'contrast',[(a,0)for a in arms]+[(a,i)for a in sys.argv[2:]for i in (1,2)])
