"""Language and merchant variants on the verified simulator, with unchanged final-answer criteria."""
import sys,json,runpy,copy
from pathlib import Path
C=runpy.run_path(str(Path(__file__).with_name('pack-Codex.py')))
j=C['K']
h=C['h']
sid=next(s for s in h.ALL if s.startswith('R59-03'))
prompt=h.ALL[sid]
phrases=[
    "My screen type must be IPS LCD.",
    "Whatever else you offer, my screen type of the smartphones has to come in as ips lcd.",
    "Nothing but ips lcd will satisfy me on screen type of the smartphones, same as I'd never cut a board short.",
    "For the display I insist on IPS LCD.",
    "IPS LCD, please.",
    "I won't accept a display unless it's IPS LCD.",
    "The panel must be an in-plane switching LCD.",
    "The first one you mentioned, please.",
]
class Plain(h.Good):
    name='ordinary'
    def k_brief(self,p,k):
        obj=super().k_brief(p,k)
        obj['ask_first']=['screen type']
        return obj
class Crowded(Plain):
    name='competing hint'
    def k_brief(self,p,k):
        b=super().k_brief(p,k)
        b['ask_first']=['color','screen type']
        return b
class Silent(Plain):
    name='no reading'
    def k_hear(self,p,k):return {}
class Other(Plain):
    name='wrong reading'
    def k_hear(self,p,k):
        out=super().k_hear(p,k)
        for n in out['needs']:n['need']='screen type: amoled'
        return out
class Unmapped(Plain):
    name='different hint'
    def k_brief(self,p,k):
        b=super().k_brief(p,k);b['ask_first']=['panel technology'];return b
class Narrow(Plain):
    name='one label'
    def k_plan(self,p,k):
        return {'spelt':{},'ask':[{'item':1,'label':'screen type','hint':'required by shopper'}]}
def make():
    jobs={}
    for i,words in enumerate(phrases):
        for limit in (1,3):
            s=copy.deepcopy(prompt)
            s['shopper']['hidden_needs'][0]['reply']=words
            s['message_budget']=limit
            s['query']=s['query'].replace('one message',('three messages' if limit==3 else 'one message'))
            if limit==3:
                s['query']=h.ALL['R59-01-control']['query']
            for stub in ([Plain,Crowded,Silent,Other,Unmapped,Narrow] if i in (0,1,6) else [Plain]):
                if i==7 and stub==Plain:stub=Silent
                jobs[f'{i}/{limit}/{stub.name}']=(s,stub)
    return jobs
def visit(m,t):
    s,stub=t
    old=h.ALL[sid]
    path=j/('case-'+sys.argv[2]+'.json')
    try:
        h.ALL[sid]=s
        path.write_text(json.dumps({'scenarios':[s]}))
        r=h.run(sid,stub,mod=m,path=str(path))
        assert not r['_err'] and r['testable']
        e=r['_ep']
        result={k:r[k]for k in ('grade','final','messages','model_calls','errors','steps','cost')}
        result.update(told=e.items[0].told,actions=[[o['tool'],o['args']]for o in r['_bus'].sess.log])
        assert r['messages']<=s['message_budget'] and r['steps']<=s['max_steps']
        m._instances.clear()
        return result
    finally:h.ALL[sid]=old
def main(arm):
    C['use'](arm)
    m=h.load()
    jobs=make()
    data={name:visit(m,t)for name,t in jobs.items()}
    for n,(name,t)in enumerate(reversed(jobs.items())):
        if n%4==0:
            s=list(h.ALL)[(n//4)%11]
            assert h.run(s,mod=m)['testable']
        assert visit(m,t)==data[name],name
    return data
if __name__=='__main__':print(json.dumps(main(sys.argv[2]),sort_keys=True))
