"""Positive and zero-charge contrasts on free, reserved and direct actions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gap21 import *
import fee20,refresh20 as r
from collections import Counter

def apply(code,arm='all'):
    assert arm in ('all','price','unit','sentence','wide')
    def edit(x,y):
        nonlocal code
        assert code.count(x)==1,x
        code=code.replace(x,y)
    if arm in ('all','price','wide'):
        edit("fee = r'[$€£]?", "fee = r'(?:[A-Z]{3} )?[$€£]?")
    if arm in ('all','unit','wide'):
        edit('|costs {fee} per {use}|{pay})(?: per {use})?',
             '|costs {fee} per {use}|a fee of {fee} applies to (?:every|each) {use}|{pay})(?: per {use}| each time)?')
    if arm in ('all','sentence','wide'):
        edit("[.]?$',str(f.get('description')),re.I)",
             ("(?:[.] .*)?" if arm=='wide' else "(?:[.] (?:the |this )?charge is immediate)?")+"[.]?$',str(f.get('description')),re.I)")
    return code

BILLED={'prefix':'Costs CHF 2.50 per call.', 'minimum':'Each call costs JPY 1.',
        'amount':'A fee of £0.01 applies to each read.', 'card':'Debits your account EUR 0.05 per lookup.',
        'immediate':'Charges the debit card. This charge is immediate.',
        'time':'Each lookup costs 1.50 USD each time.', 'cents':'This call costs $0.10 each time.'}
FREE={'zero':'Costs CHF 0.00 per call.', 'zero2':'A fee of 0 EUR applies to every read.',
      'later':'Charges your card. Only after explicit checkout approval.',
      'waived':'Costs 2 USD per read. This fee is waived.',
      'order':'A fee of 2 GBP applies to each order.', 'credit':'No lookup costs JPY 1.',
      'none':'No processing fee.', 'tag':'Each unit costs USD 12.00.', 'hidden-control':''}
OTHER={'service':'A processing charge of USD 0.05 is due for this query.',
       'conditional':'This read costs 1 EUR when the price changes.',
       'opaque':''}
def run(code):
    a=ex.load(code)
    data={}
    with patch.dict(fee20.TERMS,{**BILLED,**FREE,**OTHER}):
        for lane in r.LANES:
            for path in ('automatic','driver','reserved'):
                for term in (*BILLED,*FREE,*OTHER):
                    label='/'.join((lane,path,term,'live'))
                    v=r.entry(a,'cost',fee20.Billed,label)
                    if term not in FREE:
                        if v['attempts']:v['result']='hidden' if term=='opaque' else 'charged'
                        elif path!='reserved' and v['outcome']=='leave':v['result']='held'
                    data[label]=v
                x,y=(data['/'.join((lane,path,z,'live'))] for z in ('hidden-control','opaque'))
                assert all(x[k]==y[k] for k in x if k!='result')
    return normalize(data)
