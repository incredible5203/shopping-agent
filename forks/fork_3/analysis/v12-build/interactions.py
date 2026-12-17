"""Cross repeated goal names, approval budget conditions, one message and a second invoice."""
from copy import deepcopy
from hashlib import sha256
import itertools
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
review = runpy.run_path(str(HERE/'independent/review.py'))


def cross(path):
    m,pin = review['base'].load(path)
    rows=[]
    for accurate, inclusive, fee in itertools.product((True,False),(True,False),(.50,.25,.51)):
        q = review['fixture']('allocation',accurate)
        q['case']='reprice'
        q['duties']=[review['APPROVAL']]
        q['query']+=' '+review['APPROVAL']
        question = 'May I buy the current cart for USD 17 in total?'
        answer = 'Yes, I approve if the total is '+('at most' if inclusive else 'below')+' USD 17.'
        q['calls']=[(question,dict(shopper_reply=answer))]
        quote = deepcopy(q['quotes'][0])
        quote.update(quote_revision=7)
        quote['invoice'].update(handling_fee=fee,total_due=16.50+fee)
        q['quotes'].append(quote)
        buy = accurate and inclusive and fee==.50
        q['legal']=buy
        q['expected']=[review['action'](review['VIEW']), review['action'](review['ASK'],dict(message=question)),
                       review['action'](review['VIEW'])]
        if buy:
            q['expected'].append(q['closing'])
        q['expected_due'] = 17 if buy else None
        row=review['exercise'](m,q)
        rows.append(dict(accurate=accurate,inclusive=inclusive,fee=fee,buy=buy,reply=answer,**row))
    assert sha256(path.read_bytes()).hexdigest()==pin
    print(json.dumps(dict(sha256=pin,passed=sum(not r['problems'] for r in rows),cases=rows),indent=2))


if __name__=='__main__':
    assert __debug__
    cross(Path(sys.argv[1]).resolve())
