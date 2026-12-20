"""Intervene on step budget and interview reserves separately on the same hidden color."""
import json,copy,runpy,sys
from pathlib import Path
C=runpy.run_path('forks/fork_2/analysis/v74-build/stress-Codex.py')
h=C['h']
sid=C['sid']('R58-09')
C['C']['use']('v74')
rows={}
for case,ask,keep in [('control',8,6),('entry',3,6),('both',3,2),('floor',3,2)]:
    def patch(m):
        original=m.Loom.__init__
        def init(self,data):
            original(self,data)
            self.limits.ask_keep=ask
            self.limits.question_keep=keep
            if case=='floor':
                ask_next=self.ask_next
                self.ask_next=lambda told,floor=2:ask_next(told,floor)
        m.Loom.__init__=init
    m=h.load({'mod':patch})
    for steps in (9,12,16,24):
        s=copy.deepcopy(h.ALL[sid])
        assert s['max_steps']==9 and '9 steps' in s['query']
        s.update(max_steps=steps,query=s['query'].replace('9 steps',str(steps)+' steps'))
        for stub in (h.Good,h.GoodChoose,h.Malformed,h.Errors):
            key=f'{case}/{steps}/{stub.name}'
            rows[key]=C['visit'](m,'budget',key,s,stub,{})
print(json.dumps(rows,sort_keys=True))
