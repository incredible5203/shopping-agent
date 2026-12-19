"""Single answer condition attached to a positive-priced line, including permissive twins."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gap21 import *
import cases17

def apply(code,mode='narrow'):
    mark='        reading = value.strip().casefold()\n        bad = STATED_LOOSE'
    assert code.count(mark)==1
    test=dict(narrow="raw.endswith(' if free')",broad="' if ' in raw",loose="'free' in raw")[mode]
    return code.replace(mark, '        if '+test+' and (self.price_of(ident) if ident else None):\n            return False\n'+mark)

def run(code):
    a=ex.load(code)
    data={}
    for brand in ('T','Market Road'):
        for duty in (True,False):
            for name,text,x,y,reading,ids in (
                ('paid','Indigo if free.','indigo','red','indigo',[]),
                ('paid-other','Violet if free.','ochre','violet','violet',[]),
                ('only','Indigo only if free.','indigo','red','indigo',[]),
                ('two','Pale grey if free.','pale grey','grey','grey',[]),
                ('permitted','Indigo if available.','indigo','red','indigo',[1]),
                ('stock','Indigo if in stock.','indigo','red','indigo',[1]),
                ('ordinary','Indigo.','indigo','red','indigo',[1]),
                ('label','Finish is indigo.','indigo','red','indigo',[1]),
                ('modifier','Please frost free.','frost free','frost','frost',[1]),
                ('shipping','Indigo if shipping is free.','indigo','red','indigo',[]),
                ('condition','Indigo if under 1 USD.','indigo','red','indigo',[]),
                ('denied','Indigo.','indigo','red','indigo',[])):
                if not duty and name=='denied':continue
                key=f'{brand}/{name}/{int(duty)}'
                data[key]=cases17.episode(a,name,(text,x,y,reading,ids),brand,duty=duty)
    return normalize(data)
