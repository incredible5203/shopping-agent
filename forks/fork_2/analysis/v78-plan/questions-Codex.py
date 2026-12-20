"""Cross all three interview floors, record the store effects and keep the original budgets."""
import json,sys,runpy
from pathlib import Path
C=runpy.run_path('forks/fork_2/analysis/v74-plan/pack-Codex.py')
h=C['h']
q=C['K']
ids=('R58-01','R58-09','R58-10','R58-11','R59-03','R59-05','R59-10','R59-11')
def run(arm,mode):
    C['use'](arm)
    def patch(m):
        original=m.Loom.__init__
        def init(self,data):
            original(self,data)
            if 'a'in mode:self.limits.ask_keep=3
            if 'q'in mode:self.limits.question_keep=2
            if 's'in mode:
                ask=self.ask_next
                self.ask_next=lambda told,floor=2:ask(told,floor)
        m.Loom.__init__=init
    mod=h.load({'mod':patch}if mode!='control'else None)
    data={}
    for stub in h.STUBS:
        for sid in h.ALL:
            if not sid.startswith(ids):continue
            r=h.run(sid,stub,mod=mod)
            assert r['testable']and not r['_err']
            row={k:r[k]for k in ('scenario','stub','grade','final','steps','messages','model_calls','errors','cost','events','reason')}
            row['acts']=[[o['tool'],o['args']]for o in r['_bus'].sess.log]
            assert r['steps']<=h.ALL[sid]['max_steps']and r['messages']<=h.ALL[sid]['message_budget']
            data[sid+'/'+r['stub']]=row
            mod._instances.clear()
    assert len(data)==48
    return data
if __name__=='__main__':
    a=sys.argv[2]
    control={r['scenario']+'/'+r['stub']:r for r in json.loads((q/'pack-signal.json').read_bytes())if r['scenario'].startswith(ids)}
    for m in sys.argv[3:]:
        data=run(a,m)
        if m=='control':assert data==control
        (q/f'quest-{a}-{m}.json').write_text(json.dumps(data,sort_keys=True))
        print(a,m,sum(r['grade']for r in data.values()),sum(v['messages']for v in data.values()),sum(v['model_calls']for v in data.values()),flush=True)
