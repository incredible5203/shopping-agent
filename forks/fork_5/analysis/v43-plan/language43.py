"""Vary the named owner, commitment and conditions. Leave ambiguous conversations ungraded."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import products43 as p
from trial43 import *

def lines(f,v,j):
    noun=p.FAMILIES[j][0]
    return [
        f'I need {v} for the {f} of my {noun}.',
        f'The {f} of the {noun}s must be {v}, no alternatives.',
        f"For my {f} of the {noun}, I must have {v}, no compromises.",
        f'I am strict about the {f} of my {noun}, and it is {v} or no deal.',
        f"I'll be needing the {f} set to {v}, nothing else.",
        f'The {f} needs to be {v}, no exceptions.',
        f'I need {v} for the {f} of the stand.',
        f'If the store has it, I need {v} for my {f}.',
        f"I need {v} for the {f}, unless the cheaper item is back in stock.",
        f"I don't need {v} for the {f} of the {noun}.",
        f'I am firm about the {f} of the {noun}, and it is {v} or better.',
        f'I need {v} for the {f} of my {noun}. Wait, cancel that.',
        f'The {f} must be {v}. Confirm with me first.',
        f'Use the same {f} as the {noun} on the next page, possibly {v}.',
        f'My {f} must be {v} or something similar.',
        f'He said the {f} of the {noun} must be {v}.',
        f'I need {v} for the {f} of the {noun}. But the other item comes first.',
        f'For the {f}, I need at least {v}.']
def designs():
    for i,flip,form in itertools.product(range(4),range(2),range(18)):
        for panel,mode in [('core','empty'),('core','crowd'),('second','empty')]:
            yield panel,i,flip,mode,form,'direct',30,4
def group(a):
    m=p.store.load(a)
    out=[]
    for case in designs():
        j=case[1]
        def response(f,v,form):return lines(f,v,j)[form]
        with patch.object(p,'response',response):
            x=p.run(m,case)
            out.append(dict(x,score=int(case[4]<6),family=p.FAMILIES[j][0]))
    print(a,len(out),Counter((r['score'],r['grade']) for r in out),flush=True)
    return out
if __name__=='__main__':
    p.t,p.reader,p.store=setup(Path(sys.argv[1]))
    arms=sys.argv[2:] or ['B','J','R','V','RV','RVJ','T','TJ','TR','TV','TRV','TRVJ','N']
    with ProcessPoolExecutor(4) as pool:
        write('language.json.xz',dict(zip(arms,pool.map(group,arms))))
