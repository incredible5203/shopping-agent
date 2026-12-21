"""Generate disposable candidates. Each helper edits an in-memory copy."""
from pathlib import Path
import runpy
P=Path('forks/fork_2/analysis/v89-plan')
V=runpy.run_path(str(P/'revision-trial-Codex.py'))
R=runpy.run_path(str(P/'record-list-Codex.py'))
def slim(s):return R['patch'](s)
def change(s):return V['patch'](s)
def patch(s):return change(slim(s))
def repeat(s):
    branch=r"""            if direct and topic and not(self.process or events)and active:
                if limit=='hold'and(turn==1 or getattr(self,'rc',0))and instruction in('please pay now','you may pay now','i approve')and self.request_scope(True)=='hold':self.rc=turn,active
                elif not limit and getattr(self,'rc',0)==(turn-1,active)and any(full(r'(?:please )?use the [\w-]+ '+re.escape(i.name.lower())+r' instead(?:\. | and )(?:wait for my approval|get my permission first)',instruction)for i in self.items):
                    self.mandate,self.pay_term,self.delivery_turn,self.delivery_term='hold',active,turn,active
"""
    assert '.rc='not in s
    return V['once'](s,V['ANCHOR'],branch+V['ANCHOR'])
def compact(s):return repeat(slim(s))
