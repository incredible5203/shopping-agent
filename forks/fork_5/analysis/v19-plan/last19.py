"""Separate confirmation after fixing the final proposed source."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core19 import *
import probes18

def run(code):
    assert sha(code.encode()) in (SHA,'b168f7e298e0bf5c05a6ae11513f3ed637260e05533d68a9b083312a10b7d3d5','b0657e4db3c6db770f7bd5abe210dde630cd9d7d7b7d423dd64fba2ebb8e988e')
    a=ex.load(code)
    items={}
    for brand in ('Z','River Works'):
        for name,raw,x,y,reading,valid in (
            ('or','Pear or linen.','pear','linen','linen',[1,2]),
            ('or-second','Pear or linen.','silk','linen','pear',[2]),
            ('or-reverse','Pear or linen.','linen','pear','pear or linen',[1,2]),
            ('mixed','Pear or linen.','linen with ink','pear','linen',[2]),
            ('empty','Pear or linen.','linen blue','pearl','pear or linen',[]),
            ('condition','Please dark rust.','dark','dark rust','rust',[2]),
            ('error','Please dark rust.','dark','dark rust','rust',[]),
            ('forbidden','No rust.','rust','unknown','no rust',[]),
            ('unclear','No rust.','rust','linen','no rust',[2]),
            ('valid','Finish is linen.','linen','pear','linen',[1]),
            ('price','Only dark rust.','rust','dark rust','rust',[]),
            ('denied','Finish is linen.','rust','linen','linen',[])):
            items[brand+'/'+name]=cases17.episode(a,name,(raw,x,y,reading,valid),brand,
                     mode='error' if name=='error' else 'value',change='expensive' if name=='price' else None)
    for tag,labels,raw,valid in (
         ('ordinary',['finish'],'Mauve',True),('polite',['finish','weight'],'Mauve please.',False),
         ('exact',['finish','weight'],'Finish is mauve.',True),
         ('reverse',['weight','finish'],'Mauve',False)):
        items[tag]=probes18.ask(a,'New Arts',labels[0],labels,raw=raw,target=valid)
    return normalize(dict(final_confirmation=items))
