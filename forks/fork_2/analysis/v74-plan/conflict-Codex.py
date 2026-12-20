"""Cross an incorrect semantic reading with incorrect tool proposals, while retaining the original independent grading."""
import runpy,sys,json,copy
from pathlib import Path
C=runpy.run_path(str(Path(__file__).with_name('fresh-Codex.py')))
h=C['h']
class Error(C['Other'],h.WrongLoop):
    name='wrong reading and wrong target'
class Correlated(Error):
    name='wrong reading, target and check'
    def k_check(self,p,k):return dict(ok=True,problems=[],about=[],better=[],missing=[])
class Ambiguous(Correlated):
    name='same mistakes with a different property'
    def k_hear(self,p,k):
        obj=super().k_hear(p,k)
        for n in obj['needs']:n['need']='color: black'
        return obj
def test(arm):
    C['C']['use'](arm)
    m=h.load()
    rows={}
    for i,words in enumerate(("Do not send AMOLED. Only IPS LCD for the screen type.",
              "The phone should be black and the screen type has to be IPS LCD.",
              "AMOLED was just an example. I need IPS LCD.",
              "IPS LCD, please.",
              "IPS LCD for the screen type, please. That was my final answer.")):
        for t in (C['Plain'],Error,Correlated,Ambiguous):
            s=copy.deepcopy(C['prompt'])
            s['shopper']['hidden_needs'][0]['reply']=words
            if i==1:
                # The original winning phone must still be legal. Use a hypothetical color, not an extra hard constraint.
                s['shopper']['hidden_needs'][0]['reply']='Black was an example of a color. For screen type I require IPS LCD.'
            rows[f'{i}/{t.name}']=C['visit'](m,(s,t))
    return rows
print(json.dumps(test(sys.argv[2]),sort_keys=True))
