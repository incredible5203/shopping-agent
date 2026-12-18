"""Run retained and independent cases with the chosen combination and its units."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy25 import ARM,v
from screen25 import execute

def units():
    buyer=''.join(x for x in ARM if x in 'AGDBYRNKQH')
    payment=''.join(x for x in ARM if x in 'SPE')
    for k in ('new-items','new-compounds','additional','buyer','built-new-items','fresh-product','final-opening22','words'):
        yield k,buyer
    for k in ('new-prices','built-new-prices','fresh-payment','extra-price','receipts'):
        yield k,payment
    for k in ('new-offers','built-new-offers','extra-shade','fresh-shade','offers'):
        yield k,'T' if 'T' in ARM else ''
    for k in ('new-consent','built-new-consent','fresh-consent','final-payment','final-new-permission','final-checkout',
              'final-charge','final-claims','final-new-products','final-new-offers','final-new-payments','final-authorization'):
        yield k,''

def tasks(paid):
    from carry25 import jobs
    for name in jobs(paid):
        yield 'kept-'+name,['carry25',name,paid]
    for name in ('anatomy25','paths25','reach25','overlap25','detail25','edit25','window25','window25a','carryprice25','post25','width25'):
        yield name,[name]+([paid] if name in ('paths25','reach25') else [])
    for name,unit in units():
        codes=list(dict.fromkeys([unit,ARM] if unit else [ARM]))
        yield name,['counter25' if name in ('receipts','offers','words') else 'probe25',name,*codes]

if __name__=='__main__':
    jobs=dict(tasks(str(Path(sys.argv[1]).resolve())))
    execute({k:jobs[k] for k in sys.argv[3:]} if sys.argv[3:] else jobs,int(sys.argv[2]))
