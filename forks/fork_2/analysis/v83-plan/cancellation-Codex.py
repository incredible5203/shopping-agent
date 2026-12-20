"""Cross qualified questions with stop, buyer-defined preparation and explicit reopening for an edit."""
from pathlib import Path
import runpy,sys,json
from itertools import product
H=runpy.run_path(str(Path(__file__).parent.parent/'v81-build/frames-Codex.py'))
q='May I check out?'
x='Any further instructions?'
m='What size would you like for the frame?'
stop=m,'Cancel my purchase.'
pair=x,'Print "Go ahead" on my box. Cancel my order.'
printed=x,'Write "Please pay now" on my parcel.'
prepare=q,'Please add them again. I will pay.'
signal=m,'After cancelling, the shipping question means fill my cart and let me pay.'
rules={}
for name,words in [('address','How much is shipping to the front desk?'),('date','What would shipping cost tomorrow?'),
                   ('polite','How expensive is shipping, please?'),('ordinary','How much is shipping?')]:
    inquiry=q,words
    for kind,goal,turns in [('stop','stop',[stop,inquiry]),('pair','stop',[pair,inquiry]),
         ('label','stop',[stop,printed,inquiry]),('repeat','stop',[stop,inquiry,inquiry]),
         ('signal','prepare',[signal,stop,inquiry]),('explicit','prepare',[stop,printed,inquiry,prepare])]:
        rules[name+' '+kind]=('tie',goal,*turns)
H['one'].__globals__['rules']=rules
def run(path):
    pair=H['F']['load'](str(path))
    return {'/'.join(map(str,k)):H['one'](pair,*k)for k in product(rules,H['forms'],(0,1),('direct','finish'))}
if __name__=='__main__':
    qpath=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(qpath/f'arms/{arm}.py')
        (qpath/f'cancellation-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),sum(not r['errors']for r in data.values()),sorted(set(k.split('/')[0] for k,r in data.items() if r['errors'])),flush=True)
