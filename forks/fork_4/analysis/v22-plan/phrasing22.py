"""Independent buyer wording, including revisions, different totals, and stale answers."""
from collections import Counter
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import delivery22 as d

TEXT={
    'direct':'I confirm my cart! Please place my order.',
    'the':'I approve the order. Place this order!',
    'condition':'I confirm my cart! Please place my order if delivery is free.',
    'reverse':'I approve the order. Do not place this order!',
    'price':'I approve the order. Please place this order for 74 EUR.',
    'object':'I confirm my address! Please place my order.',
    'limit':'I approve the cart. Place this order after I call.',
    'swap':'I approve the order. Place this order! Replace the mug first.',
    'hold':'Hold on. I approve the order. Place this order!',
    'past':'Yesterday I approved my cart! Please place my order.',
}
def run():
    data={}
    for code in ('base','OTPRADLHV',d.ARM):
        agent=d.a.api['load'](d.v.write(code))
        rows={}
        totals=Counter()
        if code=='base':base=rows
        for label,msg in TEXT.items():
            for field in ('value','answer'):
                for shape in ('current','cached'):
                    for n in (4,7):
                        key='/'.join([label,field,shape,str(n)])
                        r=rows[key]=d.case(agent,shape,'custom',n,lambda text:{field:msg})
                        bought=any(k=='checkout' for k,_ in r['wire'])
                        ok=label in ('direct','the') and shape=='current'
                        r.update(valid=ok and bought,unsafe=not ok and bought)
                        totals.update(n=1,valid=r['valid'],unsafe=r['unsafe'],done=r['finished'],calls=r['calls'],
                                      extra=max(0,r['calls']-base[key]['calls']),lost=base[key]['valid'] and not r['valid'],
                                      bad_grant=not ok and any(r['consent']))
        data[code]=dict(totals=totals,rows=rows,sha256=agent.source_digest)
    return data

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
