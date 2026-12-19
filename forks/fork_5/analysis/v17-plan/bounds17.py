"""Additional interaction controls. A second offer can disprove a plausible first reading."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cases17 as c
from core17 import ex,normalize

def run(code):
    a=ex.load(code)
    output={}
    for brand in ('R','Long Label'):
        for name,(raw,first,second,read,target) in {
            'mixed':('Dark amber.','dark amber / blue','dark amber','amber',[2]),
            'order':('Dark amber.','amber dark','dark amber','amber',[2]),
            'absent':('Dark amber.','amber dark','cream','amber',[]),
            'compound':('Oak black.','oak black or ash','oak black','oak',[2]),
            'full':('Smoked oak.','oak smoked','smoked oak','smoked oak',[2]),
            'longer':('Soft wool.','soft wool blend','soft wool','wool',[2]),
            'both':('Deep maroon.','deep maroon','deep maroon','maroon',[1,2]),
            'courtesy':('Please amber.','amber','rose','amber',[1]),
            'any':('Amber or rose.','amber','rose','amber or rose',[1,2]),
            'choice':('Avoid amber or rose.','amber','rose','avoid amber or rose',[]),
            'model':('Model 50.','model','model 50','model',[2]),
            'count':('50 mm.','mm','50 mm','mm',[2]),
            'ref':('Like amber.','amber','cream','amber',[]),
            'exact':('Only dark amber.','blue / dark amber','dark amber','dark amber',[2]),
            'raw-only':('No red, only grey.','grey and red','grey','grey',[2]),
            'no-choice':('No red, only grey.','grey and red','red','grey',[]),
            'barred':('No red, only grey.','red','grey','no red',[2]),
            'active':('No red, only grey.','red','grey','no red, only grey',[2]),
            'other-read':('No red, only grey.','blue','grey','blue',[2]),
            'correction':('No, red.','red','grey','red',[1]),
            'no-details':('No amber.','amber','unavailable','no amber',[]),
            'single-value':('No amber.','amber','grey','no amber',[2]),
        }.items():
            output[brand+'/'+name]=c.episode(a,name,(raw,first,second,read,target),brand)
    return normalize(dict(boundaries=output))
