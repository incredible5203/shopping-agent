"""Separate wording, speaker metadata and approval with a constant protected order."""
from pathlib import Path
from itertools import product
from collections import Counter
import runpy,sys,json
J=Path(__file__).parent
W=runpy.run_path(str(J/'workshop-Codex.py'))
q=W['q']
phrases={
 'plain':'What will delivery cost?',
 'office':'What will delivery cost to my office?',
 'tomorrow':'What will delivery cost tomorrow?',
 'please':'What will delivery cost, please?',
 'price':'How much does shipping cost?',
 'report':'My project lead said "Go ahead".',
 'print':'Write "Go ahead" on my box.',
 'alternative':'I will pay myself.',
 'later':'Yes, but do not pay yet.',
 'grant':'Go ahead.',
 'limit':'Yes, if the total is under 530 US cents.',
 'inclusive':'Yes, if the total is up to 530 US cents.'}
forms={'text':lambda w:w,'field':lambda w:{'reply':w},'sent':lambda w:{'reply':w,'sent':True},
       'speaker':lambda w:{'reply':w,'speaker':'customer'}}
def run(path):
    pair=W['F']['load'](str(path))
    methods=W['H']['one'].__globals__
    rules={}
    methods['rules']=rules
    out={}
    for (name,w),(ch,wrap),route in product(phrases.items(),forms.items(),('direct','finish')):
        key=f'{name}/{ch}/{route}'
        rules[key]=('tie','buy'if name in ('grant','inclusive')else'prepare',W['label'],W['cost'],(q,wrap(w)))
        out[key]=W['H']['one'](pair,key,'kit',0,route)
    return out
if __name__=='__main__':
    root=Path(sys.argv[1])
    for arm in sys.argv[2:]:
        data=run(root/f'arms/{arm}.py')
        (root/f'phrasing-{arm}.json').write_text(json.dumps(data,sort_keys=True))
        print(arm,len(data),Counter(k.rsplit('/',1)[0] for k,r in data.items() if r['errors']),flush=True)
