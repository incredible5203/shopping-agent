"""Stop on the next attempted operation. A nonsequential response gets no invented continuation."""
import json
from pathlib import Path
import runpy
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import anatomy as a
import capacity as c

class Attempt(BaseException):
    pass

def probe(f,agent,case,step):
    agent.time=f.Clock()
    agent._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    shop=f.Shop(agent,f.DUTY,[duty],'Yes, please place this order.',8)
    send=shop.respond
    def respond(path,body):
        if path=='/environment/call' and len(shop.steps)==3:
            assert body['action']['args']=={}
            raise Attempt(dict(next_step=body['step'],operation=body['action']['name']))
        reply=send(path,body)
        if path=='/environment/call' and len(shop.steps)==3:
            assert shop.steps==['set_bag','contact_shopper','pay_now'] and shop.messages==[f.QUESTION]
            reply.data.update(step=step,finished=False,observation=a.OFFERS[case].copy())
        return reply
    shop.respond=respond
    try:
        shop.evaluate('permission',True)
    except Attempt as exc:
        return exc.args[0]
    raise AssertionError('No fourth operation observed')

def run():
    a.reconstruct()
    f=runpy.run_path(str(c.HERE.parent/'v7-build/trace.py'))['f']
    results={}
    for arm,path,pin in [('base',c.FORK/'dist/agent.py',c.info(c.reduced())),
                         ('trial',c.LAB/'trial.py',c.read(c.HERE/'trial.json'))]:
        agent=f.load(path)
        assert agent.source_digest==pin['sha256']
        observations={}
        for case in ('pending','price','gone','permitted'):
            for step in (2,3,4):
                obs=probe(f,agent,case,step)
                observations[f'{case}/{step}']=obs
                veto=arm=='trial' and case!='permitted' and step==3
                assert obs==dict(next_step=step+1,operation='skip_sale' if veto else 'pay_now')
        results[arm]=dict(sha256=agent.source_digest,attempts=observations)
    return results

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
