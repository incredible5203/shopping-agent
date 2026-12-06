import sys, json
import run_multi as R
h=R.h
m=h.load_agent(sys.argv[1],'multi_dbg2')
variant=sys.argv[2]; task=sys.argv[3] if len(sys.argv)>3 else 't-38edeb49f9'
h.ROUTER.world=R.HonestWorld(task)
comp=R.compile_dining(variant) if task=='t-38edeb49f9' else R.compile_router(variant)
resp=R.Responder([comp]); h.ROUTER.responder=resp
tel=[]
orig=m.OptimizerEpisode.run
holder={}
def run(self):
    holder['ep']=self
    return orig(self)
m.OptimizerEpisode.run=run
m.run_episode(h.problem(task,variant),telemetry=tel)
ep=holder['ep']; t=ep.table
print('pending:',json.dumps(t.pending,default=str)[:1500])
print('best_basket:',json.dumps(t.best_basket(),default=str)[:800])
for k,o in t.offers.items():
    print(k,o.opened,o.price,repr(o.currency),o.stock,o.title[:40], t.assess('set' if task=='t-38edeb49f9' else 'router',k))
print('clar',json.dumps(t.clarifications,default=str)[:800])
