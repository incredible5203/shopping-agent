"""Paired helper boundaries with independent monetary and property evidence."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core23 import *
import money23,probes15

def probe(code):
    a=ex.load(code)
    emitted={}
    q=probes15.setup(a)
    for name in ('plain','other','unrelated','conflict','two','unknown','mixed','partial','dup','missing','sized','revoked'):
        q.items[0].qty=2 if name=='two' else 1
        q.brief['budget_unit']='CAD' if name=='conflict' else 'US cents'
        q.request='Buy one. Spend at most 18 '+('EUR' if name=='other' else 'US cents')+'.'
        field='weight' if name=='unrelated' else 'finish'
        question='Which finish do you want?'
        q.price_key='price'
        facts={'finish':'ochre','stockist':'seller'}
        if name=='dup':facts['Finish']='cream'
        price={'missing':None,'sized':'$5'}.get(name,7)
        row=dict(facts=facts,price=price)
        if name=='mixed':row['currency']='USD'
        q.full={'NB-10':row}
        q.rows={'NB-10':row}
        for answer in ('ochre if below 0.08 usd','ochre if up to 7 cents','ochre if below 7 us cents',
                       'ochre if under 6 cents','ochre if below 7.01 cents','ochre if under 0.07 usd'):
            raw=answer
            if name=='unknown':raw=answer.replace('usd','eur').replace('cents','points')
            if name=='partial':raw+=' and shipping is free'
            if name=='revoked':raw+=' but cancel'
            emitted[name+'/'+answer]=q.answer_fit('NB-10',field,'ochre',raw,question)
    return normalize(emitted)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    from trial23 import variant
    examples={}
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        d=probe(variant(arm))
        for key,answer in d.items():
            case,raw=key.split('/')
            if case!='plain':assert answer is not True,key
            if arm!='v22' and case=='plain':
                assert answer==(raw.endswith(('0.08 usd','to 7 cents','7.01 cents'))),key
        examples[arm]=d
        check('data/'+arm+'/limits.json.xz',d,'--record' in sys.argv)
        print(arm,Counter(d.values()))
