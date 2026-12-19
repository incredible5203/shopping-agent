"""Counterexamples to accepting a nonempty different string or any pair of tokens."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core19 import *

def run(code):
    a=ex.load(code)
    rows={}
    for brand in ('A','Falcon Studio'):
        for name,value,valid in (
            ('valid','pearl',True),('case','  PEARL  ',True),('prefix','slateblue',False),
            ('joint','slate / pearl',False),('unknown','unknown',False),('missing','missing',False),
            ('unspecified','unspecified',False),('undefined','undefined',False),('nil','null',False),
            ('abbreviation','NA',False),('waiting','TBD',False),('none','none',False),
            ('note','pending',False),('wrong','slate',False),('blank',' ',False)):
            rows[brand+'/'+name]=cases17.episode(a,name,('No slate.','slate',value,'no slate',[2] if valid else []),brand)
        for tag,test in (
            ('correct',('No slate, only pearl.','slate','pearl','pearl',[2])),
            ('label',('Finish is pearl.','slate','pearl','pearl',[2])),
            ('other',('Weight is pearl.','pearl','slate','pearl',[])),
            ('dropped',('Please wild orchid.','orchid','wild orchid','orchid',[2])),
            ('two',('Wild orchid please.','wild orchid + gold','wild orchid','wild orchid',[2])),
            ('one',('Plum or silver.','gold','silver','plum or silver',[2])),
            ('compound',('Plum or silver.','plum with gold','silver-grey','plum or silver',[])),
            ('reference',('Avoid slate or pearl.','slate','pearl','slate',[])),
            ('withdrawal',('No, pearl.','slate','pearl','pearl',[2])),
            ('error',('Please cancel.','cancel','pearl','cancel',[])),
            ('skip',('Finish is unknown.','unknown','pearl','unknown',[]))):
            rows[brand+'/'+tag]=cases17.episode(a,tag,test,brand)
    return normalize(dict(edge=rows))
