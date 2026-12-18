"""Find the first changed request when reserving a message across a whole catalog."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import paths19 as h
from compare19 import ARM,SAVED,v


def wide():
    return v.swap(v.variant(ARM), '    batch = self.send([(number, labels[0], text)], floor)',
        """    if self.msg_used+1==self.msg_limit and any(p.get('messages') for p in self.due('choose')):
      return []
    batch = self.send([(number, labels[0], text)], floor)""")


def run(arm,paid):
    if arm=='wide':
        raw=wide()
        with patch.object(v,'base',lambda:raw):
            path=v.write('base',folder=v.LAB/'wider')
    else:
        path=v.write(arm)
    agent=h.p.tape.load(path)
    attempts=[]
    ask=agent.Heron.ask_next
    def before(q,*args,**kwargs):
        if q.msg_used+1==q.msg_limit and any(p.get('messages') for p in q.due('choose')):
            attempts.append(dict(rows=len(q.rows),eligible=bool(q.display_row()),items=len(q.items),
                budget=q.msg_limit,stage=q.gate_stage,remaining=q.left()))
        return ask(q,*args,**kwargs)
    with patch.object(agent.Heron,'ask_next',before):
        summary=h.p.replay(paid,agent,'contact')['summary']
    return dict(observed=attempts,summary=summary,**v.c.info(path.read_text()))


if __name__=='__main__':
    print(json.dumps({arm:run(arm,Path(sys.argv[1]).resolve()) for arm in (ARM,SAVED,'wide')},sort_keys=True,indent=2))
