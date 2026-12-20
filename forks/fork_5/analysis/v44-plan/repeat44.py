"""Compare repeat questions in a trajectory and the same prompt on another play of a task."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial44 import *

def scan():
    from visible44 import field
    old=iter(rows('visible.csv'))
    data=[]
    for n in (57,58,59):
        for pos,ep in enumerate(field.prior.feed(n)):
            for e in ep['interaction']:
                text=(e.get('shopper_message') or '').strip()
                if not text:continue
                r=next(old)
                assert int(r['race'])==n and int(r['episode'])==pos and int(r['step'])==e['step_index'] and r['digest']==sha(text.encode())[:20]
                q=' '.join(e['message'].split())
                assert q and ep['task_id']
                form,topics=field.prior.form(q)
                signature=''
                if topics:
                    owner=q.rsplit(' would you like for the ',1)[-1].lower().rstrip('?')
                    signature=sha(json.dumps([owner,sorted(topics)]).encode())[:20]
                data.append(dict(race=n,world=r['world'],task=sha(str(ep['task_id']).encode())[:20],
                    episode=pos,step=e['step_index'],question=sha(q.encode())[:20],signature=signature,answer=r['digest'],category=r['category']))
    assert len(data)==2998
    return data

def evaluate(data):
    first={};seen=set();local={};out=[]
    for r in data:
        task=(r['race'],r['world'],r['task'])
        def add(kind,prior):
            out.append(dict(race=r['race'],world=r['world'],task=r['task'],group=kind,earlier=prior['episode'],later=r['episode'],
                start=prior['step'],end=r['step'],old_question=prior['question'],question=r['question'],old=prior['category'],new=r['category'],
                different=int(prior['answer']!=r['answer']),same_category=int(prior['category']==r['category'])))
        for key in ('question','signature'):
            if not r[key]:continue
            k=(*task,key,r[key])
            j=(r['episode'],*k)
            if j in local:
                p=local[j]
                if key=='question' or p['question']!=r['question']:add('within '+key,p)
            local[j]=r
            if j in seen:continue
            seen.add(j)
            if k not in first:first[k]=r
            else:
                p=first[k]
                if key=='question' or p['question']!=r['question']:add('across '+key,p)
    return out
if __name__=='__main__':
    data=scan()
    matches=evaluate(data)
    write('prompts.csv',table(data))
    write('repeated.csv',table(matches))
    print(Counter((r['group'],r['different'],r['same_category']) for r in matches))
