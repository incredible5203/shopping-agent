"""Only offer adjacent detail reads for already visible products to the real grouping helpers."""
from pathlib import Path
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import dispatch27 as d
from split27 import v,SELECT

def probe(agent,c,actions,mode):
    q,s=d.seed(agent,c)
    original=q.act
    considered=[]
    def act(name,args):
        i=len(s.history)
        read=q.roles['open']
        if q.env.groups and name==read and i+1<len(actions) and actions[i+1]['name']==read:
            key=q.single_target(read)
            ids=[x['args'][key] for x in actions[i:i+2]]
            if len(set(ids))==2 and all(x in q.rows for x in ids):
                if mode=='views':
                    calls=[dict(function=dict(name=read,arguments=x['args'])) for x in actions[i:i+2]]
                    q.env.foresee(q.views_ahead(calls,0,name,args))
                else:
                    q.foresee(read,key,ids,lambda x:x in q.rows and q.left()>q.tail(),2)
                considered.append(dict(at=i+1,proposed=len(q.env.ahead),visible=ids))
        return original(name,args)
    q.act=act
    with patch.object(d,'seed',return_value=(q,s)):
        r=d.drive(agent,c,actions[:-1])
    return dict(considered=considered,**r)

def run():
    data={}
    for code in ('base',SELECT):
        a=d.h.load(v.write(code))
        rows={}
        for c,r,actions,g in d.h.panel():
            if g['v26_state']=='item_or_quantity':
                rows[c['task']]={k:probe(a,c,actions,k) for k in ('views','foresee')}
        data[code]=dict(sha256=a.source_digest,rows=rows)
    return data
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
