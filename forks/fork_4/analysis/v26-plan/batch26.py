"""Run retained v25 panels against each applicable unit and the combined trial."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy26 import ARM,v
from screen26 import execute

def units():
    for codes,names in [
        ('ACRKJN','physical-duties physical-authorization physical-consent new-consent built-new-consent fresh-consent final-new-permission final-authorization'),
        ('HLBPQIX','physical-questions physical-materials new-items new-compounds additional buyer built-new-items fresh-product words prompt final-questions'),
        ('DFEWSU','physical-payments new-prices built-new-prices fresh-payment extra-price receipts final-payment final-checkout final-charge final-new-payments'),
        ('TMV','physical-offers new-offers built-new-offers extra-shade fresh-shade offers final-new-offers'),
        ('','physical-opening physical-owners final-opening22 final-claims final-new-products')]:
        unit=''.join(x for x in ARM if x in codes)
        for k in names.split():yield k,unit
    for codes,name in [('ACRKJN','grants'),('HLBPQIX','requests'),('DFEWSU','receipts'),('TMV','tones')]:
        yield 'extra-'+name,''.join(x for x in ARM if x in codes)

def tasks(paid):
    from carry26 import jobs
    for name in jobs(paid):
        yield 'kept-'+name,['carry26',name,paid]
    for name in ('anatomy26','paths26','reach26','overlap26','detail26','edit26','window26','window26a','carryprice26','post26','width26','before26','branch26'):
        yield name,[name]+([paid] if name in ('paths26','reach26') else [])
    yield 'protected',['preserve26',ARM]
    for name,unit in units():
        codes=list(dict.fromkeys([unit,ARM] if unit else [ARM]))
        if name in ('extra-grants','extra-requests','extra-receipts','extra-tones'):
            yield name,['negative26',name[6:],*codes]
        else:yield name,['probe26',name,*codes]

if __name__=='__main__':
    jobs=dict(tasks(str(Path(sys.argv[1]).resolve())))
    execute({k:jobs[k] for k in sys.argv[3:]} if sys.argv[3:] else jobs,int(sys.argv[2]))
