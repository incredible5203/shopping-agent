"""New phrases and independent single-option readings after the first combined proposals."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core19 import *

def run(code):
    a=ex.load(code)
    items={}
    for brand in ('Y','Craft Supply'):
        for name,raw,x,y,reading,valid in (
            ('or-first','Mint or cobalt.','mint','cobalt','mint',[1,2]),
            ('or-other','Mint or cobalt.','cobalt','mint','mint',[1,2]),
            ('or-deny','Mint or cobalt.','white','cobalt','mint or cobalt',[]),
            ('or-full','Mint or cobalt.','white','cobalt','mint or cobalt',[2]),
            ('or-mix','Mint or cobalt.','cobalt with silver','mint','mint or cobalt',[2]),
            ('or-bad','Mint or cobalt.','white','cobalt','white',[2]),
            ('only','Only ice blue.','blue','ice blue','blue',[2]),
            ('post','Ice blue please.','ice','ice blue','ice',[2]),
            ('pre','Please ice blue.','ice and blue','ice blue','ice blue',[2]),
            ('absent','Please ice blue.','ice','blue','blue',[]),
            ('full','Finish is cobalt.','cobalt and white','cobalt','cobalt',[2]),
            ('mistaken','Weight is cobalt.','cobalt','silver','cobalt',[]),
            ('read','Finish is cobalt.','silver','cobalt','silver',[2]),
            ('blocked','Finish is cobalt.','silver','cobalt','cobalt',[]),
            ('simple','Cobalt.','mint','cobalt','cobalt',[2]),
            ('cancelled','Only unknown.','unknown','silver','unknown',[]),
            ('no','No mint.','mint','TBD','no mint',[]),
            ('stock','Please ice blue.','blue','ice blue','blue',[])):
            tag='denied' if name=='or-deny' else name
            items[brand+'/'+name]=cases17.episode(a,tag,(raw,x,y,reading,valid),brand,
                           read=False if name=='blocked' else 'full',change=name)
    return normalize(dict(confirmation19=items))
