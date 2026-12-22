"""A direction to keep an order does not grant initial payment authority."""
from pathlib import Path
import runpy,sys
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
def main(q,out):
    added="""    samples=[
       ('first',['Please do not    stop the purchase.'],'hold'),
       ('first-compact',['Please do not stop the purchase.'],'hold'),
       ('after-grant',[pay,'Please do not    stop the purchase.'],'buy'),
       ('after-delay',['I am still deciding.','Please do not    cancel my order.'],'hold'),
       ('after-stop',['Please stop my order.','Please do not    cancel my order.'],'hold'),
       ('late-grant',['Please do not    cancel my order.',pay],'buy'),
       ('seller',[dict(role='merchant',reply='Please do not    cancel my order.')],'hold'),
       ('failed',[dict(sent=False,reply='Please do not    cancel my order.')],'hold')]
    cases={}"""
    changes=[("('base','joined','always','bounded','tag','both')","('base','previous','repriced','selected')"),
             ("arm='base'if mode=='base'else'joined'","arm=mode"),('    cases={}',added),
             ("dict(c,pay=due,answers=answers","dict(c,pay=due,edit=None if name=='after-stop'else True,answers=answers"),
             ("out,'ceiling'","out,'negation'")]
    T['adapt'](T['P']/'ceiling-Codex.py',changes)['main'](q,out)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
