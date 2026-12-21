"""Reversible private annotations and disposable combined experiments."""
from pathlib import Path
import runpy
J=Path(__file__).parent
C=runpy.run_path(str(J/'change-trial-Codex.py'))
L=runpy.run_path(str(J/'caption-trial-Codex.py'))
TABLE=(('list[_Record]','_RR',40),('frozenset[str]','_FS',14),('set[str]','_SS',37))
AT='_Strs=list[str]\n'
def declarations(table=TABLE):
    return ''.join(f'{alias}={old}\n'for old,alias,_ in table)
def abbreviate(s,table=TABLE):
    assert s.count(AT)==1
    for old,alias,n in table:
        assert s.count(old)==n and alias not in s and old not in s.split('def agent_main(')[1]
        s=s.replace(old,alias)
    return s.replace(AT,AT+declarations(table))
def restore(s,table=TABLE):
    mark=AT+declarations(table)
    assert s.count(mark)==1
    s=s.replace(mark,AT)
    for old,alias,n in table:
        assert s.count(alias)==n
        s=s.replace(alias,old)
    return s
def patch(s):return abbreviate(s)
def joint(s):return L['patch'](C['repeat'](patch(s)))
def guarded(s):
    one=C['V']['once']
    t=C['repeat'](patch(s))
    t=one(t,"if direct and topic and not(self.process or events)and active:\n                if limit=='hold'and(turn==1 or getattr(self,'rc',0))",
      "if direct and topic and not(self.process or events):\n                rc=getattr(self,'rc',0)\n                if active and limit=='hold'and(turn==1 or rc)")
    t=one(t,"elif not limit and getattr(self,'rc',0)==(turn-1,active)","elif not limit and rc==(turn-1,active)")
    a=C['V']['ANCHOR']
    return one(t,a,"                elif rc and getattr(self,'delivery_turn',0)==turn-1 and instruction=='i waive my checkout limit':self.delivery_turn,self.delivery_term=turn,None\n"+a)
def combined(s):return L['patch'](guarded(s))
def tight(s):
    t=combined(s)
    part=t[t.index('    def note_reply('):t.index('    def take_heard(')]
    assert 'rq'not in part
    one=C['V']['once']
    t=one(t,"if not literal and not(direct and topic and turn==self.msg_limit==2 and adj and not(events or self.process)and full(imprint",
             "rq=direct and topic and not(events or self.process)\n            if not literal and not(rq and turn==self.msg_limit==2 and adj and full(imprint")
    return one(t,"if direct and topic and not(self.process or events):\n                rc=getattr(self,'rc',0)", "if rq:\n                rc=getattr(self,'rc',0)")
def revised(s):return L['strict'](C['repeat'](patch(s)))
def selected(s):
    t=tight(s)
    one=C['V']['once']
    t=one(t,r"and adj and full(imprint+r'\. i approve this order",r"and adj and full('('+inscription+r')\. i approve this order")
    t=one(t,"rq=direct and topic and not(events or self.process)","rq,rc=direct and topic and not(events or self.process),getattr(self,'rc',0)")
    return one(t,"if rq:\n                rc=getattr(self,'rc',0)\n","if rq:\n")
