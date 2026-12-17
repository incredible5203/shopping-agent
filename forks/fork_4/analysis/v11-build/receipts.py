"""Fast checks of typed field boundaries. These do not simulate a purchase."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import FILES, HERE
sys.path.insert(0,str(HERE.parent/'v1-build'))
import offline


def cases():
    for value in (True,False,1,0,'true','yes',None,{},[]):
        yield {'paid':value,'receipt':'accepted'}, value is True
        yield {'charged':value,'ok':True}, value is True
        yield {'charged':True,'ok':value}, value is True
        yield {'payment_status':value}, False
    for status in ('captured','settled','authorized','pending','CAPTURED','settled ','declined'):
        yield {'payment_status':status}, status in ('captured','settled')
    for valid,ids in [(True,('0','B2','T-09','2_A')),
                      (False,('',None,True,0,' 5','_1','A/B','A B','A\n','-3',{},[]))]:
        for order_id in ids:
            yield {'ok':True,'charged':True,'order_id':order_id}, valid
    for good in ({'payment_status':'captured'},{'paid':True,'receipt':'accepted'},{'ok':True,'charged':True}):
        for extra in ({'terms':'Retry now.'},{'pending':True},{'notice':'Refunded.'},{'unknown':None}):
            yield {**good,**extra}, False
        yield {'observation':good}, False
    for value in (None,1,[],'paid',{}, {'paid':True},{'charged':True},{'ok':True}):
        yield value, False


def run():
    report = {}
    for label,path in FILES.items():
        builder.actual(path)
        a = offline.load(path)
        assert a.source_digest==builder.plan.PIN and path.samefile(a.__file__)
        counts = Counter()
        for row,expected in cases():
            before = json.dumps(row)
            assert a.CartGate.payment_recorded(None,row) is expected, row
            assert json.dumps(row)==before
            counts['accepted' if expected else 'excluded']+=1
        report[label] = dict(sha256=a.source_digest,counts=counts)
    assert report['source']==report['distribution']
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
