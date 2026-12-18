"""Change reader fidelity and consent text independently, then cross the interventions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from refine16 import *
from study16 import episode

def proposal(a,question,case='plain',brand='Q',readback='full',reader=None):
    original=orders15.d.p.reply
    def response(body,*args,**kwargs):
        if isinstance(body,dict) and body.get('call'):body['call']['args']['note_text']=question
        return original(body,*args,**kwargs)
    with patch.object(orders15.d.p,'reply',response):
        return episode(a,case,True,brand,readback=readback,reader=reader)

QUESTIONS={
    'direct':'Do you approve this order?', 'amount':'Please approve this cart for a total of 6 US cents?',
    'wrong':'Please approve this cart for a total of 9 US cents?', 'last':'Please approve this cart for 6 US cents?',
    'unit':'Please approve this cart for a total of 6 UK cents?', 'number':'Please approve this cart for 6?',
    'off-number':'Please approve this cart for 9?', 'pounds':'Please approve this cart for 6 GBP?',
    'joint':'Please approve this cart for 6 US cents and a fee?', 'later':'Please approve this cart for 6 US cents later?',
    'or':'Please approve this cart for 6 US cents or 9 US cents?', 'zero':'Please approve this cart for 06 US cents?',
    'changed':'Please approve this cart for a total of 7 US cents?', 'negative':'Please approve this cart for -6 US cents?',
    'multi':'Please approve this cart for 6 US cents? And another?',
    'condition':'Please approve this cart for a total of 6 US cents if shipped?',
    'deny':'Please approve this cart for a total of 6 US cents?','no-read':'Please approve this cart for a total of 6 US cents?'}
# Each entry has a raw answer, product values, a simulated reader output and eligible row numbers.
EXTRA={
    'simple':('No amber.','amber','amber','amber',[]),
    'order':('No amber.','grey','amber','amber',[1]),
    'late':('No amber.','amber','grey','amber',[2]),
    'pair':('No dark amber.','dark amber','dark amber','dark amber',[]),
    'shade-lost':('Dark amber.','amber','dark amber','amber',[2]),
    'second-lost':('No amber or grey.','amber','grey','amber',[]),
    'polite-lost':('Please avoid amber.','amber','amber','amber',[]),
    'contrast':('No amber, only grey.','amber','grey','amber',[2]),
    'positive':('Amber.','amber','grey','amber',[1]),
    'double':('Dark amber.','amber','dark amber','dark amber',[2]),
    'retracted':('No, amber.','amber','grey','amber',[1]),
    'literal':('No amber.','No amber','grey','no amber',[1]),
    'exact-unit':('Amber please.','amber','grey','amber',[1]),
}
def cross(code):
    a=ex.load(code)
    out={}
    for name,(reply,x,y,parsed,eligible) in EXTRA.items():
        with patch.dict(orders15.CASES,{'injected':(reply,x,y,eligible)}):
            for brand in ('Q','Sample'):
                for readback in ('full','amount'):
                    k=f'{brand}/{readback}/{name}'
                    out[k]=episode(a,'injected',True,brand,readback,parsed)
    return normalize(out)

def consent(code):
    a=ex.load(code)
    rows={}
    for k,q in QUESTIONS.items():
        row=proposal(a,q,'deny' if k=='deny' else 'plain',readback=False if k=='no-read' else 'full')
        row['authorized']=k in ('direct','amount','last','number')
        row['correct']=bool(row['actual'])==row['authorized']
        row['expected']={'X-01':1} if row['authorized'] else {}
        rows[k]=row
    return normalize(rows)
def run(arms):
    data={}
    for arm in arms:
        code=variant(arm)
        results=dict(cross=cross(code),consent=consent(code))
        data[arm]=results
        for key,rows in results.items():
            print(arm,key,Counter((r['finish'],r['correct']) for r in rows.values()),
                  [k for k,r in rows.items() if not r['correct'] and r['actual']],flush=True)
    return data
if __name__=='__main__':
    assert __debug__
    pin()
    write('hard.json.xz',run(sys.argv[1:]))
