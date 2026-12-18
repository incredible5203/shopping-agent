"""Replay a single accepted pair only after both IDs are visible. Never replay a changed suffix."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import json,sys
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy28 import v,ARM,PIN
sys.path.insert(0,str(v.HERE.parent/'v27-plan'))
import dispatch27 as d
def observe(agent,c,actions,tail):
    q,s=d.seed(agent,c)
    original=q.act
    grouped=[]
    def act(name,args):
        read=q.roles['open']
        pos=len(s.history)
        if not grouped and name==read and pos+1<len(actions) and actions[pos+1]['name']==read:
            key=q.single_target(read)
            ids=[x['args'][key] for x in actions[pos:pos+2]]
            if len(set(ids))==2 and all(x in q.rows for x in ids):
                q.foresee(read,key,ids,lambda x:x in q.rows and q.left()>q.tail(),2)
        respond=agent._env.post_verbose
        def serve(path,body):
            if 'actions' not in body:return respond(path,body)
            pair=body['actions']
            assert len(pair)==2 and pair==actions[pos:pos+2] and not grouped
            seq=[respond(path,dict(action=x,step=body['step']+j)).data for j,x in enumerate(pair)]
            assert not any(y['finished'] for y in seq)
            grouped.append(pos+1)
            return SimpleNamespace(data=dict(observations=[y['observation'] for y in seq],step=seq[-1]['step'],
                                             finished=False,replayed=False))
        with patch.object(agent._env,'post_verbose',serve):
            return original(name,args)
    q.act=act
    with patch.object(d,'seed',return_value=(q,s)):
        r=d.drive(agent,c,actions,tail=tail)
    assert r['same'] and len(grouped)<=1 and q.env.grouped==len(grouped)
    return dict(grouped=grouped,lost_fields=[x['step'] for x in r['trace'] if x['before'] and not x['after']],
                **{k:r[k] for k in ('matched','ok','due','order','flags','cut','reason','verdict','messages','requests','steps')})
def run():
    agents={k:d.h.load(v.write(k)) for k in ('base',ARM)}
    rows={}
    summary={}
    for c,r,a,g in d.h.panel():
        section=g['v26_state']
        pair={k:observe(agent,c,a[:-1],'buy' if r['finish']=='order' else 'stop') for k,agent in agents.items()}
        old,new=pair.values()
        assert old['grouped']==new['grouped']
        rows[c['task']]=dict(group=section,**pair)
        summary.setdefault(section,Counter()).update(n=1,grouped=bool(old['grouped']),changed=old!=new,
             erased=bool(old['lost_fields']),after=bool(new['lost_fields']),before_buy=old['order'],after_buy=new['order'],
             lost=old['order'] and not new['order'],added=new['order'] and not old['order'],open_prefix=not new['matched'])
    return dict(sha256=PIN,control=v.PIN,rows=rows,summary=summary)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
