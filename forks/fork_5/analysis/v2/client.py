"""Use the pinned public proxy implementation with a local, scripted HTTP function."""
import hashlib
import json
import logging
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import exercise

def probe(path):
    source=exercise.FORK.parents[3]/'public/oro/src/agent/proxy_client.py'
    raw=source.read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    assert digest=='8bfe16bfa0bb72b52f9e18d32a5d8bc793e8013d45f41e6656307155794202d9'
    client=ModuleType('offline_oroclient')
    http=ModuleType('requests')
    http.Response=SimpleNamespace
    http.RequestException=ConnectionError
    with patch.dict(sys.modules,{'requests':http,client.__name__:client}):
        exec(compile(raw,str(source),'exec'),vars(client))
    client.logger=logging.getLogger('offline_oroclient')
    client.logger.setLevel(logging.CRITICAL)
    client.os=SimpleNamespace(getenv=lambda name, default=None:default,environ={})
    with patch.object(sys.modules['src.agent.proxy_client'],'ProxyClient',client.ProxyClient):
        a=exercise.load(path)
    assert a._env.max_retries==1 and a._env.timeout==95
    out={}
    for mode,count in [('503',2),('no-response',2),('409',1),('429-replay',2),('put',4)]:
        q=exercise.p.initial(a,remaining=12)
        q.process.clear()
        q.env.binding={'slot':{'region':3}}
        sent=[]
        def post(url,**kwargs):
            assert url.endswith('/environment/call') and kwargs['timeout']==95 and not kwargs['headers']
            payload=kwargs['json']
            assert payload['slot']=={'region':3} and payload['step']==1
            sent.append(json.dumps(payload,sort_keys=True))
            if mode=='no-response':
                raise http.RequestException('lost reply')
            status={'409':409,'429-replay':429 if len(sent)==1 else 200}.get(mode,503)
            data={'step':1,'finished':True,'observation':{},'replayed':True} if status==200 else {'error':'expected step 2'}
            return http.Response(status_code=status,text=json.dumps(data),json=lambda:data)
        http.post=post
        if mode=='put':
            q.act('put',{'sku':exercise.p.ARTICLE,'units':1})
        else:
            q.act('pay',{})
        assert len(sent)==q.env.count==count and len(set(sent))==1
        assert q.finished==(mode=='429-replay') and q.step==int(q.finished)
        assert q.act('leave',{}) is None and len(sent)==count
        out[mode]=dict(attempts=len(sent),step=q.step,finished=q.finished)
    return dict(client=digest,candidate=hashlib.sha256(path.read_bytes()).hexdigest(),cases=out)

if __name__=='__main__':
    assert __debug__
    src=exercise.FORK/('agent_v2.py' if '--frozen' in sys.argv else 'agent.py')
    print(json.dumps(probe(src),sort_keys=True,indent=1))
