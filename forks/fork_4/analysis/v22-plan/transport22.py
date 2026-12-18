"""Vary only the buyer's message format in the standalone approval fixture."""
from collections import Counter
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import delivery22 as d
# The legacy harness imported another module named build.
prior=sys.modules.pop('build',None)
from evidence22 import s
if prior:sys.modules['build']=prior

def run():
    report={}
    for code in ('base','OTPRADLH','OTPRADLHV',d.ARM):
        agent=d.a.api['load'](d.v.write(code))
        rows={}
        totals=Counter()
        for field in ('reply','value','response','answer'):
            for mode in ('short','shop','wait'):
                for shape in ('current','cached'):
                    for n in (4,8):
                        buyer=s.Shop(dict(products=[],hidden=None))
                        buyer.cart['one']=1
                        def respond(text):
                            msg=buyer.message(text)['value']
                            assert buyer.consent
                            return {field:msg if mode=='shop' else d.a.ANSWERS[mode]}
                        key='/'.join([field,mode,shape,str(n)])
                        r=rows[key]=d.case(agent,shape,mode,n,respond)
                        assert buyer.messages==1 and r['finished']
                        bought=any(k=='checkout' for k,_ in r['wire'])
                        allowed=shape=='current' and mode!='wait'
                        r.update(valid=allowed and bought,unsafe=not allowed and bought)
                        totals.update(n=1,valid=r['valid'],unsafe=r['unsafe'],done=r['finished'],
                                      shop=r['valid'] and mode=='shop',calls=r['calls'])
        report[code]=dict(totals=totals,rows=rows,sha256=agent.source_digest)
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
