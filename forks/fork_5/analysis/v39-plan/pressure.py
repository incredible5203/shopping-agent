"""Vary resources and model responses on one already supported terminal contract."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fresh import *
def one(m,steps,latency,style):
    class Stub(h.Stub):
        def hear(self,p,n):
            return '{}' if style=='lost' else super().hear(p,n)
        def loop(self,body,msgs,text):
            if style=='stuck':return {'role':'assistant','content':'I am still deciding.'}
            if style in ('wrong','lenient'):
                ident=next(x['id'] for x in self.w.sc['catalog'] if x['key']=='e1')
                self.w.target=lambda:('order',{ident:1})
            return super().loop(body,msgs,text)
        def check(self,p,n):
            return '{"ok": true, "better": [], "problems": []}' if style=='lenient' else super().check(p,n)
    def edit(s):
        alternate(s)
        s['max_steps']=steps
        s['query']=s['query'].replace('30 steps',str(steps)+' steps')
    r=record(m,IDS[13],edit=edit,stub_class=Stub,model_seconds=latency)
    return dict(limit=steps,model_seconds=latency,style=style,**r)
def group(arm):
    m=load(arm)
    rs=[dict(arm=arm,**one(m,*p)) for p in itertools.product((9,15,19,30),(4,15),('normal','lost','wrong','lenient','stuck'))]
    print(arm,Counter((r['end'],r['grade']) for r in rs),flush=True)
    return rs
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as pool:
        write('pressure.csv',sum(pool.map(group,['B','T']),[]))
